"""Writes the Windows version resource for Kutu.exe (right-click -> Properties -> Details) from
kutu_app.__version__, so the exe and the app always agree. Used by build_exe.bat:
    python scripts/version_info.py <output file>
    python scripts/version_info.py --print      (just prints the version)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kutu_app import REPO_URL, __version__  # noqa: E402

if sys.argv[1:] == ["--print"]:  # just the version, for build_exe.bat
    print(__version__)
    sys.exit(0)

nums = tuple(int(x) for x in __version__.split(".")) + (0,)
text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={nums}, prodvers={nums}, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', 'Kutu contributors'),
      StringStruct('FileDescription', 'Kutu media toolbox'),
      StringStruct('FileVersion', '{__version__}'),
      StringStruct('InternalName', 'Kutu'),
      StringStruct('LegalCopyright', 'MIT License, Kutu contributors'),
      StringStruct('OriginalFilename', 'Kutu.exe'),
      StringStruct('ProductName', 'Kutu'),
      StringStruct('ProductVersion', '{__version__}'),
      StringStruct('Comments', '{REPO_URL}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
Path(sys.argv[1]).parent.mkdir(parents=True, exist_ok=True)
Path(sys.argv[1]).write_text(text, encoding="utf-8")
print(f"Kutu {__version__}")
