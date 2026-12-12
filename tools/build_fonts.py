#!/usr/bin/env python3
"""Build the static fonts the skin uses. Needs fontTools and skia-pathops
(pip install fonttools skia-pathops).

    python3 tools/build_fonts.py icons path/to/MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf
    python3 tools/build_fonts.py cjk   path/to/NotoSansCJKsc-VF.ttf

Sources: Material Symbols from github.com/google/material-design-icons
(variablefont/), Noto Sans CJK from github.com/notofonts/noto-cjk
(Sans/Variable/TTF/NotoSansCJKsc-VF.ttf: the only TrueType-outline release of
the pan-CJK fonts; the static releases are CFF only).

icons: Kodi cannot set variation axes, so it would only ever render the default
       instance of a variable font. Material Symbols is pinned to two static
       instances (filled and outlined) and its ligature tables are dropped; the
       skin addresses icons by code point. Overlapping contours are merged
       (skia-pathops), because FreeType draws seams where they overlap.
cjk:   Kodi 21 loads CFF-flavoured OpenType (.otf) without error but draws no
       glyphs, so the official TrueType variable font is used instead and pinned
       to Regular, Medium and Bold (its default instance is Thin). Layout
       features Kodi never applies (it shapes without a language tag) are
       dropped, which also drops the region alternates they reference.
       Output goes to the font add-on, addons/resource.font.aurelia/resources/.
"""
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fonts"                                           # icon fonts ship with the skin
CJK_OUT = ROOT / "addons" / "resource.font.aurelia" / "resources"  # CJK fonts ship as their own add-on

# --------------------------------------------------------------------------- icons
STYLE = "Rounded"
BASE_AXES = {"wght": 400, "GRAD": 0, "opsz": 48}  # opsz 48 suits 1080p icons at 32-96 px
INSTANCES = {
    "Fill": {"FILL": 1},  # solid glyphs, the default look (as in Jellyfin web)
    "Line": {"FILL": 0},  # outlined glyphs, for "off" states such as not favourite
}


def rename(font: TTFont, family: str) -> None:
    for rec in list(font["name"].names):
        if rec.nameID in (1, 4, 16):
            rec.string = family
        elif rec.nameID == 6:
            rec.string = family.replace(" ", "")
        elif rec.nameID in (2, 17):
            rec.string = "Regular"


def build_icons(vf_path: Path) -> None:
    for suffix, axes in INSTANCES.items():
        # Overlapping contours (the Rounded style is built from them) leave faint seams
        # when FreeType anti-aliases a glyph, so the static instances get merged outlines.
        static = instancer.instantiateVariableFont(TTFont(vf_path), {**BASE_AXES, **axes}, inplace=False,
                                                   overlap=instancer.OverlapMode.REMOVE)
        options = subset.Options()
        options.layout_features = []
        options.notdef_outline = True
        options.hinting = False
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=static.getBestCmap().keys())
        subsetter.subset(static)
        rename(static, f"Material Symbols {STYLE} {suffix}")
        out = OUT / f"MaterialSymbols{STYLE}-{suffix}.ttf"
        static.save(out)
        print(f"{out.relative_to(ROOT)}  {out.stat().st_size / 1024:.0f} KB")


# --------------------------------------------------------------------------- CJK
KEEP_FEATURES = ["kern", "liga", "ccmp", "calt", "mark", "mkmk", "palt"]


CJK_FAMILY = "Noto Sans CJK SC"
CJK_WEIGHTS = {"Regular": 400, "Medium": 500, "Bold": 700}


def name_cjk(font: TTFont, style: str, weight: int) -> None:
    """Name a static instance the way the official static fonts are named."""
    ribbi = style in ("Regular", "Bold")  # styles a legacy family can hold
    names = {
        1: CJK_FAMILY if ribbi else f"{CJK_FAMILY} {style}",
        2: style if ribbi else "Regular",
        4: f"{CJK_FAMILY} {style}",
        6: f"NotoSansCJKsc-{style}",
        16: CJK_FAMILY,
        17: style,
    }
    table = font["name"]
    table.names = [rec for rec in table.names if rec.nameID not in (3, 16, 17, 25)]
    for name_id, text in names.items():
        table.setName(text, name_id, 3, 1, 0x409)
        table.setName(text, name_id, 1, 0, 0)
    table.setName(f"{CJK_FAMILY} {style}; 2.004; static", 3, 3, 1, 0x409)
    os2 = font["OS/2"]
    os2.usWeightClass = weight
    bold = style == "Bold"
    os2.fsSelection = (os2.fsSelection & ~0b1100001) | (1 << 5 if bold else 1 << 6)
    font["head"].macStyle = 1 if bold else 0


def build_cjk(vf_path: Path) -> None:
    for style, weight in CJK_WEIGHTS.items():
        font = instancer.instantiateVariableFont(TTFont(vf_path), {"wght": weight}, inplace=True)
        options = subset.Options()
        options.layout_features = KEEP_FEATURES
        options.notdef_outline = True
        options.hinting = False
        options.glyph_names = False  # 65k glyph names overflow post format 2
        options.name_IDs = ["*"]
        options.name_languages = ["*"]
        options.drop_tables += ["vhea", "vmtx", "VORG", "BASE", "DSIG", "STAT"]
        subsetter = subset.Subsetter(options)
        subsetter.populate(unicodes=font.getBestCmap().keys())
        subsetter.subset(font)
        name_cjk(font, style, weight)
        out = CJK_OUT / f"NotoSansCJKsc-{style}.ttf"
        font.save(out)
        print(f"{out.relative_to(ROOT)}  {out.stat().st_size / 1048576:.1f} MB")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("icons", "cjk"):
        sys.exit(__doc__)
    if sys.argv[1] == "icons":
        build_icons(Path(sys.argv[2]))
    else:
        build_cjk(Path(sys.argv[2]))
