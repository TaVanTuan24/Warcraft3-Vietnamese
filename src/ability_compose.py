"""Compose Vietnamese ability descriptions while preserving game tokens.

Machine translation drops color codes and object references. This composer
splits each string into protected tokens and plain phrases, translates the
phrases with a Warcraft glossary, then joins them back in the original order.
"""

import json
import re
import unicodedata
from pathlib import Path

from src.abilities import ABILITY_FILES, load_names, translated_name
from src.builder import ROOT, entry_key, read_text, save_json
from src.localization import TOKENS, find_strings, preserve


PHRASES = (
    ("right-click to deactivate auto-casting.", "Nhấp chuột phải để tắt tự động thi triển."),
    ("right-click to activate auto-casting.", "Nhấp chuột phải để bật tự động thi triển."),
    ("attacks land and air units.", "Tấn công đơn vị mặt đất và trên không."),
    ("attacks land units.", "Tấn công đơn vị mặt đất."),
    ("attacks ground and air units.", "Tấn công đơn vị mặt đất và trên không."),
    ("attacks ground units.", "Tấn công đơn vị mặt đất."),
    ("|cff00ff00hero spell|r", "|cff00ff00Phép của tướng|r"),
)

REPLACEMENTS = (
    (r"\bmovement speed\b", "tốc độ di chuyển"),
    (r"\battack rate\b", "tốc độ đánh"),
    (r"\battack damage\b", "sát thương đòn đánh"),
    (r"\bhit points\b", "sinh lực"),
    (r"\bcritical strike\b", "chí mạng"),
    (r"\bspirit wolves\b", "Sói Tinh"),
    (r"\bspirit wolf\b", "Sói Tinh"),
    (r"\bspirit beasts\b", "Linh Thú"),
    (r"\bspirit beast\b", "Linh Thú"),
    (r"\bdrunken haze\b", "Hơi Men"),
    (r"\bbreath of fire\b", "Hơi Thở Lửa"),
    (r"\bmana burn\b", "đốt năng lượng"),
    (r"\bslow poison\b", "độc làm chậm"),
    (r"\bnon-mechanical\b", "không phải cỗ máy"),
    (r"\bcompanions\b", "đồng hành"),
    (r"\bcompanion\b", "đồng hành"),
    (r"\binvisible\b", "tàng hình"),
    (r"\bimmunity\b", "miễn nhiễm"),
    (r"\bimmune\b", "miễn nhiễm"),
    (r"\balcohol\b", "rượu"),
    (r"\bmiss\b", "trượt"),
    (r"\bhit points\b", "sinh lực"),
    (r"\bhealth\b", "sinh lực"),
    (r"\bmana\b", "năng lượng"),
    (r"\bmovement speed\b", "tốc độ di chuyển"),
    (r"\battack rate\b", "tốc độ đánh"),
    (r"\battack damage\b", "sát thương đòn đánh"),
    (r"\bbonus damage\b", "sát thương cộng thêm"),
    (r"\bdamage\b", "sát thương"),
    (r"\barmor\b", "giáp"),
    (r"\bcooldown\b", "hồi chiêu"),
    (r"\bseconds\b", "giây"),
    (r"\bsecond\b", "giây"),
    (r"\bminutes\b", "phút"),
    (r"\bminute\b", "phút"),
    (r"\blevel\b", "cấp"),
    (r"\bheroes\b", "tướng"),
    (r"\bhero\b", "tướng"),
    (r"\bbuildings\b", "công trình"),
    (r"\bbuilding\b", "công trình"),
    (r"\benemy units\b", "đơn vị địch"),
    (r"\bfriendly units\b", "đơn vị đồng minh"),
    (r"\bnearby enemy\b", "địch gần đó"),
    (r"\bnearby friendly\b", "đồng minh gần đó"),
    (r"\benemies\b", "kẻ địch"),
    (r"\benemy\b", "địch"),
    (r"\bfriendly\b", "đồng minh"),
    (r"\bunits\b", "đơn vị"),
    (r"\bunit\b", "đơn vị"),
    (r"\btargets\b", "mục tiêu"),
    (r"\btarget\b", "mục tiêu"),
    (r"\battacks\b", "đòn đánh"),
    (r"\battack\b", "đòn đánh"),
    (r"\bspells\b", "phép"),
    (r"\bspell\b", "phép"),
    (r"\babilities\b", "kỹ năng"),
    (r"\bability\b", "kỹ năng"),
    (r"\bstuns\b", "gây choáng"),
    (r"\bstun\b", "choáng"),
    (r"\bslows\b", "làm chậm"),
    (r"\bslow\b", "làm chậm"),
    (r"\bheals\b", "hồi"),
    (r"\bheal\b", "hồi"),
    (r"\bsummons\b", "triệu hồi"),
    (r"\bsummon\b", "triệu hồi"),
    (r"\bincreases\b", "tăng"),
    (r"\bincrease\b", "tăng"),
    (r"\bdecreases\b", "giảm"),
    (r"\bdecrease\b", "giảm"),
    (r"\breduces\b", "giảm"),
    (r"\breduce\b", "giảm"),
    (r"\bdeals\b", "gây"),
    (r"\bdeal\b", "gây"),
    (r"\bcauses\b", "gây"),
    (r"\bcause\b", "gây"),
    (r"\bgrants\b", "ban"),
    (r"\bgrant\b", "ban"),
    (r"\bgives\b", "cho"),
    (r"\bgive\b", "cho"),
    (r"\badds\b", "cộng"),
    (r"\badd\b", "cộng"),
    (r"\blasts\b", "kéo dài"),
    (r"\blast\b", "kéo dài"),
    (r"\bcreates\b", "tạo"),
    (r"\bcreate\b", "tạo"),
    (r"\bturns\b", "biến"),
    (r"\bturn\b", "biến"),
    (r"\bchance\b", "cơ hội"),
    (r"\bnearby\b", "gần đó"),
    (r"\bpermanent\b", "vĩnh viễn"),
    (r"\bbonus\b", "cộng thêm"),
    (r"\badditional\b", "thêm"),
    (r"\binitial\b", "ban đầu"),
    (r"\barea of effect\b", "diện tác động"),
    (r"\bper second\b", "mỗi giây"),
    (r"\bup to\b", "tối đa"),
    (r"\bcan not\b", "không thể"),
    (r"\bcannot\b", "không thể"),
)

FUNCTION_WORDS = {
    "a": "một", "an": "một", "the": "", "of": "của", "to": "", "for": "trong",
    "and": "và", "or": "hoặc", "with": "với", "from": "từ", "by": "", "on": "lên",
    "in": "trong", "at": "tại", "into": "thành", "over": "trong", "its": "của nó",
    "their": "của chúng", "this": "này", "that": "đó", "which": "mà", "while": "khi",
    "when": "khi", "if": "nếu", "but": "nhưng", "also": "cũng", "only": "chỉ",
    "all": "tất cả", "each": "mỗi", "every": "mỗi", "any": "bất kỳ", "some": "một số",
    "more": "nhiều hơn", "less": "ít hơn", "than": "hơn", "as": "như", "is": "",
    "are": "", "was": "", "be": "", "been": "", "will": "sẽ", "can": "có thể",
    "may": "có thể", "not": "không", "no": "không", "it": "nó", "they": "chúng",
    "them": "chúng", "you": "bạn", "your": "của bạn", "has": "có", "have": "có",
    "had": "có", "does": "", "do": "", "made": "", "make": "",
    "using": "dùng", "used": "dùng", "use": "dùng", "unless": "trừ khi",
    "activated": "kích hoạt", "causing": "khiến", "reduced": "giảm",
    "unable": "không thể", "stopping": "ngăn", "others": "đơn vị khác",
    "attacking": "tấn công", "casting": "thi triển", "cast": "thi triển",
    "rendering": "khiến", "drenches": "tẩm", "tosses": "hất", "air": "không trung",
    "feedback": "phản hồi", "burn": "đốt", "wolf": "sói", "beast": "linh thú",
    "companions": "đồng hành", "companion": "đồng hành",
}


LEXICON = (
    ("movement speed", "tốc độ di chuyển"),
    ("attack rate", "tốc độ đánh"),
    ("attack damage", "sát thương đòn đánh"),
    ("hit points", "sinh lực"),
    ("friendly units", "đơn vị đồng minh"),
    ("enemy units", "đơn vị địch"),
    ("ground units", "đơn vị mặt đất"),
    ("air units", "đơn vị trên không"),
    ("land units", "đơn vị mặt đất"),
    ("non-mechanical", "không phải cỗ máy"),
    ("critical strike", "chí mạng"),
    ("spirit wolves", "Sói Tinh"),
    ("spirit wolf", "Sói Tinh"),
    ("spirit beasts", "Linh Thú"),
    ("spirit beast", "Linh Thú"),
    ("drunken haze", "Hơi Men"),
    ("breath of fire", "Hơi Thở Lửa"),
    ("mana burn", "đốt năng lượng"),
    ("slow poison", "độc làm chậm"),
    ("damage shield", "lá chắn sát thương"),
    ("per second", "mỗi giây"),
    ("area of effect", "diện tác động"),
    ("right-click", "nhấp chuột phải"),
    ("auto-casting", "tự động thi triển"),
    ("nearby", "gần đó"),
    ("friendly", "đồng minh"),
    ("enemy", "địch"),
    ("enemies", "kẻ địch"),
    ("damage", "sát thương"),
    ("health", "sinh lực"),
    ("mana", "năng lượng"),
    ("armor", "giáp"),
    ("cooldown", "hồi chiêu"),
    ("seconds", "giây"),
    ("second", "giây"),
    ("heroes", "tướng"),
    ("hero", "tướng"),
    ("buildings", "công trình"),
    ("building", "công trình"),
    ("units", "đơn vị"),
    ("unit", "đơn vị"),
    ("targets", "mục tiêu"),
    ("target", "mục tiêu"),
    ("attacks", "đòn đánh"),
    ("attack", "đòn đánh"),
    ("spells", "phép"),
    ("spell", "phép"),
    ("abilities", "kỹ năng"),
    ("ability", "kỹ năng"),
    ("chance", "cơ hội"),
    ("bonus", "cộng thêm"),
    ("additional", "thêm"),
    ("initial", "ban đầu"),
    ("permanent", "vĩnh viễn"),
    ("summons", "triệu hồi"),
    ("summon", "triệu hồi"),
    ("increases", "tăng"),
    ("decreases", "giảm"),
    ("reduces", "giảm"),
    ("reduced", "giảm"),
    ("deals", "gây"),
    ("causes", "khiến"),
    ("creates", "tạo"),
    ("gives", "cho"),
    ("grants", "ban"),
    ("lasts", "kéo dài"),
    ("turns", "biến"),
    ("slows", "làm chậm"),
    ("heals", "hồi"),
    ("cannot", "không thể"),
    ("can't", "không thể"),
    ("immune", "miễn nhiễm"),
    ("invisible", "tàng hình"),
    ("activated", "kích hoạt"),
    ("aura", "hào quang"),
    ("shield", "lá chắn"),
    ("barrier", "lá chắn"),
    ("cone", "luồng"),
    ("frost", "băng"),
    ("lightning", "sét"),
    ("control", "điều khiển"),
    ("creeps", "quái"),
    ("above", "trên"),
    ("level", "cấp"),
    ("positive", "có lợi"),
    ("negative", "bất lợi"),
    ("buffs", "hiệu ứng"),
    ("summoned", "được triệu hồi"),
    ("living", "còn sống"),
    ("undead", "Tử Linh"),
    ("half", "một nửa"),
    ("life", "sinh lực"),
    ("essence", "tinh hoa"),
    ("caster", "người thi triển"),
    ("protecting", "bảo vệ"),
    ("surrounds", "bao quanh"),
    ("impenetrable", "không thể xuyên phá"),
    ("bound", "bị trói"),
    ("ground", "mặt đất"),
    ("air", "trên không"),
    ("ensnared", "bị trói"),
    ("though", "như thể"),
    ("were", "là"),
    ("back", "trở lại"),
    ("primary", "chính"),
    ("ranged", "tầm xa"),
    ("melee", "cận chiến"),
    ("ethereal", "linh thể"),
    ("creatures", "sinh vật"),
    ("certain", "một số"),
    ("greater", "mạnh hơn"),
    ("effect", "hiệu ứng"),
    ("upon", "vào"),
    ("breathes", "phun"),
    ("takes", "chiếm"),
    ("used", "dùng"),
    ("stops", "ngăn"),
    ("affecting", "tác động"),
    ("that", ""),
    ("which", ""),
    ("this", "này"),
    ("these", "những"),
    ("their", "của chúng"),
    ("its", "của nó"),
    ("a", "một"),
    ("an", "một"),
    ("the", ""),
    ("of", "của"),
    ("and", "và"),
    ("or", "hoặc"),
    ("with", "với"),
    ("from", "từ"),
    ("into", "thành"),
    ("for", "trong"),
    ("in", "trong"),
    ("on", "lên"),
    ("at", "vào"),
    ("by", ""),
    ("to", ""),
    ("is", ""),
    ("are", ""),
    ("be", ""),
    ("it", "nó"),
    ("they", "chúng"),
    ("them", "chúng"),
    ("but", "nhưng"),
    ("not", "không"),
    ("can", "có thể"),
    ("will", "sẽ"),
    ("all", "mọi"),
    ("each", "mỗi"),
    ("up", "tối đa"),
    ("so", "để"),
    ("as", "như"),
    ("when", "khi"),
    ("while", "khi"),
    ("immunity", "miễn nhiễm"),
    ("alcohol", "rượu"),
    ("drenches", "tẩm"),
    ("causing", "khiến"),
    ("have", "có"),
    ("miss", "trượt"),
    ("ignite", "bốc cháy"),
    ("take", "nhận"),
    ("burn", "thiêu đốt"),
    ("regeneration", "hồi phục"),
    ("additional", "thêm"),
    ("adds", "cộng"),
    ("killed", "bị hạ"),
    ("under", "dưới"),
    ("effect", "hiệu ứng"),
    ("will", "sẽ"),
    ("turn", "biến"),
    ("into", "thành"),
    ("skeletons", "bộ xương"),
    ("cold", "băng"),
    ("slows", "làm chậm"),
    ("drains", "rút"),
    ("shot", "phát"),
    ("fired", "bắn"),
    ("consumes", "nuốt"),
    ("slowly", "từ từ"),
    ("digesting", "tiêu hóa"),
    ("dealing", "gây"),
    ("if", "nếu"),
    ("still", "vẫn"),
    ("released", "được thả"),
    ("devoured", "bị nuốt"),
    ("black arrow", "Mũi Tên Đen"),
    ("right-click to activate auto-casting", "nhấp chuột phải để bật tự động thi triển"),
    ("right-click to deactivate auto-casting", "nhấp chuột phải để tắt tự động thi triển"),
    ("clockwerk goblins", "Goblin Máy"),
    ("clockwerk goblin", "Goblin Máy"),
    ("area of effect", "diện tác động"),
    ("dealing", "gây"),
    ("causing", "khiến"),
    ("automatically", "tự động"),
    ("constructs", "xây"),
    ("factory", "xưởng"),
    ("goblins", "Goblin"),
    ("goblin", "Goblin"),
    ("tinker", "Thợ Máy"),
    ("bombards", "bắn phá"),
    ("rockets", "hỏa tiễn"),
    ("flames", "ngọn lửa"),
    ("explode", "phát nổ"),
    ("explosion", "vụ nổ"),
    ("mechanical", "cơ khí"),
    ("powerful", "mạnh"),
    ("creature", "sinh vật"),
    ("strength", "sức mạnh"),
    ("slowing", "làm chậm"),
    ("ground", "mặt đất"),
    ("death", "tử vong"),
    ("dies", "chết"),
    ("small", "nhỏ"),
    ("times", "lần"),
    ("time", "thời gian"),
    ("waves", "đợt"),
    ("wave", "đợt"),
    ("calls", "triệu hồi"),
    ("fire", "lửa"),
    ("land", "mặt đất"),
    ("form", "tạo"),
    ("most", "nhiều nhất"),
    ("much", "nhiều"),
    ("only", "chỉ"),
    ("bolt", "tia"),
    ("arrow", "mũi tên"),
    ("has", "có"),
    ("have", "có"),
    ("does", "gây"),
    ("adds", "cộng"),
    ("which", ""),
    ("upon", "vào"),
    ("under", "dưới"),
    ("while", "khi"),
    ("over", "trong"),
    ("your", "của bạn"),
    ("robo", "máy"),
    ("activate", "bật"),
    ("deactivate", "tắt"),
    ("casting", "thi triển"),
    ("cast", "thi triển"),
    ("absorbs", "hấp thụ"),
    ("storm", "bão"),
    ("also", "cũng"),
    ("use", "dùng"),
    ("strike", "đòn"),
    ("points", "điểm"),
    ("point", "điểm"),
    ("companions", "đồng hành"),
    ("companion", "đồng hành"),
    ("less", "ít hơn"),
    ("more", "nhiều hơn"),
    ("attacking", "tấn công"),
    ("every", "mỗi"),
    ("all", "mọi"),
    ("shield", "lá chắn"),
    ("heal", "hồi"),
    ("heals", "hồi"),
    ("invisible", "tàng hình"),
    ("regeneration", "hồi phục"),
    ("consumes", "nuốt"),
    ("stuns", "gây choáng"),
    ("negative", "bất lợi"),
    ("certain", "một số"),
    ("poison", "độc"),
    ("drains", "rút"),
    ("wolf", "sói"),
    ("beast", "linh thú"),
    ("area", "vùng"),
    ("goblin", "Goblin"),
)


def translate_phrase(text, names):
    protected = []

    def hold_name(match):
        return hold(protected, translated_name(match.group(0), names))

    working = text
    for source, target in LEXICON:
        working = re.sub(
            rf"\b{re.escape(source)}\b",
            lambda match, replacement=target: hold(protected, replacement),
            working,
            flags=re.IGNORECASE,
        )
    return finish_phrase(working, protected, names)


def hold(protected, value):
    protected.append(value)
    return f"⟦{len(protected) - 1}⟧"


def finish_phrase(working, protected, names):
    def hold_name(match):
        return hold(protected, translated_name(match.group(0), names))

    working = re.sub(r"\b[A-Z][A-Za-z' -]{2,}\b", hold_name, working)
    for index, original in enumerate(protected):
        working = working.replace(f"⟦{index}⟧", original)
    working = re.sub(r"\s+([,.;:!?])", r"\1", working)
    working = re.sub(r"\s{2,}", " ", working)
    return unicodedata.normalize("NFC", working)


def compose(source, names):
    pieces = []
    cursor = 0
    for token in TOKENS.finditer(source):
        pieces.append(translate_span(source[cursor:token.start()], names))
        pieces.append(token.group(0))
        cursor = token.end()
    pieces.append(translate_span(source[cursor:], names))
    return unicodedata.normalize("NFC", "".join(pieces))


def translate_span(text, names):
    match = re.fullmatch(r"(\s*)(.*?)(\s*)", text, flags=re.DOTALL)
    translated = translate_phrase(match.group(2), names)
    return f"{match.group(1)}{translated}{match.group(3)}"


def main():
    names = load_names()
    generated = json.loads(read_text(ROOT / "translations/ability-generated.json"))
    rough = re.compile(
        r"ức độ|Không\.|Cuối cùng|chogiây|giao dịch|Thỉnh gọi|Lời triệu|"
        r"|\b(?:the|and|with|from|this|that|deals?|gives?|summons?|lasts?|"
        r"damage|seconds?|enemy|friendly|attack|movement|ability|units?|chance|"
        r"target|nearby|spell|heroes?|health|armor|speed|cooldown)\b",
        re.IGNORECASE,
    )
    repaired = 0
    failed = []
    for path in ABILITY_FILES:
        relative = f"units/{path.name}"
        values = generated.setdefault(relative, {})
        for entry in find_strings(relative, read_text(path)):
            key = entry_key(entry)
            current = values.get(key, "")
            stripped = re.sub(r"<[^>]+>|\|[cC][0-9a-fA-F]{8}|\|[rRnNtT]", " ", current)
            if preserve(entry.original, current) and not rough.search(stripped):
                continue
            candidate = compose(entry.original, names)
            if preserve(entry.original, candidate):
                values[key] = candidate
                repaired += 1
            else:
                failed.append({"file": relative, "key": key, "source": entry.original, "target": candidate})
    save_json(ROOT / "translations/ability-generated.json", generated)
    save_json(ROOT / "workspace/ability-compose-failures.json", failed)
    print(json.dumps({"repaired": repaired, "failed": len(failed)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
