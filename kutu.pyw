"""Kutu — simple media toolbox. Double-click Kutu.bat to run."""
import sys
import traceback
from pathlib import Path

try:
    from kutu_app.ui import run
    run()
except SystemExit:
    raise
except BaseException:
    # pythonw has no console, so a crash would be invisible: save it and say so
    # next to the logs (the exe's own folder may be read-only, e.g. Program Files)
    import os
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Kutu" / "logs"
    log = base / "kutu_crash.txt"
    try:
        base.mkdir(parents=True, exist_ok=True)
        log.write_text(traceback.format_exc(), encoding="utf-8")
    except OSError:
        log = Path("(could not be saved)")
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, f"Kutu crashed. Details saved to:\n{log}", "Kutu", 0x10)
    except Exception:
        pass
