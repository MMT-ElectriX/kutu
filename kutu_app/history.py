"""Download/convert history, stored in %LOCALAPPDATA%\\Kutu (never re-downloads anything).

history.json  — the entries
thumbs/<id>.jpg — small thumbnail saved once, when the job ran
logs/<id>.txt — the Details log of that job
"""
from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path
from typing import Optional

from .tools import data_dir

MAX_ENTRIES = 300


class History:
    def __init__(self, root: Optional[Path] = None):
        self.root = root or data_dir()
        self.file = self.root / "history.json"
        self.logs = self.root / "logs"
        self.thumbs = self.root / "thumbs"
        self.logs.mkdir(parents=True, exist_ok=True)
        self.thumbs.mkdir(parents=True, exist_ok=True)
        self.entries: list[dict] = self._load()
        changed = False
        for e in self.entries:  # Kutu was closed mid-job
            if e.get("status") in ("running", "queued"):
                e["status"], e["error"] = "failed", "err_interrupted"
                changed = True
        if changed:
            self.save()

    def _load(self) -> list[dict]:
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    version = 0  # bumps on every change: lists rebuild only when something actually changed

    def save(self):
        self.version += 1
        tmp = self.file.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(self.entries, ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(tmp, self.file)
        except OSError:
            pass  # disk full / file locked by antivirus: history is a convenience, never worth a crash

    def add(self, **fields) -> dict:
        e = {"id": uuid.uuid4().hex[:12], "time": time.time(), "status": "running", "files": [], **fields}
        self.entries.insert(0, e)
        for old in self.entries[MAX_ENTRIES:]:
            self._drop_files(old)
        del self.entries[MAX_ENTRIES:]
        self.save()
        return e

    def update(self, eid: str, **fields):
        for e in self.entries:
            if e["id"] == eid:
                e.update(fields)
                break
        self.save()

    def remove(self, eid: str):
        """Forget one entry (and its log/thumbnail). The downloaded file itself is never touched."""
        keep = []
        for e in self.entries:
            if e["id"] == eid:
                self._drop_files(e)
            else:
                keep.append(e)
        self.entries = keep
        self.save()

    def clear(self):
        for e in self.entries:
            self._drop_files(e)
        self.entries = []
        self.save()

    def _drop_files(self, e: dict):
        for p in (self.log_path(e["id"]), self.thumb_path(e["id"])):
            try:
                p.unlink()
            except OSError:
                pass

    def log_path(self, eid: str) -> Path:
        return self.logs / f"{eid}.txt"

    def thumb_path(self, eid: str) -> Path:
        return self.thumbs / f"{eid}.jpg"
