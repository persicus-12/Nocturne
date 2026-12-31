import json
from pathlib import Path
from typing import Literal, Dict

# Lang = Literal["fa", "en"]

# class I18n:
#     def __init__(self, lang: Lang = "fa"):
#         self.lang: Lang = lang
#         self._bundles: Dict[str, str] = {}
#         self._load(lang)

#     def _load(self, lang: Lang):
#         base = Path(__file__).parent
#         file = base / f"strings.{lang}.json"
#         with open(file, "r", encoding="utf-8") as f:
#             self._bundles = json.load(f)
#         self.lang = lang

#     def t(self, key: str, default: str = "") -> str:
#         return self._bundles.get(key, default or key)

#     def switch(self, lang: Lang):
#         if lang != self.lang:
#             self._load(lang)



# app/i18n/service.py
import json
import os
import sys


def resource_path(relative: str) -> str:
    """
    مسیر فایل‌های resource (json و ...) را در حالت عادی و PyInstaller
    به‌درستی برمی‌گرداند.
    """
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.abspath(".")

    return os.path.join(base, relative)


class I18n:
    def __init__(self, lang: str = "fa"):
        self.lang = lang
        self.strings = {}
        self._load(self.lang)

    def _load(self, lang: str):
        rel = os.path.join("app", "i18n", f"strings.{lang}.json")
        path = resource_path(rel)
        with open(path, "r", encoding="utf-8") as f:
            self.strings = json.load(f)

    def switch(self, lang: str):
        self.lang = lang
        self._load(lang)

    def t(self, key: str) -> str:
        return self.strings.get(key, key)
