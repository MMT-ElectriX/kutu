"""Writes THIRD-PARTY-NOTICES.txt for a Kutu build: what Kutu ships, under which licenses, with the full texts.
build_exe.bat puts it next to Kutu.exe, so the installer carries it and Settings -> About can open it.

    python scripts/notices.py <output file>

Versions and texts come from what is installed right now (the same Python and packages PyInstaller
just bundled), with copies in licenses/ as a fallback.
"""
import importlib.metadata as md
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kutu_app import REPO_URL, __version__  # noqa: E402

LIC = ROOT / "licenses"


def version(dist: str) -> str:
    try:
        return md.version(dist)
    except md.PackageNotFoundError:
        return "?"


def dist_license(dist: str) -> str:
    try:
        files = md.distribution(dist).files or []
    except md.PackageNotFoundError:
        return ""
    texts = [f.read_text() for f in files if f.name.upper().startswith(("LICENSE", "COPYING"))]
    return "\n\n".join(t for t in texts if t)


def python_license() -> str:
    # the Windows Python install's LICENSE.txt also covers what that build bundles (OpenSSL, libffi, zlib...)
    for p in (Path(sys.base_prefix) / "LICENSE.txt", Path(sys.base_prefix) / "LICENSE"):
        if p.is_file():
            return p.read_text(encoding="utf-8", errors="replace")
    return (LIC / "Python.txt").read_text(encoding="utf-8")


def qt_version() -> str:
    try:
        from PySide6.QtCore import qVersion
        return qVersion()
    except Exception:
        return "?"


def build() -> str:
    pyside = version("PySide6_Essentials") if version("PySide6_Essentials") != "?" else version("PySide6")
    head = f"""Kutu {__version__}: third-party notices
{'=' * 40}

Kutu is open source under the MIT License: {REPO_URL}
It is built with the software below. Thank you to everyone who makes it.


INCLUDED IN KUTU

  Python {platform.python_version()}
      Python Software Foundation License        https://www.python.org
  Qt {qt_version()} through PySide6 {pyside} and Shiboken6
      GNU Lesser General Public License v3      https://www.qt.io  https://doc.qt.io/qtforpython-6/
  Pillow {version('pillow')}
      MIT-CMU License                           https://python-pillow.org
  truststore {version('truststore')}
      MIT License                               https://github.com/sethmlarson/truststore
  certifi {version('certifi')}
      Mozilla Public License 2.0                https://github.com/certifi/python-certifi
  Inter typeface
      SIL Open Font License 1.1                 https://rsms.me/inter/


DOWNLOADED BY KUTU FROM THEIR OFFICIAL SOURCES (not part of the installer)

  yt-dlp       The Unlicense                    https://github.com/yt-dlp/yt-dlp
  FFmpeg       GNU GPL v3 (gyan.dev build)      https://ffmpeg.org  https://www.gyan.dev/ffmpeg/builds/
  Deno         MIT License                      https://deno.com


ABOUT QT AND THE LGPL

Kutu uses Qt through PySide6 under the GNU LGPL v3. Qt's libraries are separate files in Kutu's
"_internal" folder (Qt6*.dll, the PySide6 and shiboken6 folders), and you may replace them with your
own build of the same versions. Source code:
  Kutu       {REPO_URL}
  Qt         https://code.qt.io  and  https://download.qt.io/official_releases/qt/
  PySide6    https://code.qt.io/cgit/pyside/pyside-setup.git/
Qt itself contains third-party components; they and their licenses are listed at
https://doc.qt.io/qt-6/licenses-used-in-qt.html

"""
    sections = [
        ("Kutu (MIT License)", (ROOT / "LICENSE").read_text(encoding="utf-8")),
        ("Python", python_license()),
        ("Qt, PySide6, Shiboken6: GNU Lesser General Public License v3", (LIC / "LGPL-3.0.txt").read_text(encoding="utf-8")),
        ("GNU General Public License v3 (the LGPL v3 builds on it)", (LIC / "GPL-3.0.txt").read_text(encoding="utf-8")),
        ("Pillow", dist_license("pillow") or "MIT-CMU License, see https://github.com/python-pillow/Pillow/blob/main/LICENSE"),
        ("truststore", dist_license("truststore") or "MIT License, see https://github.com/sethmlarson/truststore/blob/main/LICENSE"),
        ("certifi: Mozilla Public License 2.0 (unmodified; source at https://github.com/certifi/python-certifi)",
         dist_license("certifi") or "Mozilla Public License 2.0, see https://mozilla.org/MPL/2.0/"),
        ("Inter typeface: SIL Open Font License 1.1", (ROOT / "assets" / "fonts" / "LICENSE-Inter.txt").read_text(encoding="utf-8")),
    ]
    body = "\n\n".join(f"{'#' * 72}\n# {title}\n{'#' * 72}\n\n{text.strip()}\n" for title, text in sections)
    return head + "\nFULL LICENSE TEXTS\n\n" + body


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "THIRD-PARTY-NOTICES.txt")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(), encoding="utf-8", newline="\r\n")
    print(f"Wrote {out}")
