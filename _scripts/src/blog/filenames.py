"""Turn titles and names into the filenames that set the site's URLs."""

from __future__ import annotations

import re
import unicodedata


def _spell_out_ampersand(name: str) -> str:
    """Return a name in lowercase with " & " as " and ".

    An "&" must not vanish from a URL. Raises ValueError for one without
    whitespace on both sides ("S&N", "S &", "S && N", "S &amp; N").
    """
    spelled = re.sub(r"\s&\s", " and ", name.lower())
    if "&" in spelled:
        raise ValueError(f"{name!r} has an '&' without whitespace on both sides")
    return spelled


def _checked(stem: str, name: str) -> str:
    if not stem:
        raise ValueError(f"{name!r} has no letters or digits for a filename")
    return stem


def review_stem(title: str) -> str:
    """Return the filename of a review, without its extension.

    Drops apostrophes, straight or curly; every other run of punctuation becomes one underscore.
    """
    stem = re.sub("['\u2018\u2019]", "", _spell_out_ampersand(title))
    stem = re.sub(r"[^\w]+", "_", unicodedata.normalize("NFC", stem))
    return _checked(stem.strip("_"), title)


def page_stem(name: str) -> str:
    """Return the filename of an author or series page, without its extension.

    Keeps hyphens; every other run of punctuation, apostrophes included,
    becomes one underscore.
    """
    stem = re.sub(r"[^\w\-]+", "_", _spell_out_ampersand(name))
    return _checked(re.sub(r"_+", "_", stem).strip("_"), name)
