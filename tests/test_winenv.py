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


BUNDLE = r"C:\Users\x\AppData\Local\Programs\Kutu\_internal"


def test_path_loses_only_kutus_own_folders():
    """Second Sandbox failure: PySide6's hook puts _internal\\PySide6 and _internal at the front of PATH."""
    import os
    sep = os.pathsep
    path = sep.join([BUNDLE + r"\PySide6", BUNDLE, r"C:\Windows\system32", r"C:\Program Files\Git\cmd", r"C:\Windows"])
    want = sep.join([r"C:\Windows\system32", r"C:\Program Files\Git\cmd", r"C:\Windows"])
    if os.name == "nt":
        assert winenv.clean_path(path, BUNDLE) == want
        assert winenv.clean_path(path.upper(), BUNDLE) == want.upper()  # Windows paths ignore case
    else:  # same logic with this system's separators
        b = "/opt/Kutu/_internal"
        p = sep.join([b + "/PySide6", b, "/usr/bin", "/opt/Kutu/_internal_other", "/bin"])
        assert winenv.clean_path(p, b) == sep.join(["/usr/bin", "/opt/Kutu/_internal_other", "/bin"])


def test_launches_get_a_clean_path(monkeypatch):
    import os
    b = os.path.abspath("bundle_dir")
    monkeypatch.setattr(sys, "_MEIPASS", b, raising=False)
    monkeypatch.setenv("PATH", os.pathsep.join([b, os.path.join(b, "PySide6"), "/usr/bin"]))
    k = FakeKernel32(b)
    with winenv.clean_dll_search(k):
        assert os.environ["PATH"] == "/usr/bin", "a browser opened now would inherit Kutu's folder in PATH"
    assert os.environ["PATH"].startswith(b), "Kutu itself keeps its PATH afterwards"
    env = winenv.clean_env(dict(os.environ, PYTHONUTF8="1"))
    assert env["PATH"] == "/usr/bin" and env["PYTHONUTF8"] == "1"


def test_qt_folders_are_not_handed_on(monkeypatch):
    import os
    b = os.path.abspath("bundle_dir")
    monkeypatch.setattr(sys, "_MEIPASS", b, raising=False)
    env = winenv.clean_env({"PATH": "/usr/bin", "QT_PLUGIN_PATH": os.path.join(b, "PySide6", "plugins"), "HOME": "/h"})
    assert "QT_PLUGIN_PATH" not in env and env["HOME"] == "/h"
