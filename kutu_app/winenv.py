"""Keeps Kutu's own DLLs out of the programs it starts.

When Kutu.exe starts, PyInstaller points Windows' DLL search at Kutu's _internal folder (SetDllDirectory).
Windows hands that setting down to every program Kutu launches, and to whatever those launch in turn. Found in
a Windows Sandbox test: a link opened from Kutu started Edge with it, Edge loaded _internal\\VCRUNTIME140.dll,
kept running in the background, and the uninstaller and the next installer couldn't replace that file.
Kutu's updater starts the installer, so updates would have hit the same wall.

So for the moment a program is started, Windows' normal search is put back, then Kutu's own is restored.
"""
from __future__ import annotations

import contextlib
import os
import subprocess
import sys
import threading

_lock = threading.RLock()
_installed = False


def _kernel32():
    import ctypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetDllDirectoryW.argtypes = [ctypes.c_uint32, ctypes.c_wchar_p]
    k.SetDllDirectoryW.argtypes = [ctypes.c_wchar_p]
    return k


def needed() -> bool:
    return os.name == "nt" and bool(getattr(sys, "frozen", False))


@contextlib.contextmanager
def clean_dll_search(kernel32=None):
    """Inside this block, programs that get started don't inherit Kutu's DLL folder."""
    if kernel32 is None and not needed():
        yield
        return
    import ctypes
    k = kernel32 or _kernel32()
    with _lock:
        buf = ctypes.create_unicode_buffer(32768)
        n = k.GetDllDirectoryW(32768, buf)
        k.SetDllDirectoryW(None)
        try:
            yield
        finally:
            k.SetDllDirectoryW(buf.value if n else None)


def install():
    """Wraps every way Kutu starts something: subprocess (yt-dlp, FFmpeg, taskkill, the installer, Explorer)
    and Qt's openUrl (browser, folders, files)."""
    global _installed
    if _installed or not needed():
        return
    _installed = True
    popen_init = subprocess.Popen.__init__

    def __init__(self, *args, **kwargs):
        with clean_dll_search():
            popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = __init__

    from PySide6.QtGui import QDesktopServices
    open_url = QDesktopServices.openUrl

    def openUrl(url):
        with clean_dll_search():
            return open_url(url)

    QDesktopServices.openUrl = staticmethod(openUrl)
