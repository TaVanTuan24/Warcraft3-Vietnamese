"""Inventory the Windows English CASC candidates and report reviewed local translations."""

import argparse
from collections import Counter, defaultdict
import json
from pathlib import PurePosixPath
import re

from src.builder import ROOT, digest, entry_key, load_translations, read_text, save_json
from src.localization import find_strings, mask, preserve

EXTRACTED = ROOT / "workspace/extracted"
EN = "_locales/enus.w3mod:"
KEEP = {"BLIZZARD", "ORC", "OK", "KEY_BATTLE_NET"}
KEEP_OBJECT = {"echm/Name", "otau/Name"}
PLAY_UI = {"ui/framedef/globalstrings.fdf", "ui/framedef/networkstrings.fdf",
           "ui/framedef/infopanelstrings.fdf", "ui/framedef/datestrings.fdf"}
PRIORITY = {"UI": 0, "In-game UI": 1, "Hero": 2, "Unit": 3, "Ability": 4,
            "Buff": 5, "Item": 6, "Building": 7, "Upgrade": 8, "Neutral object": 9,
            "Global message": 10}


def split_name(name):
    segments = name.split(":")
    layer = "/".join(segments[1:-1]) or "base"
    return layer, segments[-1]


def classify(path):
    file = PurePosixPath(path)
    stem = file.stem
    if ("worldedit" in path or file.suffix == ".ttf" or "termsofservice" in stem
            or stem in {"newaccount-enus", "machelpstrings", "macstrings"}):
        return "excluded"
    if path in PLAY_UI:
        return "parsed"
    # Campaign object profiles may contain stock objects. Keep these for field-level review.
    if path.startswith("units/campaign") and path.endswith("strings.txt"):
        return "review"
    if path.startswith("units/") and path.endswith("strings.txt"):
        return "parsed"
    if (file.suffix == ".fdf" or file.name in {"triggerstrings.txt", "tipstrings.txt",
            "helpstrings.txt", "miscui.txt", "chathelp-war3-enus.txt",
            "campaignstrings.txt", "campaignstrings_exp.txt", "unitui.slk",
            "destructabledata.slk", "doodads.slk", "miscgame.txt", "miscdata.txt"}):
        return "review"
    return "technical"


def category(path, entry, buildings):
    if path.endswith("infopanelstrings.fdf"):
        return "In-game UI"
    if path.endswith("networkstrings.fdf"):
        return "Global message"
    if path in PLAY_UI:
        return "UI"
    if path.endswith(("commandstrings.txt", "unitglobalstrings.txt")):
        return "In-game UI"
    if entry.key.casefold().startswith("buff"):
        return "Buff"
    if path.endswith("abilitystrings.txt") or entry.object_id.startswith("A"):
        return "Ability"
    if path.endswith("upgradestrings.txt"):
        return "Upgrade"
    if path.endswith("itemstrings.txt"):
        return "Item"
    if entry.object_id[:1].isupper():
        return "Hero"
    if entry.object_id in buildings:
        return "Building"
    if path.endswith("neutralunitstrings.txt"):
        return "Neutral object"
    return "Unit"


def building_ids(text):
    column = 1
    object_id = None
    flag = None
    buildings = set()
    for line in text.splitlines():
        if not line.startswith("C;"):
            continue
        if re.search(r"(?:^|;)Y\d+(?:;|$)", line):
            object_id = None
        if match := re.search(r"(?:^|;)X(\d+)(?:;|$)", line):
            column = int(match[1])
        value = line.partition(";K")[2].strip('"')
        if value == "isbldg":
            flag = column
        if column == 1:
            object_id = value
        if column == flag and value == "1" and object_id:
            buildings.add(object_id)
    return buildings


def catalog():
    index = json.loads(read_text(ROOT / "workspace/archive-index.json"))
    translations = load_translations([ROOT / "translations" / filename
                                      for filename in ("poc.json", "ui.json", "object-names.json")])
    buildings = building_ids(read_text(EXTRACTED / "war3.w3mod/units/unitbalance.slk"))
    records = []
    file_rows = []
    selected = defaultdict(Counter)
    duplicate_keys = Counter()
    classified = Counter()
    for candidate in index["candidates"]:
        name = candidate["name"]
        layer, path = split_name(name)
        state = classify(path)
        if "sha256" not in candidate:
            state = "unavailable"
        file_row = {"source_file": name, "category": state, "strings": 0}
        file_rows.append(file_row)
        classified[state] += 1
        if state != "parsed":
            continue
        try:
            source = read_text(EXTRACTED / name.replace(":", "/"))
        except UnicodeError:
            file_row["category"] = "encoding-review"
            classified[state] -= 1
            classified["encoding-review"] += 1
            continue
        seen = Counter()
        for entry in find_strings(path, source):
            key = entry_key(entry)
            seen[key] += 1
            group = category(path, entry, buildings)
            text_hash = digest(entry.original.encode("utf-8"))
            translated = translations.get(path, {}).get(key) if layer == EN[:-1] else None
            status = "translated" if translated else "pending"
            preserved_ui = path == "ui/framedef/globalstrings.fdf" and key in KEEP
            if not translated and (preserved_ui or key in KEEP_OBJECT):
                status = "intentional-keep"
            validation = "structure-passed" if translated and preserve(entry.original, translated) else (
                "failed" if translated else "not-run"
            )
            stable_id = digest(f"{name}\n{key}\n{seen[key]}".encode("utf-8"))
            duplicate_keys[(group, text_hash)] += 1
            records.append({
                "string_id": stable_id, "source_file": name, "source_hash": text_hash,
                "source_file_sha256": candidate["sha256"],
                "source_location": {"line": entry.line, "slot": entry.slot},
                "object_id": entry.object_id or None, "category": group,
                "original_text": entry.original, "context": {"layer": layer, "key": key},
                "translated_text": translated, "translation_status": status,
                "validation_status": validation,
            })
            selected[group]["identified"] += 1
            selected[group][status] += 1
            selected[group][validation] += 1
            file_row["strings"] += 1
        count_preserved = len(re.findall(
            r"(?im)^\s*(?:propernames|(?:research|un|revive)?hotkey)\s*=|"
            r"^\s*\w+_(?:SHORTCUT|HOTKEY)\s+", source))
        file_row["protected_fields"] = count_preserved
    for group, counts in selected.items():
        eligible = counts["identified"] - counts["intentional-keep"]
        counts["intentional_keep_strings"] = counts["intentional-keep"]
        counts["translation_pct_of_identified"] = round(
            counts["translated"] * 100 / eligible, 2)
        counts["validation_pct_of_identified"] = round(
            counts["structure-passed"] * 100 / eligible, 2)
    report = {
        "status": "PARTIAL_INVENTORY", "archive_named_entries": index["named_entries"],
        "files_extracted": sum("sha256" in candidate for candidate in index["candidates"]),
        "file_classification": dict(classified),
        "identified_strings": len(records), "distinct_category_and_source": len(duplicate_keys),
        "intentional_keep_strings": sum(row["translation_status"] == "intentional-keep"
                                        for row in records),
        "translated_strings": sum(row["translation_status"] == "translated" for row in records),
        "validated_strings": sum(row["validation_status"] == "structure-passed" for row in records),
        "protected_field_assignments": sum(row.get("protected_fields", 0) for row in file_rows),
        "categories": {cat: dict(counts) for cat, counts in selected.items()},
    }
    save_json(ROOT / "workspace/file-audit.json", file_rows)
    save_json(ROOT / "reports/coverage.json", report)
    out = ROOT / "workspace/strings.jsonl"
    with out.open("w", encoding="utf-8", newline="\n") as stream:
        for row in sorted(records, key=lambda row: (
            PRIORITY[row["category"]], row["source_file"], row["source_location"]["line"],
            row["source_location"]["slot"],
        )):
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")
    return report, records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=int, default=0, help="Export this many pending strings")
    parser.add_argument("--category", choices=PRIORITY)
    args = parser.parse_args()
    report, entries = catalog()
    if args.batch:
        pending = [entry for entry in entries if entry["translation_status"] == "pending"
                   and (args.category is None or args.category == entry["category"])]
        pending.sort(key=lambda entry: PRIORITY[entry["category"]])
        batch = []
        exported = set()
        for entry in pending:
            key = entry["category"], entry["source_hash"]
            if key in exported:
                continue
            exported.add(key)
            entry = entry.copy()
            entry["original_text"], entry["protected_tokens"] = mask(entry["original_text"])
            batch.append(entry)
            if len(batch) >= args.batch:
                break
        save_json(ROOT / "workspace/batch.json", batch)
    print(json.dumps(report, ensure_ascii=False, indent=2))
