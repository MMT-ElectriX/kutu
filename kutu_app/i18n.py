"""Kutu's texts. Each language is one file in assets/lang/<code>.json (see TRANSLATING.md).

A text is either a string, or for counts a set of plural forms picked by {n}:
    "n_videos": {"one": "{n} видео", "few": "{n} видео", "many": "{n} видео", "other": "{n} видео"}
Missing texts fall back to English, so a half-finished translation still works.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Union

Text = Union[str, dict]


def _lang_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / "assets" / "lang"
    return Path(__file__).resolve().parent.parent / "assets" / "lang"


def _load() -> tuple[dict[str, dict[str, Text]], dict[str, dict]]:
    strings, meta = {}, {}
    for f in sorted(_lang_dir().glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue  # a broken file shouldn't take Kutu down; the tests point it out
        meta[f.stem] = data.pop("_meta", {}) or {}
        strings[f.stem] = data
    return strings, meta


STRINGS, META = _load()


def languages() -> list[tuple[str, str]]:
    """(code, name in its own language), English first, then by code."""
    codes = sorted(STRINGS, key=lambda c: (c != "en", c))
    return [(c, META.get(c, {}).get("name") or c) for c in codes]


def plural_form(lang: str, n: int) -> str:
    """CLDR plural category for whole numbers."""
    n = abs(int(n))
    if lang in ("ru", "uk", "be"):
        if n % 10 == 1 and n % 100 != 11:
            return "one"
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            return "few"
        return "many"
    if lang == "pl":
        if n == 1:
            return "one"
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            return "few"
        return "many"
    if lang in ("fr", "pt"):
        return "one" if n in (0, 1) else "other"
    if lang in ("ar",):
        return {0: "zero", 1: "one", 2: "two"}.get(n) or ("few" if 3 <= n % 100 <= 10 else "many" if n % 100 >= 11 else "other")
    if lang in ("zh", "ja", "ko", "id", "vi", "th"):
        return "other"
    return "one" if n == 1 else "other"


class Tr:
    def __init__(self, lang: str = "en"):
        self.lang = lang if lang in STRINGS else "en"

    def _raw(self, key: str) -> Text:
        return STRINGS.get(self.lang, {}).get(key) or STRINGS.get("en", {}).get(key) or key

    def __call__(self, key: str, **kw) -> str:
        s = self._raw(key)
        if isinstance(s, dict):
            lang = self.lang if key in STRINGS.get(self.lang, {}) else "en"
            s = s.get(plural_form(lang, kw.get("n", 0))) or s.get("other") or next(iter(s.values()))
        return s.format(**kw) if kw else s
