"""The installer script (Inno Setup only runs on Windows, so this checks its pieces): every language
has its Responsible use page, page titles and messages, and the files Inno Setup reads are UTF-8 with BOM."""
import re
from pathlib import Path

import pytest

DIR = Path(__file__).resolve().parent.parent / "installer"
ISS = (DIR / "kutu.iss").read_text(encoding="utf-8-sig")
LANGS = re.findall(r'^Name: "(\w+)"; MessagesFile: "[^"]+"; LicenseFile: "([^"]+)"', ISS, re.M)


def test_six_languages_each_with_responsible_use():
    assert len(LANGS) == 6
    for lang, lic in LANGS:
        f = DIR / lic
        assert f.read_bytes().startswith(b"\xef\xbb\xbf"), f"{lic} needs a UTF-8 BOM or Inno shows mojibake"
        text = f.read_text(encoding="utf-8-sig")
        assert text.count("•") == 3 and "github.com/MMT-ElectriX/kutu/blob/main/LICENSE" in text, lic


@pytest.mark.parametrize("key", ["KutuOpen", "SameVersion", "NewerVersion", "WizardLicense", "LicenseLabel", "LicenseLabel3"])
def test_every_language_has_every_message(key):
    missing = [lang for lang, _ in LANGS if not re.search(rf"^{lang}\.{key}=.+$", ISS, re.M)]
    assert not missing, f"{key} missing for {missing}"


def test_version_placeholders():
    for lang, _ in LANGS:
        same = re.search(rf"^{lang}\.SameVersion=(.+)$", ISS, re.M).group(1)
        newer = re.search(rf"^{lang}\.NewerVersion=(.+)$", ISS, re.M).group(1)
        assert "%1" in same and "%1" in newer and "%2" in newer, lang


def test_script_is_utf8_with_bom():
    assert (DIR / "kutu.iss").read_bytes().startswith(b"\xef\xbb\xbf")
