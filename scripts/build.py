"""Builds Kutu: dist\\Kutu\\Kutu.exe, then the installer dist\\Kutu-Setup.exe and dist\\SHA256SUMS.
build_exe.bat runs this on your PC, and GitHub runs the same file for every release, so both builds
are made the same way.

    python scripts/build.py              everything
    python scripts/build.py --no-installer   only dist\\Kutu (no Inno Setup needed)

Needs PyInstaller (requirements-build.txt) and, for the installer, Inno Setup 6.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "dist"
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(ROOT))
from kutu_app import __version__  # noqa: E402

# PyInstaller's scratch files stay out of the project folder
WORK = Path(os.environ.get("LOCALAPPDATA") or ROOT) / ("Kutu/build" if os.environ.get("LOCALAPPDATA") else "build")


class BuildError(Exception):
    pass


def run(*cmd: str):
    print("\n>", " ".join(f'"{c}"' if " " in c else c for c in cmd), flush=True)
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        raise BuildError(f"{Path(cmd[1] if cmd[0] == sys.executable else cmd[0]).name} failed")


def find_iscc() -> str | None:
    found = shutil.which("ISCC")
    if found:
        return found
    for base in (os.environ.get("LOCALAPPDATA", "") + r"\Programs", os.environ.get("ProgramFiles(x86)", ""),
                 os.environ.get("ProgramFiles", "")):
        p = Path(base) / "Inno Setup 6" / "ISCC.exe"
        if base and p.is_file():
            return str(p)
    return None


def build_app():
    if (DIST / "Kutu").exists():
        shutil.rmtree(DIST / "Kutu")  # build_exe.bat already explains when Windows won't allow this
    version_file = WORK / "version.txt"
    run(sys.executable, str(SCRIPTS / "version_info.py"), str(version_file))
    sep = ";" if os.name == "nt" else ":"
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", "Kutu",
        "--icon", str(ROOT / "assets" / "kutu.ico"), "--add-data", f"{ROOT / 'assets'}{sep}assets",
        "--hidden-import", "truststore._windows",  # imported only on Windows, so make sure it's packed
        "--version-file", str(version_file), "--workpath", str(WORK), "--specpath", str(WORK),
        "--distpath", str(DIST), str(ROOT / "kutu.pyw"))
    run(sys.executable, str(SCRIPTS / "notices.py"), str(DIST / "Kutu" / "THIRD-PARTY-NOTICES.txt"))
    print(f"\nBuilt: dist\\Kutu\\Kutu.exe (Kutu {__version__})")


def build_installer() -> bool:
    iscc = find_iscc()
    if not iscc:
        print("\nInno Setup isn't installed, so no installer was made. To get it: winget install JRSoftware.InnoSetup")
        return False
    for old in DIST.glob("Kutu-Setup*.exe"):
        old.unlink()
    run(iscc, "/Q", f"/DAppVersion={__version__}", str(ROOT / "installer" / "kutu.iss"))
    run(sys.executable, str(SCRIPTS / "checksums.py"), str(DIST))
    print(f"\nBuilt: dist\\Kutu-Setup.exe (Kutu {__version__}) and dist\\SHA256SUMS")
    return True


def main(argv: list[str]) -> int:
    try:
        build_app()
        if "--no-installer" not in argv:
            if not build_installer() and "--require-installer" in argv:
                return 1
    except BuildError as e:
        print(f"\nBuild failed: {e}. The lines above say why.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
