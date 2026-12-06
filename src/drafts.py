"""Generate and checkpoint local translation drafts without creating installable overrides."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sqlite3
import unicodedata

from src.builder import ROOT, read_text, save_json
from src.localization import TOKENS, preserve


def split(text):
    parts = []
    offset = 0
    for token in TOKENS.finditer(text):
        parts.append((text[offset:token.start()], False))
        parts.append((token[0], True))
        offset = token.end()
    return parts + [(text[offset:], False)]


class Translator:
    def __init__(self, model, glossary, device, beam):
        import ctranslate2
        import sentencepiece as spm

        self.source = spm.SentencePieceProcessor(model_file=str(model / "source.spm"))
        self.target = spm.SentencePieceProcessor(model_file=str(model / "target.spm"))
        threads = {"inter_threads": 2, "intra_threads": 3} if device == "cpu" else {}
        precision = "int8" if device == "cpu" else "float16"
        self.model = ctranslate2.Translator(str(model), device=device, compute_type=precision,
                                           **threads)
        self.beam = beam
        self.glossary = {key.casefold(): value for key, value in glossary.items()}

    def _translate(self, texts):
        if not texts:
            return {}
        inputs = [self.source.encode(text, out_type=str) + ["</s>"] for text in texts]
        try:
            results = self.model.translate_batch(inputs, beam_size=self.beam, batch_type="tokens",
                                                 max_batch_size=1024, max_decoding_length=240)
        except RuntimeError:
            if len(texts) == 1:
                return {texts[0]: ""}
            split_at = len(texts) // 2
            return self._translate(texts[:split_at]) | self._translate(texts[split_at:])
        return {text: self.target.decode(result.hypotheses[0])
                for text, result in zip(texts, results, strict=True)}

    def batch(self, strings):
        split_strings = [split(line) for line in strings]
        phrases = sorted({value.strip() for parts in split_strings for value, protected in parts
                          if not protected and re.search(r"[a-zA-Z]{2}", value)
                          and value.strip().casefold() not in self.glossary})
        translated = self._translate(phrases)
        values = []
        for source, parts in zip(strings, split_strings, strict=True):
            output = []
            for value, protected in parts:
                clean = value.strip()
                if protected or not clean:
                    output.append(value)
                    continue
                target = self.glossary.get(clean.casefold(), translated.get(clean, clean))
                if not target:
                    output = []
                    break
                left = value[:len(value) - len(value.lstrip())]
                right = value[len(value.rstrip()):]
                output.append(left + target + right)
            target = unicodedata.normalize("NFC", "".join(output))
            if not target or "⁇" in target or "<unk>" in target:
                values.append((target, "unusable"))
            elif not preserve(source, target):
                values.append((target, "token-review"))
            elif target == source:
                values.append((target, "unchanged-review"))
            else:
                values.append((target, "draft"))
        return values


def run(model, inventory, database, limit, device, beam):
    rows = [json.loads(line) for line in read_text(inventory).splitlines()]
    active_keys = {(row["category"], row["source_hash"]) for row in rows
                   if row["translation_status"] != "intentional-keep"}
    database.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database, timeout=15) as connection:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.execute("""CREATE TABLE IF NOT EXISTS memory (
            category TEXT NOT NULL, source_hash TEXT NOT NULL, source_id TEXT NOT NULL,
            original TEXT NOT NULL, translated TEXT NOT NULL, status TEXT NOT NULL,
            PRIMARY KEY(category, source_hash))""")
        connection.executemany(
            """INSERT INTO memory VALUES (?, ?, ?, ?, ?, 'reviewed')
               ON CONFLICT(category, source_hash) DO UPDATE SET
               translated = excluded.translated, status = 'reviewed'""",
            [(row["category"], row["source_hash"], row["string_id"], row["original_text"],
              row["translated_text"]) for row in rows
             if row["validation_status"] == "structure-passed"],
        )
        connection.commit()
        seen = set(connection.execute("SELECT category, source_hash FROM memory"))
        pending = []
        for row in rows:
            if row["translation_status"] == "intentional-keep":
                continue
            key = row["category"], row["source_hash"]
            if key not in seen:
                seen.add(key)
                pending.append(row)
        if limit:
            pending = pending[:limit]
        print(f"Queued {len(pending)} distinct pending strings", flush=True)
        if pending:
            glossary = json.loads(read_text(ROOT / "glossary/en-vi.json"))
            translator = Translator(model, glossary, device, beam)
            for start in range(0, len(pending), 48):
                batch = pending[start:start + 48]
                drafts = translator.batch([row["original_text"] for row in batch])
                connection.executemany("INSERT OR IGNORE INTO memory VALUES (?, ?, ?, ?, ?, ?)",
                    [(row["category"], row["source_hash"], row["string_id"], row["original_text"],
                      target, status)
                     for row, (target, status) in zip(batch, drafts, strict=True)])
                connection.commit()
                if start % 240 == 0:
                    print(f"Checkpoint {start + len(batch)}/{len(pending)}", flush=True)
        current = [(category, status) for category, source_hash, status in
                   connection.execute("SELECT category, source_hash, status FROM memory")
                   if (category, source_hash) in active_keys]
        counts = Counter(status for _, status in current)
        details = Counter(category for category, status in current if status != "reviewed")
    save_json(ROOT / "reports/drafts.json", {"status": dict(counts),
              "active_unique_strings": len(active_keys), "draft_rows_by_group": dict(details)})
    print(dict(counts), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=ROOT / "workspace/opus-mt-en-vi")
    parser.add_argument("--inventory", type=Path, default=ROOT / "workspace/strings.jsonl")
    parser.add_argument("--database", type=Path, default=ROOT / "translation_memory/cache.sqlite3")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--cuda-dlls", type=Path)
    parser.add_argument("--beam", type=int, choices=(1, 2, 3, 4), default=1)
    args = parser.parse_args()
    if args.cuda_dlls:
        folder = str(args.cuda_dlls.resolve(strict=True))
        os.environ["PATH"] = folder + os.pathsep + os.environ["PATH"]
        with os.add_dll_directory(folder):
            run(args.model, args.inventory, args.database, args.limit, args.device, args.beam)
    else:
        run(args.model, args.inventory, args.database, args.limit, args.device, args.beam)
