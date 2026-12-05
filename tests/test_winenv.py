"""Programs Kutu starts must not inherit Kutu's DLL folder (found in a Windows Sandbox test: Edge, opened from
a link in Kutu, loaded and locked _internal\\VCRUNTIME140.dll, so the uninstaller and installer couldn't remove it)."""
import subprocess
import sys

from kutu_app import winenv


class FakeKernel32:
    """Stands in for Windows' GetDllDirectoryW / SetDllDirectoryW and records the calls."""
    def __init__(self, current):
        self.current, self.calls = current, []

    def GetDllDirectoryW(self, size, buf):
        buf.value = self.current or ""
        return len(self.current or "")

    def SetDllDirectoryW(self, path):
        self.calls.append(path)
        self.current = path


def test_dll_folder_is_cleared_while_starting_and_restored_after():
    k = FakeKernel32(r"C:\Users\x\AppData\Local\Programs\Kutu\_internal")
    with winenv.clean_dll_search(k):
        assert k.current is None, "a program started here would still inherit _internal"
    assert k.current == r"C:\Users\x\AppData\Local\Programs\Kutu\_internal", "Kutu itself still needs it afterwards"


def test_restored_even_if_starting_fails():
    k = FakeKernel32(r"C:\Kutu\_internal")
    try:
        with winenv.clean_dll_search(k):
            raise OSError("program not found")
    except OSError:
        pass
    assert k.current == r"C:\Kutu\_internal"


def test_every_launch_goes_through_it(monkeypatch):
    """subprocess (yt-dlp, FFmpeg, the installer...) and openUrl (browser, folders) are both covered."""
    from PySide6.QtGui import QDesktopServices
    k = FakeKernel32(r"C:\Kutu\_internal")
    seen = []
    monkeypatch.setattr(winenv, "needed", lambda: True)
    monkeypatch.setattr(winenv, "_kernel32", lambda: k)
    monkeypatch.setattr(winenv, "_installed", False)
    monkeypatch.setattr(subprocess.Popen, "__init__", subprocess.Popen.__init__)
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: seen.append(("url", k.current)) or True)
    winenv.install()
    subprocess.run([sys.executable, "-c", "pass"], check=True)
    assert k.calls[:2] == [None, r"C:\Kutu\_internal"]
    QDesktopServices.openUrl("https://example.com")
    assert seen == [("url", None)]
    assert k.current == r"C:\Kutu\_internal"


def test_nothing_changes_outside_the_built_app():
    assert not winenv.needed() or getattr(sys, "frozen", False)
