"""Writes dist\\SHA256SUMS for the release files ("<hash>  <name>" lines, like yt-dlp's).
Kutu's updater refuses any installer whose hash isn't in this file, so it ships with every release."""
import hashlib
import sys
from pathlib import Path

dist = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
lines = []
for f in sorted(dist.glob("Kutu-Setup-*.exe")):
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    lines.append(f"{h}  {f.name}")
(dist / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
