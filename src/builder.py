"""Build a reproducible override from a local extraction and selected translations."""

import argparse
import hashlib
import json
from pathlib import Path

from src.localization import find_strings, substitute

ROOT = Path(__file__).resolve().parents[1]
LOCALE = Path("war3.w3mod/_locales/enus.w3mod")


def digest(content):
    return hashlib.sha256(content).hexdigest()


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
                    encoding="utf-8")


def read_text(path):
    return path.read_bytes().decode("utf-8")


def entry_key(entry):
    key = f"{entry.object_id}/{entry.key}" if entry.object_id else entry.key
    return f"{key}/{entry.slot}" if entry.slot else key


def load_translations(files):
    translations = {}
    for file in files:
        for path, entries in json.loads(read_text(file)).items():
            path_entries = translations.setdefault(path, {})
            if overlap := path_entries.keys() & entries.keys():
                raise ValueError(f"Duplicate translation keys in {file}: {path} {sorted(overlap)}")
            path_entries.update(entries)
    return translations


def build(extracted, translations, out, font):
    translation_files = load_translations(translations)
    planned = {}
    entries_written = 0
    for name, values in sorted(translation_files.items()):
        path = (extracted / LOCALE / name).resolve()
        if not path.is_relative_to((extracted / LOCALE).resolve()):
            raise ValueError(f"Invalid source path: {name}")
        original = read_text(path)
        entries = find_strings(name, original)
        by_key = {}
        ambiguous = set()
        for entry in entries:
            key = entry_key(entry)
            if key in by_key and by_key[key].original != entry.original:
                ambiguous.add(key)
            by_key.setdefault(key, entry)
        if ambiguous:
            raise ValueError(f"Ambiguous source strings in {name}: {sorted(ambiguous)}")
        if missing := values.keys() - by_key.keys():
            raise ValueError(f"Source strings missing in {name}: {sorted(missing)}")
        matches = {}
        for entry in entries:
            key = entry_key(entry)
            if key in values:
                matches.setdefault(key, []).append(entry)
        updated = substitute(original, [
            (entry, value) for key, value in values.items() for entry in matches.get(key, [])
        ])
        rebuilt = {}
        for entry in find_strings(name, updated):
            key = entry_key(entry)
            if key in values:
                rebuilt.setdefault(key, []).append(entry)
        restored = substitute(updated, [
            (entry, by_key[key].original) for key in values for entry in rebuilt.get(key, [])
        ], check_quotes=False)
        if restored != original:
            raise ValueError(f"Round trip changed non-display content in {name}")
        planned[name] = (updated.encode("utf-8"), digest(original.encode("utf-8")))
        entries_written += len(values)
    if font:
        planned["fonts/frizqt__.ttf"] = (font.read_bytes(), None)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name, (content, source) in planned.items():
        path = out / "files" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        manifest.append({"path": name, "sha256": digest(content),
                         "source_sha256": source, "size": len(content)})
    save_json(out / "manifest.json", {"build": "1.31.1.12164", "locale": "enUS",
                                     "entries": entries_written, "files": manifest})
    print(f"Built {len(manifest)} overrides and verified round-trip for {entries_written} strings")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extracted", type=Path, default=ROOT / "workspace/extracted")
    parser.add_argument("--translations", type=Path, default=ROOT / "translations/poc.json")
    parser.add_argument("--batch", action="append", type=Path, default=[])
    parser.add_argument("--out", type=Path, default=ROOT / "patch/poc")
    parser.add_argument("--font", type=Path)
    args = parser.parse_args()
    build(args.extracted, [args.translations, *args.batch], args.out, args.font)
