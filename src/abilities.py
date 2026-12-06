"""Build complete ability-string translations from the local enUS CASC extract."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import unicodedata

from src.builder import LOCALE, ROOT, entry_key, read_text, save_json
from src.localization import TOKENS, find_strings, preserve


ABILITY_FILES = tuple(sorted(
    (ROOT / "workspace/extracted" / LOCALE / "units").glob("*abilitystrings.txt")
))
MANUAL = ROOT / "translations/ability-warden.json"
GLOSSARY = ROOT / "glossary/abilities.tsv"
OUTPUT = ROOT / "translations/ability-generated.json"


def load_names():
    names = {}
    for line in read_text(GLOSSARY).splitlines():
        if "\t" in line:
            source, target = line.split("\t", 1)
            names[source.strip().casefold()] = target.strip()
    return names


def parenthetical(text):
    match = re.fullmatch(r"(.*?)\s*\(([^()]*)\)\s*", text)
    return (match[1], match[2]) if match else (text, None)


def translated_name(source, names):
    exact = names.get(source.casefold())
    if exact:
        return exact
    base, suffix = parenthetical(source)
    base_target = names.get(base.casefold(), base)
    if suffix is None:
        return base_target
    suffix_target = names.get(suffix.casefold(), suffix)
    return f"{base_target} ({suffix_target})"


SOURCE_REWRITES = (
    (r"\bDeals\b", "Causes"),
    (r"\bdeal\b", "cause"),
    (r"\bhit points\b", "health"),
    (r"\bhealth points\b", "health"),
    (r"\benemies\b", "hostile units"),
    (r"\benemy\b", "hostile"),
    (r"\bfriendly\b", "allied"),
    (r"\bunit's\b", "unit's"),
    (r"\bAuras\b", "Auras"),  # Retained for a post-edit below.
)

ENTITY_REWRITES = {
    r"\bThe Warden\b": "Giám Ngục",
    r"\bWarden\b": "Giám Ngục",
    r"\bBlademaster\b": "Kiếm Thánh",
    r"\bDemon Hunter\b": "Thợ Săn Quỷ",
    r"\bCrypt Lord\b": "Chúa Tể Hầm Mộ",
    r"\bTauren Chieftain\b": "Tù Trưởng Tauren",
    r"\bFar Seer\b": "Tiên Tri",
    r"\bShadow Hunter\b": "Thợ Săn Bóng Tối",
    r"\bSea Witch\b": "Hải Phù Thủy Naga",
    r"\bPit Lord\b": "Chúa Tể Vực Sâu",
    r"\bAlchemist\b": "Nhà Giả Kim",
    r"\bPandaren Brewmaster\b": "Túy Sư Pandaren",
    r"\bBlood Mage\b": "Huyết Pháp Sư",
    r"\bMountain King\b": "Sơn Vương",
    r"\bDeath Knight\b": "Kỵ Sĩ Tử Thần",
    r"\bDreadlord\b": "Chúa Tể Kinh Hoàng",
    r"\bKeeper of the Grove\b": "Hộ Thần Rừng Thiêng",
    r"\bPriestess of the Moon\b": "Nữ Tư Tế Mặt Trăng",
    r"\bWater Elemental\b": "Thủy Linh",
    r"\bSpirit Wolves?\b": "Linh Lang",
    r"\bSpirit Beasts?\b": "Linh Thú",
    r"\bClockwerk Goblins?\b": "Goblin Máy",
    r"\bCarrion Beetles?\b": "Bọ Ăn Xác",
    r"\bSerpent Wards?\b": "Cọc Xà",
    r"\bFrost Armor\b": "Giáp Băng",
    r"\bUnholy Frenzy\b": "Cuồng Nộ Ma Quái",
    r"\bDivine Shield\b": "Khiên Thánh",
    r"\bFan of Knives\b": "Loạt Phi Dao",
    r"\bShadow Strike\b": "Ám Kích",
    r"\bVengeance\b": "Báo Thù",
    r"\bImmolation\b": "Lửa Thiêu",
}

POST_EDITS = (
    (r"(?i)\bthiệt hại\b", "sát thương"),
    (r"(?i)\bđiểm (?:đánh|tấn công)\b", "sinh lực"),
    (r"(?i)\bsức khỏe\b", "sinh lực"),
    (r"(?i)\bmáu\b", "sinh lực"),
    (r"(?i)\bbộ giáp\b", "giáp"),
    (r"(?i)\bcác đơn vị (?:thân thiện|liên minh)\b", "đồng minh"),
    (r"(?i)\bcác đơn vị đối phương\b", "đơn vị địch"),
    (r"(?i)\bkẻ thù\b", "kẻ địch"),
    (r"(?i)\bđối thủ\b", "kẻ địch"),
    (r"(?i)\bphần tử nước\b", "Thủy Linh"),
    (r"(?i)\bWater Elemental\b", "Thủy Linh"),
    (r"(?i)\b(?:The )?Warden\b", "Giám Ngục"),
    (r"(?i)\bcảnh sát viên\b", "Giám Ngục"),
    (r"(?i)\bAuras\b", "Hào quang"),
    (r"(?i)\bAura của\b", "Hào quang của"),
    (r"(?i)\bCấp độ\b", "Cấp"),
    (r"(?i)\bMức độ\s*(\d)", r"Cấp \1"),
    (r"(?i)\bTầng\s*(\d)", r"Cấp \1"),
    (r"(?i)\bchữa bệnh\b", "hồi"),
    (r"(?i)\bchữa lành\b", "hồi"),
    (r"(?i)\bUndead\b", "Tử Linh"),
    (r"(?i)\bImmolation\b", "Lửa Thiêu"),
    (r"(?i)\bmana\b", "năng lượng"),
    (r"(?i)\bthù địch\b", "kẻ địch"),
    (r"(?i)\bđất liền\b", "mặt đất"),
    (r"(?i)\bGiống năng lượng\b", "Tiêu hao năng lượng"),
    (r"(?i)\bVua núi\b", "Sơn Vương"),
    (r"(?i)\bmiễn dịch đùa\b", "miễn nhiễm phép"),
    (r"(?i)\bAvatar\b", "Hóa Thân"),
    (r"(?i)\bAura\b", "Hào quang"),
    (r"(?i)\bof\b", "của"),
    (r"(?i)\bfor\b", "trong"),
    (r"(?i)\bwith\b", "với"),
    (r"(?i)\band\b", "và"),
    (r"(?i)\bor\b", "hoặc"),
    (r"(?i)\bthe\b", ""),
    (r"(?i)\bof a\b", "của một"),
    (r"(?i)\bby\b", "bởi"),
    (r"(?i)\bper\b", "mỗi"),
    (r"(?i)\bto\b", "đến"),
    (r"(?i)\bfrom\b", "từ"),
    (r"(?i)\bup to\b", "tối đa"),
    (r"(?i)\bdown\b", "xuống"),
    (r"(?i)\battack[- ]rate\b", "tốc độ đánh"),
    (r"(?i)\bmovement(?: rate)?\b", "tốc độ di chuyển"),
    (r"(?i)\bmove\b", "di chuyển"),
    (r"(?i)\battacks?\b", "đòn tấn công"),
    (r"(?i)\battack\b", "tấn công"),
    (r"(?i)\bdamage\b", "sát thương"),
    (r"(?i)\bhealth\b", "sinh lực"),
    (r"(?i)\bhit points?\b", "sinh lực"),
    (r"(?i)\barmor\b", "giáp"),
    (r"(?i)\bmana\b", "năng lượng"),
    (r"(?i)\bchance\b", "cơ hội"),
    (r"(?i)\btargets?\b", "mục tiêu"),
    (r"(?i)\bunits?\b", "đơn vị"),
    (r"(?i)\benemies\b", "kẻ địch"),
    (r"(?i)\benemy\b", "kẻ địch"),
    (r"(?i)\bfriendly\b", "đồng minh"),
    (r"(?i)\bhostile\b", "kẻ địch"),
    (r"(?i)\bnearby\b", "ở gần"),
    (r"(?i)\bseconds?\b", "giây"),
    (r"(?i)\bminutes?\b", "phút"),
    (r"(?i)\blevel\b", "Cấp"),
    (r"(?i)\blearns?\b", "Học"),
    (r"(?i)\bsummons?\b", "Triệu hồi"),
    (r"(?i)\bincreases?\b", "Tăng"),
    (r"(?i)\bdecreases?\b|reduces?\b", "Giảm"),
    (r"(?i)\bdeals?\b|causes?\b", "Gây"),
    (r"(?i)\blast[s]?\b", "kéo dài"),
    (r"(?i)\baTack\b", "tấn công"),
    (r"(?i)\bcHance\b", "cơ hội"),
    (r"(?i)\bCreate[s]?\b", "Tạo"),
    (r"(?i)\bGrant[s]?\b", "Ban"),
    (r"(?i)\bGive[s]?\b", "Ban"),
    (r"(?i)\bMakes?\b", "Làm"),
    (r"(?i)\bdamages?\b", "gây sát thương"),
    (r"(?i)\bstunning\b", "gây choáng"),
    (r"(?i)\bstun\b", "choáng"),
    (r"(?i)\babilities\b", "kỹ năng"),
    (r"(?i)\bability\b", "kỹ năng"),
    (r"(?i)\bspells?\b", "phép"),
    (r"(?i)\bcreeps?\b", "quái"),
    (r"(?i)\bbuildings?\b", "công trình"),
    (r"(?i)\bđiểm kinh nghiệm\b", "kinh nghiệm"),
    (r"(?i)\btiêu diệt\b", "hạ gục"),
    (r"(?i)\bquái vật\b", "quái"),
    (r"(?i)\bnhân vật anh hùng\b", "tướng"),
    (r"(?i)\banh hùng\b", "tướng"),
)


def rewrite_source(text):
    for pattern, replacement in ENTITY_REWRITES.items():
        text = re.sub(pattern, replacement, text, flags=re.IGNORECASE)
    for pattern, replacement in SOURCE_REWRITES:
        text = re.sub(pattern, replacement, text)
    return text


def trim_artifacts(text):
    text = re.sub(r"\|[cC][0-9a-fA-F]{8}[A-Za-z]?|\|[rRnNtT]", "", text)
    text = re.sub(r"\\n|\\r|\\t", " ", text)
    text = re.sub(r"(?<!<X)\d+", "", text)
    text = text.replace("%", "")
    text = re.sub(r"</?s>", "", text)
    text = re.sub(r"<(?!/?X\d+>)[^>]*>", "", text)
    return text


def post_edit(text):
    for pattern, replacement in POST_EDITS:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"<\s+(X\d+)>", r"<\1>", text)
    text = re.sub(r"\|\s+([a-zA-Z])", r"|\1", text)
    text = re.sub(r"(?<=\d)\s*%", "%", text)
    text = re.sub(r"\s{2,}", " ", text).strip()
    return unicodedata.normalize("NFC", text)


class Nllb:
    def __init__(self, folder):
        import ctranslate2
        import sentencepiece

        self.model = ctranslate2.Translator(str(folder), device="cuda",
                                           compute_type="int8_float16")
        self.sp = sentencepiece.SentencePieceProcessor(
            model_file=str(folder / "sentencepiece.bpe.model"))

    def translate(self, strings):
        if not strings:
            return {}
        encoded = [["eng_Latn", *self.sp.encode(source, out_type=str), "</s>"]
                   for source in strings]
        try:
            results = self.model.translate_batch(
                encoded, target_prefix=[["vie_Latn"]] * len(strings), beam_size=3,
                max_batch_size=1024, batch_type="tokens", max_decoding_length=320,
            )
        except RuntimeError:
            if len(strings) == 1:
                return {strings[0]: ""}
            middle = len(strings) // 2
            return self.translate(strings[:middle]) | self.translate(strings[middle:])
        output = {}
        for source, result in zip(strings, results, strict=True):
            output[source] = self.sp.decode(result.hypotheses[0][1:])
        return output


def tokenized(text):
    tokens = []

    def replace(match):
        tokens.append(match[0])
        return f"<X{len(tokens) - 1}>"

    return TOKENS.sub(replace, text), tokens


def restore_tokens(text, tokens):
    found = [int(number) for number in re.findall(r"<X(\d+)>", text)]
    if found != list(range(len(tokens))):
        return None
    return re.sub(r"<X(\d+)>", lambda match: tokens[int(match.group(1))], text)


def translate_descriptions(model, sources, fixed):
    masked = {}
    unprotected = []
    for source in sources:
        if source in fixed:
            continue
        prompt, tokens = tokenized(rewrite_source(source))
        masked[source] = (prompt, tokens)
        if prompt not in unprotected:
            unprotected.append(prompt)
    raw = model.translate(unprotected)
    output = {}
    failures = []
    for source, (prompt, tokens) in masked.items():
        translated = post_edit(trim_artifacts(raw.get(prompt, "")))
        restored = restore_tokens(translated, tokens)
        if restored is None or not preserve(source, restored):
            # Translate the natural-language spans separately when the model misplaced a token.
            pieces = []
            cursor = 0
            for token in TOKENS.finditer(source):
                pieces.append((False, source[cursor:token.start()]))
                pieces.append((True, token[0]))
                cursor = token.end()
            pieces.append((False, source[cursor:]))
            natural = [piece.strip() for protected, piece in pieces
                       if not protected and piece.strip()]
            fragments = model.translate(natural)
            rebuilt = []
            for protected, piece in pieces:
                if protected:
                    rebuilt.append(piece)
                elif piece.strip():
                    rebuilt.append(post_edit(fragments.get(piece.strip(), piece)))
                else:
                    rebuilt.append(piece)
            restored = post_edit(trim_artifacts("".join(rebuilt)))
        if not preserve(source, restored):
            failures.append((source, restored))
        output[source] = restored
    return output, failures


def build(limit=0, batch_size=96):
    names = load_names()
    manual = json.loads(read_text(MANUAL))
    entries_by_file = {}
    all_descriptions = set()
    for path in ABILITY_FILES:
        name = f"units/{path.name}"
        entries = find_strings(name, read_text(path))
        entries_by_file[name] = entries
        all_descriptions.update(entry.original for entry in entries
                                if entry.key.casefold() not in {"name", "bufftip"})
    fixed = {}
    for path, values in manual.items():
        if path in entries_by_file:
            for entry in entries_by_file[path]:
                key = entry_key(entry)
                if key in values:
                    fixed[entry.original] = values[key]
    model = Nllb(ROOT / "workspace/nllb-600m-ct2")
    descriptions = sorted(all_descriptions)
    if limit:
        descriptions = descriptions[:limit]
    translated, failures = translate_descriptions(model, descriptions, fixed)
    result = {}
    counts = Counter()
    for name, entries in entries_by_file.items():
        values = result.setdefault(name, {})
        for entry in entries:
            key = entry_key(entry)
            if key in fixed:
                values[key] = fixed[key]
                counts["fixed"] += 1
                continue
            if entry.key.casefold() in {"name", "bufftip"}:
                target = translated_name(entry.original, names)
                counts["name"] += 1
            else:
                target = translated.get(entry.original)
                if target is None:
                    continue
                counts["description"] += 1
            values[key] = target
    save_json(OUTPUT, result)
    save_json(ROOT / "workspace/ability-failures.json", failures)
    print(f"Ability translations: {counts}, failures: {len(failures)}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    os.environ["PATH"] = str((ROOT / "workspace/cuda12").resolve()) + os.pathsep + os.environ["PATH"]
    with os.add_dll_directory(str((ROOT / "workspace/cuda12").resolve())):
        build(args.limit)
