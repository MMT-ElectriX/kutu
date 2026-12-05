"""Keeps Kutu's own DLLs out of the programs it starts.

When Kutu.exe starts, PyInstaller points Windows' DLL search at Kutu's _internal folder (SetDllDirectory).
Windows hands that setting down to every program Kutu launches, and to whatever those launch in turn. Found in
a Windows Sandbox test: a link opened from Kutu started Edge with it, Edge loaded _internal\\VCRUNTIME140.dll,
kept running in the background, and the uninstaller and the next installer couldn't replace that file.
Kutu's updater starts the installer, so updates would have hit the same wall.

So for the moment a program is started, Windows' normal search is put back, then Kutu's own is restored.

The first fix only did that and the Sandbox still failed: PyInstaller's PySide6 hook also puts _internal\\PySide6
and _internal at the front of PATH, and children inherit PATH too. On a PC without the Visual C++ runtime in
System32 (a fresh Windows), a launched program then finds VCRUNTIME140.dll through PATH, in Kutu's folder.
So launched programs also get a PATH without any of Kutu's own folders.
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


def _bundle() -> str:
    return os.path.normcase(os.path.normpath(getattr(sys, "_MEIPASS", "") or "")) if getattr(sys, "_MEIPASS", "") else ""


def clean_path(path: str, bundle: str = None) -> str:
    """PATH without the folders inside Kutu's own bundle, everything else kept in order."""
    bundle = _bundle() if bundle is None else os.path.normcase(os.path.normpath(bundle))
    if not bundle or not path:
        return path
    keep = []
    for part in path.split(os.pathsep):
        p = os.path.normcase(os.path.normpath(part.strip().strip('"'))) if part.strip() else ""
        if p and (p == bundle or p.startswith(bundle + os.sep)):
            continue
        keep.append(part)
    return os.pathsep.join(keep)


def clean_env(env=None) -> dict:
    """A copy of env (or of Kutu's own environment) that's safe to hand to another program."""
    env = dict(os.environ if env is None else env)
    for key in list(env):
        # PATH, and the Qt folders PyInstaller's PySide6 hook points into Kutu (another Qt program would load them)
        if key.upper() in ("PATH", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH"):
            env[key] = clean_path(env[key])
            if not env[key] and key.upper() != "PATH":
                del env[key]
    return env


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
        # links and folders open through Windows (ShellExecute), which hands the browser or Explorer Kutu's
        # own environment: PATH is cleaned in it for that moment too
        old_path = os.environ.get("PATH")
        if old_path is not None:
            os.environ["PATH"] = clean_path(old_path)
        try:
            yield
        finally:
            if old_path is not None:
                os.environ["PATH"] = old_path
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
            kwargs["env"] = clean_env(kwargs.get("env"))  # also when the caller built env from os.environ
            popen_init(self, *args, **kwargs)

    subprocess.Popen.__init__ = __init__

    from PySide6.QtGui import QDesktopServices
    open_url = QDesktopServices.openUrl

    def openUrl(url):
        with clean_dll_search():
            return open_url(url)

    QDesktopServices.openUrl = staticmethod(openUrl)
