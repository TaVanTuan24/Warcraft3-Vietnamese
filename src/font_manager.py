"""Validate the full Vietnamese NFC alphabet and produce a static TrueType font."""

import argparse
import unicodedata
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

BASES = "aăâeêioôơuưy"
TONES = ("", "\u0300", "\u0301", "\u0303", "\u0309", "\u0323")
VIETNAMESE = {
    ord(unicodedata.normalize("NFC", base + tone))
    for base in BASES + BASES.upper() for tone in TONES
} | set(map(ord, "đĐ–"))


def inspect(font):
    cmap = font.getBestCmap()
    missing = sorted(VIETNAMESE - cmap.keys())
    assert all(font["hmtx"][cmap[code]][0] > 0 for code in VIETNAMESE if code in cmap)
    return missing


def make(source, output):
    with TTFont(source, recalcTimestamp=False) as variable:
        font = instantiateVariableFont(variable, {"wght": 500}, updateFontNames=True)
        if missing := inspect(font):
            raise ValueError(f"Missing Vietnamese codepoints: {missing}")
        assert "fvar" not in font and "glyf" in font
        output.parent.mkdir(parents=True, exist_ok=True)
        font.save(output)
    with TTFont(output) as font:
        if inspect(font):
            raise ValueError("Saved font failed glyph validation")
        print(f"{font['name'].getDebugName(1)} checked for {len(VIETNAMESE)} characters")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make(args.source, args.output)
