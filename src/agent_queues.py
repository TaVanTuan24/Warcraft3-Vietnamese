"""Create disjoint ability-string queues for parallel translation review."""

import json
from collections import defaultdict
from pathlib import Path

from src.builder import LOCALE, ROOT, entry_key, read_text, save_json
from src.localization import find_strings

OUT = ROOT / "workspace/agent-queues"
GROUPS = {
    "human-common": ("commonabilitystrings.txt", "humanabilitystrings.txt"),
    "orc-undead": ("orcabilitystrings.txt", "undeadabilitystrings.txt"),
    "nightelf-campaign": ("nightelfabilitystrings.txt", "campaignabilitystrings.txt"),
    "item": ("itemabilitystrings.txt",),
}


def rows_for(file_name):
    source = ROOT / "workspace/extracted" / LOCALE / "units" / file_name
    entries = find_strings(f"units/{file_name}", read_text(source))
    seen = set()
    output = []
    for entry in entries:
        key = entry_key(entry)
        identity = (key, entry.original)
        if identity in seen:
            continue
        seen.add(identity)
        output.append({
            "file": f"units/{file_name}",
            "key": key,
            "object_id": entry.object_id,
            "field": entry.key,
            "slot": entry.slot,
            "original": entry.original,
        })
    return output


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for group, files in GROUPS.items():
        rows = []
        for file_name in files:
            rows.extend(rows_for(file_name))
        save_json(OUT / f"{group}.json", rows)
    neutral = rows_for("neutralabilitystrings.txt")
    object_ids = sorted({row["object_id"] for row in neutral if row["object_id"]})
    parity = {object_id: index % 2 for index, object_id in enumerate(object_ids)}
    for half in (0, 1):
        save_json(OUT / f"neutral-{'ab'[half]}.json",
                  [row for row in neutral if parity.get(row["object_id"], half) == half])


if __name__ == "__main__":
    main()
