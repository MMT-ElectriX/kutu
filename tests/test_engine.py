"""Downloading, cutting, shrinking and converting, end to end with real yt-dlp/FFmpeg on generated media."""
from pathlib import Path

import pytest

from kutu_app import engine
from kutu_app.tools import Tools


@pytest.fixture(scope="module")
def tools():
    return Tools()


@pytest.fixture
def run(tools):
    """run(fn) -> (files, log lines); fn gets the Runner."""
    def go(fn, expect_error=False):
        logs = []
        r = engine.Runner(on_log=logs.append, on_progress=lambda p, k: None)
        try:
            return fn(r), logs
        except engine.KutuError as e:
            if expect_error:
                raise
            key = e.key
        # show what yt-dlp/FFmpeg actually said, not just "err_generic"
        pytest.fail(f"{key}\n--- last log lines ---\n" + "\n".join(logs[-40:]), pytrace=False)
    return go


def dur(tools, f):
    return engine.probe(tools, Path(f))["duration"]


def encodes(logs):
    return sum(1 for l in logs if l.startswith("$") and "-progress pipe:1" in l)


# ---------------------------------------------------------------- cutting
def test_download_cut(run, tools, server, tmp_path):
    f, _ = run(lambda r: engine.download_video(r, tools, f"{server}/long_h264.mp4", tmp_path, cut=(5.0, 12.5)))
    assert abs(dur(tools, f[0]) - 7.5) < 0.2


def test_download_cut_to_end_at_2x(run, tools, server, tmp_path):
    f, _ = run(lambda r: engine.download_video(r, tools, f"{server}/long_h264.mp4", tmp_path, cut=(50.0, None), speed=2.0))
    assert abs(dur(tools, f[0]) - 5.0) < 0.2


def test_download_audio_cut(run, tools, server, tmp_path):
    f, _ = run(lambda r: engine.download_audio(r, tools, f"{server}/long_h264.mp4", tmp_path, fmt="mp3", cut=(10.0, 20.0)))
    assert f[0].suffix == ".mp3" and abs(dur(tools, f[0]) - 10) < 0.2


def test_cut_and_speed_is_one_encode(run, tools, server, tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "use_sections", lambda *a: False)  # whole download, then cut locally
    f, logs = run(lambda r: engine.download_video(r, tools, f"{server}/long_h264.mp4", tmp_path, cut=(5, 35), speed=1.5))
    assert abs(dur(tools, f[0]) - 20) < 0.3
    assert encodes(logs) == 1


@pytest.mark.parametrize("fmt, cut, want", [("mp4", (5, 9), 4), ("mp3", (1.5, 4), 2.5), ("mkv", None, 60), ("gif", (2, 3), 1)])
def test_convert(run, tools, media, tmp_path, fmt, cut, want):
    f, _ = run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", fmt, tmp_path, 1.0, cut))
    assert f[0].suffix == "." + fmt and abs(dur(tools, f[0]) - want) < 0.3


def test_cut_past_the_end_is_refused(run, tools, media, tmp_path):
    with pytest.raises(engine.KutuError) as e:
        run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", "mp4", tmp_path, 1.0, (70, 80)), True)
    assert e.value.key


@pytest.mark.parametrize("name", ["odd_size.mp4", "green_vp9.webm"])
def test_unusual_sources_convert(run, tools, media, tmp_path, name):
    for fmt in ("mp4", "gif"):
        f, _ = run(lambda r: engine.convert_file(r, tools, media / name, fmt, tmp_path / fmt, 1.0, None))
        assert f[0].stat().st_size > 0


def test_image_with_transparency(run, tools, media, tmp_path):
    f, _ = run(lambda r: engine.convert_file(r, tools, media / "transparent.webp", "png", tmp_path, 1.0, None))
    assert f[0].suffix == ".png"


# ---------------------------------------------------------------- shrinking
@pytest.mark.parametrize("mb, cut, speed", [(10, None, 1.0), (3, None, 1.0), (2, (5, 35), 2.0)])
def test_fit_stays_under_the_limit(run, tools, media, tmp_path, mb, cut, speed):
    f, _ = run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", "mp4", tmp_path, speed, cut, mb))
    assert f[0].stat().st_size <= mb * 1_000_000


def test_fit_too_small_is_refused(run, tools, media, tmp_path):
    with pytest.raises(engine.KutuError):
        run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", "mp4", tmp_path, 1.0, None, 0.5), True)


@pytest.mark.parametrize("mb", [0.3, 0.5])
def test_fit_too_small_forced_still_fits(run, tools, media, tmp_path, mb):
    f, _ = run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", "mp4", tmp_path, 1.0, None, mb, force=True))
    assert f[0].stat().st_size <= mb * 1_000_000


@pytest.mark.parametrize("fmt", ["mp3", "m4a", "opus"])
def test_fit_audio(run, tools, media, tmp_path, fmt):
    f, _ = run(lambda r: engine.convert_file(r, tools, media / "long_h264.mp4", fmt, tmp_path, 1.0, None, 0.2, force=True))
    assert f[0].stat().st_size <= 200_000


def test_already_small_enough_is_not_reencoded(run, tools, media, tmp_path):
    f, logs = run(lambda r: engine.convert_file(r, tools, media / "clip_b.mp4", "mp4", tmp_path, 1.0, None, 50))
    assert f[0].stat().st_size <= 50_000_000 and any("Already" in l for l in logs)


def test_download_fit(run, tools, server, tmp_path):
    f, _ = run(lambda r: engine.download_video(r, tools, f"{server}/long_h264.mp4", tmp_path, fit_mb=4))
    assert f[0].stat().st_size <= 4_000_000


# ---------------------------------------------------------------- pure helpers
@pytest.mark.parametrize("text, want", [("0:05", 5), ("1:02:03", 3723), ("12,5", 12.5), ("", None)])
def test_time_parsing(text, want):
    assert engine.parse_time(text) == want


@pytest.mark.parametrize("text", ["abc", "1:2:3:4", "-5", "1:-2"])
def test_time_parsing_rejects(text):
    with pytest.raises(ValueError):
        engine.parse_time(text)


@pytest.mark.parametrize("cut, duration, want", [
    ((5, 70), 60, (5, None)),        # an end past the end means "to the end"
    ((0, None), 60, None),           # the whole thing
    ((None, 10), 60, (0.0, 10)),
])
def test_check_cut(cut, duration, want):
    assert engine.check_cut(cut, duration) == want


@pytest.mark.parametrize("cut, key", [((10, 5), "err_cut_range"), ((70, None), "err_cut_past")])
def test_check_cut_errors(cut, key):
    with pytest.raises(engine.KutuError) as e:
        engine.check_cut(cut, 60)
    assert e.value.key == key
