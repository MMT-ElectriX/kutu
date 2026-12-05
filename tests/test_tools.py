"""Helper installing/updating logic that doesn't need the internet."""
import pytest

from kutu_app import tools as T


@pytest.fixture
def bin_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("KUTU_BIN", str(tmp_path / "Kutu" / "bin"))
    t = T.Tools()
    return t, t.bin


def put(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def exe(name):
    return T._exe(name)


def test_staged_ffmpeg_is_swapped_in(bin_dir):
    t, b = bin_dir
    for n in ("ffmpeg", "ffprobe"):
        put(b / exe(n), "old")
        put(b / "staged" / exe(n), "new")
    put(b / "ffmpeg.version", "6.0")
    put(b / "staged" / "ffmpeg.version", "7.1")
    (b.parent / "dl-leftover").mkdir()
    t.apply_staged()
    assert (b / exe("ffmpeg")).read_text() == "new" and (b / exe("ffprobe")).read_text() == "new"
    assert (b / "ffmpeg.version").read_text() == "7.1"
    assert not (b / "staged").exists() and not (b.parent / "dl-leftover").exists()


def test_unfinished_staging_is_thrown_away(bin_dir):
    """Kutu closed mid-download: no version file, so the new files must not be used."""
    t, b = bin_dir
    put(b / exe("ffmpeg"), "old")
    put(b / "staged" / exe("ffmpeg"), "half")
    t.apply_staged()
    assert (b / exe("ffmpeg")).read_text() == "old" and not (b / "staged").exists()


@pytest.mark.parametrize("text, name, want", [
    ("a" * 64 + "  yt-dlp.exe\n" + "b" * 64 + "  yt-dlp\n", "yt-dlp.exe", "a" * 64),          # yt-dlp's list
    ("c" * 64 + "\n", "ffmpeg.zip", "c" * 64),                                                   # gyan.dev: bare hash
    ("Algorithm : SHA256\nHash      : " + "D" * 64 + "\nPath : C:\\x\\deno.zip", "deno.zip", "d" * 64),  # PowerShell
    ("<html>404</html>", "x.zip", None),
    ("a" * 64 + "  one\n" + "b" * 64 + "  two\n", "three", None),                                # ambiguous
])
def test_checksum_formats(text, name, want):
    assert T.expected_sha256(text, name) == want


def test_downloads_can_start_before_ffmpeg_update(bin_dir):
    t, _ = bin_dir
    t.ytdlp = t.deno = None
    seen = []
    t.update(False, lambda k, d: seen.append(k), lambda: seen.append("ready"))
    assert seen == ["ready"]


# ---------------------------------------------------------------- certificates on a fresh Windows
def test_secure_connections_are_ready():
    """Both certificate checks exist: Windows' own (truststore) and certifi's list as the fallback."""
    import ssl
    assert isinstance(T._context("system"), ssl.SSLContext)
    assert isinstance(T._context("bundled"), ssl.SSLContext)


def test_certificate_error_falls_back_to_the_bundled_list(monkeypatch):
    """Reported from a fresh Windows Sandbox: 'CERTIFICATE_VERIFY_FAILED' on the first helper download."""
    import ssl
    import urllib.error
    used = []

    def fake_urlopen(req, timeout, context):
        used.append(context)
        if context is T._context("system"):
            raise urllib.error.URLError(ssl.SSLCertVerificationError(1, "unable to get local issuer certificate"))
        return "ok"

    monkeypatch.setattr(T.urllib.request, "urlopen", fake_urlopen)
    assert T.urlopen("https://example.com/x", 5) == "ok"
    assert used == [T._context("system"), T._context("bundled")]


def test_busy_server_gets_retried_quietly(monkeypatch):
    """Sandbox: gyan.dev answered '503 Service Unavailable' once; trying again a moment later worked."""
    import urllib.error
    calls = []

    def fake_urlopen(req, timeout, context):
        calls.append(1)
        if len(calls) < 3:
            raise urllib.error.HTTPError(req.full_url, 503, "Service Unavailable", {}, None)
        return "ok"

    monkeypatch.setattr(T.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    assert T.urlopen("https://example.com/x", 5) == "ok" and len(calls) == 3


def test_errors_that_wont_fix_themselves_are_not_retried(monkeypatch):
    import urllib.error
    calls = []

    def fake_urlopen(req, timeout, context):
        calls.append(1)
        raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(T.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    with pytest.raises(urllib.error.HTTPError):
        T.urlopen("https://example.com/x", 5)
    assert len(calls) == 1


def test_no_connection_gives_up_after_three_tries(monkeypatch):
    import urllib.error
    calls = []

    def fake_urlopen(req, timeout, context):
        calls.append(1)
        raise urllib.error.URLError(OSError("no internet"))

    monkeypatch.setattr(T.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    with pytest.raises(urllib.error.URLError):
        T.urlopen("https://example.com/x", 5)
    assert len(calls) == 3


# ---------------------------------------------------------------- where FFmpeg comes from
class _Net:
    """Stands in for the network: records what was downloaded and which checksums were asked for."""
    def __init__(self, monkeypatch, github_ok=True, sums=None):
        self.got, self.checked, self.extracted = [], [], []
        self.github_ok = github_ok
        monkeypatch.setattr(T, "http_text", lambda url, timeout=15: (200, "9.1") if url == T.FFMPEG_VERSION_URL
                            else (404, "") if url not in (sums or {}) else (200, sums[url]))

        def download(url, dest, on_pct, cancelled=lambda: False):
            from urllib.parse import urlsplit
            if urlsplit(url).hostname == "github.com" and not self.github_ok:
                raise OSError("404")
            self.got.append(url)
            dest.write_bytes(b"zip")
            on_pct(100.0)

        monkeypatch.setattr(T, "download", download)
        monkeypatch.setattr(T, "verify", lambda path, urls, fallback=None: self.checked.append(urls))
        monkeypatch.setattr(T, "extract", lambda z, members, dest: self.extracted.append(dest))


def test_ffmpeg_comes_from_github_checked_by_gyan_dev(monkeypatch, tmp_path):
    net = _Net(monkeypatch)
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    assert t._get_ffmpeg(t.bin, lambda p: None) == "9.1"
    assert net.got == [T.FFMPEG_GITHUB.format(v="9.1")]
    assert net.checked[0][0] == T.FFMPEG_SUM.format(v="9.1"), "the checksum must come from gyan.dev, not GitHub"


def test_ffmpeg_falls_back_to_gyan_dev(monkeypatch, tmp_path):
    net = _Net(monkeypatch, github_ok=False)
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    t._get_ffmpeg(t.bin, lambda p: None)
    assert net.got == [T.SOURCES["ffmpeg"][0]] and net.checked == [T.CHECKSUMS["ffmpeg"]]


def test_install_reports_each_helper_as_done(monkeypatch, tmp_path):
    _Net(monkeypatch)
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    seen = []
    t.install(["ffmpeg"], lambda n, p: seen.append((n, p)))
    assert seen[0] == ("ffmpeg", 0) and seen[-1] == ("ffmpeg", "done")
    assert (t.bin / "ffmpeg.version").read_text(encoding="utf-8") == "9.1"


def test_verify_tries_checksum_sources_in_order(monkeypatch, tmp_path):
    import hashlib
    f = tmp_path / "ffmpeg-9.1-essentials_build.zip"
    f.write_bytes(b"data")
    good = hashlib.sha256(b"data").hexdigest()
    monkeypatch.setattr(T, "http_text", lambda url, timeout=15: (404, "") if url == "https://a" else (200, good))
    T.verify(f, ["https://a", "https://b"])
    monkeypatch.setattr(T, "http_text", lambda url, timeout=15: (200, "0" * 64))
    with pytest.raises(T.ChecksumError):
        T.verify(f, ["https://a", "https://b"])


def test_quitting_mid_setup_leaves_nothing_half_done(tmp_path):
    """Quit while helpers download: next start cleans the leftovers, and a helper that wasn't finished
    counts as missing (so the setup page asks for it again) instead of looking installed but broken."""
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    (tmp_path / "dl-abc123").mkdir()
    (tmp_path / "dl-abc123" / "ffmpeg-9.1-essentials_build.zip.part").write_bytes(b"x")
    (t.bin / "ffprobe.exe.new").write_bytes(b"half")
    t.apply_staged()
    assert not (tmp_path / "dl-abc123").exists() and not (t.bin / "ffprobe.exe.new").exists()


def test_helper_versions_read_cleanly():
    """Settings showed 'FFmpeg 9.1-essentials_build-www.gyan.dev' and 'Deno x86_64-pc-windows-msvc)'."""
    assert T.short_version("ffmpeg version 9.1-essentials_build-www.gyan.dev Copyright (c) 2000-2026") == "9.1"
    assert T.short_version("deno 2.5.6 (stable, release, x86_64-pc-windows-msvc)\nv8 14.0\ntypescript 5.9") == "2.5.6"
    assert T.short_version("2026.11.23\n") == "2026.11.23"
    assert T.short_version("ffmpeg version N-118000-g1234abcd Copyright") == ""  # a nightly build: just the name
    assert T.short_version("") == ""


def test_no_internet_is_told_apart():
    """Sandbox, network not up yet: '<urlopen error [Errno 11001] getaddrinfo failed>' should read as 'no internet'."""
    import socket
    import ssl
    import urllib.error
    assert T.is_offline(urllib.error.URLError(socket.gaierror(11001, "getaddrinfo failed")))
    assert T.is_offline(urllib.error.URLError(TimeoutError("timed out")))
    assert T.is_offline(ConnectionResetError("reset"))
    assert not T.is_offline(urllib.error.HTTPError("https://x", 404, "Not Found", {}, None))
    assert not T.is_offline(urllib.error.URLError(ssl.SSLCertVerificationError(1, "unable to get local issuer")))
    assert not T.is_offline(T.ChecksumError("mismatch"))



def _gyan_down(monkeypatch, digest):
    """gyan.dev answers nothing (503 for everything); GitHub's API knows release 9.1 and its SHA-256."""
    import json
    import urllib.error
    api = {"tag_name": "9.1", "assets": [{"name": "ffmpeg-9.1-essentials_build.zip", "digest": "sha256:" + digest,
                                          "browser_download_url": T.FFMPEG_GITHUB.format(v="9.1")}]}

    def http_text(url, timeout=15):
        if url.startswith(T.FFMPEG_GITHUB_API):
            return 200, json.dumps(api)
        return 503, "Service Unavailable"

    got = []

    def download(url, dest, on_pct, cancelled=lambda: False):
        got.append(url)
        dest.write_bytes(b"the real zip")
        on_pct(100.0)

    monkeypatch.setattr(T, "http_text", http_text)
    monkeypatch.setattr(T, "download", download)
    monkeypatch.setattr(T, "extract", lambda z, members, dest: None)
    return got


def test_ffmpeg_still_installs_while_gyan_dev_is_down(monkeypatch, tmp_path):
    """Two builds failed while gyan.dev answered 503: version and checksum now come from GitHub's API then."""
    import hashlib
    got = _gyan_down(monkeypatch, hashlib.sha256(b"the real zip").hexdigest())
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    assert t._get_ffmpeg(t.bin, lambda p: None) == "9.1"
    assert got == [T.FFMPEG_GITHUB.format(v="9.1")]


def test_github_checksum_must_still_match(monkeypatch, tmp_path):
    got = _gyan_down(monkeypatch, "0" * 64)
    t = T.Tools()
    t.bin = tmp_path / "bin"
    t.bin.mkdir()
    with pytest.raises(T.ChecksumError):
        t._get_ffmpeg(t.bin, lambda p: None)


def test_a_wrong_checksum_never_falls_back(monkeypatch, tmp_path):
    """gyan.dev answered with a checksum that doesn't match: that's a failure, not a reason to ask GitHub."""
    f = tmp_path / "ffmpeg-9.1-essentials_build.zip"
    f.write_bytes(b"tampered")
    asked = []
    monkeypatch.setattr(T, "http_text", lambda url, timeout=15: (200, "0" * 64))
    with pytest.raises(T.ChecksumError):
        T.verify(f, ["https://gyan.dev/sum"], fallback=lambda: asked.append(1) or "x")
    assert not asked
