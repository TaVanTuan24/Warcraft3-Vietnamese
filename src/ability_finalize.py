"""Merge reviewed ability translations and replace command tips with safe templates."""

from collections import Counter, defaultdict
import json
from pathlib import Path
import re

from src.abilities import ABILITY_FILES, load_names, post_edit, translated_name
from src.builder import LOCALE, ROOT, entry_key, read_text, save_json
from src.localization import find_strings, preserve

OUTPUT = ROOT / "translations/ability-final.json"
REPORT = ROOT / "reports/ability-coverage.json"
AGENT_DIR = ROOT / "translations/agents"
MANUAL_DIR = ROOT / "translations"
MANUAL_FILES = ("ability-warden.json",)
TIP_FIELDS = {"tip", "researchtip", "revivetip", "awakentip"}
AUTOCAST = {
    "right-click to activate auto-casting.": "Nhấp chuột phải để bật tự động thi triển.",
    "right-click to deactivate auto-casting.": "Nhấp chuột phải để tắt tự động thi triển.",
}


def profiles(source):
    result = defaultdict(dict)
    current = None
    for line in source.splitlines():
        section = re.match(r"^\[([^\]]+)\]", line)
        if section:
            current = section[1]
            continue
        field = re.match(r"^\s*([A-Za-z_][\w.-]*)\s*=\s*(.*)$", line)
        if current and field:
            result[current][field[1].casefold()] = field[2].strip()
    return result


def hotkey(values, slot):
    if not values:
        return ""
    options = [part.strip() for part in values.split(",")]
    return options[min(slot, len(options) - 1)]


def generated_tip(entry, object_name, hotkeys, field, level):
    hot = hotkey(hotkeys.get("researchhotkey" if field == "researchtip" else "hotkey"), entry.slot)
    colored = f" (|cffffcc00{hot}|r)" if hot else ""
    if field == "researchtip":
        suffix = f" - [|cffffcc00Cấp %d|r]" if "%d" in entry.original else ""
        return f"Học {object_name}{colored}{suffix}"
    if field in {"revivetip", "awakentip"}:
        return f"Hồi sinh {object_name}{colored}"
    if "Level" in entry.original or "[" in entry.original:
        return f"{object_name}{colored} - [|cffffcc00Cấp {level}|r]"
    return f"{object_name}{colored}"


def clean_autocast(value):
    stripped = re.sub(r"\|c[0-9a-fA-F]{8}|[.。]$", "", value).strip().casefold()
    return AUTOCAST.get(stripped)


def merge_json(target, source):
    for path, values in source.items():
        entries = target.setdefault(path, {})
        for key, value in values.items():
            if isinstance(value, str):
                entries[key] = value


def main():
    names = load_names()
    machine = json.loads(read_text(ROOT / "translations/ability-generated.json"))
    merged = {}
    for path in sorted(AGENT_DIR.glob("*.json")):
        merge_json(merged, json.loads(read_text(path)))
    for filename in MANUAL_FILES:
        merge_json(merged, json.loads(read_text(MANUAL_DIR / filename)))
    # Machine output fills only strings that have not been reviewed.
    for path, values in machine.items():
        entries = merged.setdefault(path, {})
        for key, value in values.items():
            entries.setdefault(key, value)

    failures = []
    missing = []
    counts = Counter()
    for source_path in ABILITY_FILES:
        relative = f"units/{source_path.name}"
        source = read_text(source_path)
        entries = find_strings(relative, source)
        meta = profiles(source)
        values = merged.setdefault(relative, {})
        for entry in entries:
            key = entry_key(entry)
            field = entry.key.casefold()
            section = meta.get(entry.object_id, {})
            source_name = section.get("name", entry.original if field == "name" else "")
            target_name = values.get(f"{entry.object_id}/Name") if entry.object_id else None
            object_name = target_name if target_name and not re.search(r"[A-Za-z]{3}", target_name) else translated_name(
                source_name, names)
            if key in values:
                value = values[key]
            elif field == "name":
                value = translated_name(entry.original, names)
            elif field == "bufftip":
                value = translated_name(entry.original, names)
            else:
                missing.append((relative, key))
                continue
            if field in TIP_FIELDS:
                generated = generated_tip(entry, object_name, section, field, entry.slot + 1)
                if preserve(entry.original, generated):
                    value = generated
                else:
                    value = re.sub(r"\bLevel\b", "Cấp", value)
            elif field == "untip":
                value = clean_autocast(value) or value
            if field not in {"name", "bufftip"}:
                value = post_edit(value)
            if not preserve(entry.original, value):
                failures.append({
                    "file": relative, "key": key, "field": entry.key,
                    "source": entry.original, "target": value,
                })
                counts["token_failed"] += 1
            else:
                counts["validated"] += 1
            values[key] = value
    save_json(OUTPUT, merged)
    by_file = Counter(item["file"] for item in failures)
    report = {
        "translated_entries": counts["validated"] + counts["token_failed"],
        "validated": counts["validated"],
        "token_failed": counts["token_failed"],
        "missing": len(missing),
        "token_failures_by_file": dict(by_file),
    }
    save_json(REPORT, report)
    save_json(ROOT / "workspace/ability-final-failures.json", failures)
    save_json(ROOT / "workspace/ability-final-missing.json", missing)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
