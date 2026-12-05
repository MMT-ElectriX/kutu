"""Downloads yt-dlp, FFmpeg and Deno into a folder the same way Kutu does on first start (official sources,
checksums verified). GitHub's build uses it so the tests run against the real helpers:
    python scripts/get_helpers.py <folder>
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

dest = Path(sys.argv[1]).resolve()
dest.mkdir(parents=True, exist_ok=True)
os.environ["KUTU_BIN"] = str(dest)
from kutu_app.tools import SOURCES, Tools  # noqa: E402

shown = {}


def progress(name, pct):
    if pct == "done":
        print(f"{name}: ready", flush=True)
        return
    step = None if pct is None else int(pct // 25) * 25
    if shown.get(name) != step:
        shown[name] = step
        print(f"{name}: {'…' if step is None else f'{step}%'}", flush=True)


t = Tools()
t.install(list(SOURCES), progress)
missing = t.missing()
if missing:
    sys.exit(f"Still missing after install: {', '.join(missing)}")
print("Helpers ready in", dest)
