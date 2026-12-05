"""The third-party notices a build ships: every included component with its full license text."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_notices_cover_everything(tmp_path):
    out = tmp_path / "THIRD-PARTY-NOTICES.txt"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "notices.py"), str(out)], check=True, capture_output=True)
    text = out.read_text(encoding="utf-8")
    for needle in ("MIT License", "PYTHON SOFTWARE FOUNDATION LICENSE", "GNU LESSER GENERAL PUBLIC LICENSE",
                   "GNU GENERAL PUBLIC LICENSE", "SIL OPEN FONT LICENSE", "Pillow", "truststore", "certifi", "Mozilla Public License", "yt-dlp", "FFmpeg", "Deno",
                   "code.qt.io"):
        assert needle in text, f"{needle} missing from the notices"
    assert len(text) > 60_000, "the full license texts should be in there, not just names"
