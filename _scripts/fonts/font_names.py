"""Rename a subset CFF font in both its name table and its CFF table.

A subset must not present itself as the font it came from, so each subset
script replaces the family, full, and PostScript names. Browsers and font
tools read them from both places.
"""

from fontTools.ttLib import TTFont

FAMILY_NAME_ID = 1
POSTSCRIPT_NAME_ID = 6


def write_names(font: TTFont, names: dict[int, str]) -> None:
    """Set each name ID in `names`, and copy the family and PostScript names into CFF."""
    name_table = font["name"]
    for name_id, text in names.items():
        name_table.setName(text, name_id, 3, 1, 0x409)  # Windows, Unicode BMP, English
        name_table.setName(text, name_id, 1, 0, 0)  # Macintosh, Roman, English

    family = names[FAMILY_NAME_ID]
    postscript_name = names[POSTSCRIPT_NAME_ID]
    cff = font["CFF "].cff
    cff.fontNames = [postscript_name]
    top = cff.topDictIndex[0]
    top.FullName = family
    top.FamilyName = family
