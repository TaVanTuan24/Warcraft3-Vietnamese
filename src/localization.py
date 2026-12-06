"""Locate display strings by spans so building an override preserves other bytes."""

from dataclasses import dataclass
import re
import unicodedata
from pathlib import PurePosixPath


@dataclass(frozen=True)
class Entry:
    key: str
    original: str
    start: int
    end: int
    line: int
    object_id: str = ""
    slot: int = 0
    syntax: str = "plain"


DISPLAY_FIELDS = {
    "name", "tip", "ubertip", "researchtip", "researchubertip", "revivetip",
    "awakentip", "bufftip", "buffubertip", "description", "untip", "unubertip",
    "casttip", "castubertip", "effecttip", "effectubertip",
}

FDF = re.compile(r'^\s*([A-Za-z_][A-Za-z_0-9]*)[ \t]+"((?:\\.|[^"\\])*)"\s*,')
SECTION = re.compile(r"^\[([^\]]+)\]")
KEY = re.compile(r"^\s*([A-Za-z_][\w.-]*)[ \t]*=[ \t]*(.*)$")
PROFILE_PART = re.compile(r'"(?:\\.|[^"\\])*"|<[^>\r\n]+>|,')
SLK_PART = re.compile(r'("(?:[^"]|"")*"|[^";])+')
TOKENS = re.compile(
    r"\|[cC][0-9a-fA-F]{8}[A-Za-z]\|[rR]"
    r"|\|[cC][0-9a-fA-F]{8}|\|[rRnNtT|]"
    r"|\\(?:[nrt\\\"']|x[0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4})"
    r"|<[^<>\r\n]+>|TRIGSTR_\d+|\{\{[^{}]+\}\}|\{[0-9A-Za-z_:.!-]+\}"
    r"|%(?:\([A-Za-z_][\w]*\))?(?:\d+\$)?[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?"
    r"(?:hh|ll|[hlLzjt])?[aAcdeEfFgGinosuxX%](?!\w)"
    r"|\b[A-Za-z][\w.-]*(?:[/\\][\w.-]+){1,}\.[A-Za-z0-9]{2,7}\b"
    r"|\b(?:CTRL|ALT|SHIFT)(?:[-+](?:[A-Z][A-Z0-9]+|[A-Z0-9]))+\b"
    r"|\bF(?:[1-9]|1[0-2])\b|\b[A-Za-z]\d{3}\b|(?<!\w)\d+(?:[.,]\d+)*(?:%)?"
)


def preserve(source, translation):
    if not translation.strip() or unicodedata.normalize("NFC", translation) != translation:
        return False
    if any(ord(ch) < 32 or 127 <= ord(ch) <= 159 or ch == "\ufffd" for ch in translation):
        return False
    return TOKENS.findall(source) == TOKENS.findall(translation)


def mask(text):
    tokens = []

    def replace(match):
        tokens.append(match[0])
        return f"⟦{len(tokens) - 1}⟧"

    return TOKENS.sub(replace, text), tokens


def restore(text, tokens):
    indices = [int(index) for index in re.findall(r"⟦(\d+)⟧", text)]
    if indices != list(range(len(tokens))):
        raise ValueError("Translation changed the placeholder sequence")
    return re.sub(r"⟦(\d+)⟧", lambda m: tokens[int(m[1])], text)


def looks_display(text):
    remaining = TOKENS.sub("", text)
    return bool(re.search(r"[^\W\d_]{2}", remaining)) and not (
        re.fullmatch(r"(?:WESTRING|UISTRING|STRING|TRIGSTR)_[A-Z0-9_]+", remaining.strip())
    )


def profile_parts(value):
    start = 0
    for token in PROFILE_PART.finditer(value):
        if token[0] == ",":
            yield start, token.start()
            start = token.end()
    yield start, len(value)


def find_strings(path, text):
    suffix = PurePosixPath(path).suffix.casefold()
    if suffix == ".slk":
        return slk_strings(text)
    entries = []
    offset = 0
    object_id = ""
    in_strings = False
    ui_profile = path.startswith("ui/") or path == "units/unitglobalstrings.txt"
    for line_no, full_line in enumerate(text.splitlines(keepends=True), 1):
        line = full_line.removesuffix("\n").removesuffix("\r")
        visible = line.lstrip("\ufeff")
        start = offset + len(line) - len(visible)
        offset += len(full_line)
        stripped = visible.strip()
        if suffix == ".fdf":
            if stripped.startswith("StringList") and "{" in stripped:
                in_strings = True
            elif stripped.startswith("}"):
                in_strings = False
            match = FDF.match(visible) if in_strings else None
            if match and not match[1].upper().endswith(("_SHORTCUT", "_HOTKEY")):
                if looks_display(match[2]):
                    entries.append(Entry(match[1], match[2], start + match.start(2),
                                         start + match.end(2), line_no, syntax="quote"))
            continue
        if suffix not in {".txt", ".ini"}:
            continue
        section = SECTION.match(stripped)
        if section:
            object_id = section[1]
            continue
        match = KEY.match(visible)
        if not match or match[1].casefold() not in DISPLAY_FIELDS:
            if not (match and ui_profile and match[1].isupper()
                    and not match[1].endswith(("HOTKEY", "SHORTCUT", "_ID", "_PATH", "_FILE"))):
                continue
        key, value = match.groups()
        base = start + match.start(2)
        segments = profile_parts(value) if not ui_profile else [(0, len(value))]
        for slot, (left, right) in enumerate(segments):
            part = value[left:right]
            clean = part.strip()
            left += len(part) - len(part.lstrip())
            quoted = len(clean) >= 2 and clean.startswith('"') and clean.endswith('"')
            original = clean[1:-1] if quoted else clean
            left += quoted
            if looks_display(original):
                entries.append(Entry(key, original, base + left, base + left + len(original),
                                     line_no, object_id, slot, "quote" if quoted else
                                     ("plain" if ui_profile else "profile")))
    return entries


def slk_strings(text):
    row = 1
    column = 1
    cells = {}
    offset = 0
    for line_no, line in enumerate(text.splitlines(keepends=True), 1):
        if line.startswith(("C;", "\ufeffC;")):
            parts = list(SLK_PART.finditer(line.rstrip("\r\n")))[1:]
            for part in parts:
                if part[0].startswith("X") and part[0][1:].isdigit():
                    column = int(part[0][1:])
                elif part[0].startswith("Y") and part[0][1:].isdigit():
                    row = int(part[0][1:])
            for part in parts:
                if part[0].startswith('K"') and part[0].endswith('"'):
                    cells[row, column] = (part[0][2:-1], offset + part.start() + 2, line_no)
        offset += len(line)
    fields = {col: cell[0] for (r, col), cell in cells.items() if r == 1}
    entries = []
    for (row, column), (original, start, line) in cells.items():
        key = fields.get(column, "")
        if row > 1 and key.casefold() in DISPLAY_FIELDS and looks_display(original):
            object_id = cells.get((row, 1), ("",))[0]
            entries.append(Entry(key, original, start, start + len(original), line,
                                 object_id, syntax="slk"))
    return entries


def substitute(text, patches, check_quotes=True):
    end = 0
    fragments = []
    for entry, value in sorted(patches, key=lambda change: change[0].start):
        if entry.start < end or text[entry.start:entry.end] != entry.original:
            raise ValueError(f"Invalid or overlapping span at line {entry.line}")
        if not preserve(entry.original, value):
            raise ValueError(f"Protected value changed at line {entry.line} ({entry.key})")
        if check_quotes and entry.syntax == "quote" and re.search(r'(?<!\\)(?:\\\\)*"', value):
            if '"' not in entry.original:
                raise ValueError(f"Unescaped double quote at line {entry.line}")
        if entry.syntax == "profile" and sum(1 for _ in profile_parts(value)) != 1:
            raise ValueError(f"Unescaped comma at line {entry.line}")
        if entry.syntax == "slk" and re.search(r'(?<!")"(?!")', value):
            raise ValueError(f"Unescaped SYLK quote at line {entry.line}")
        fragments.extend((text[end:entry.start], value))
        end = entry.end
    fragments.append(text[end:])
    return "".join(fragments)
