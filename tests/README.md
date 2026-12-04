# Kutu's tests

```
pip install -r requirements-dev.txt
pytest                      # everything (a few minutes: real downloads and conversions)
pytest tests/test_i18n.py   # just the translations (instant)
pytest -k text_fit          # does every text fit, in every language
```
On Windows, `run_tests.bat` does the same with Kutu's own environment.

- **Your data is safe.** Each test runs with its own empty Kutu folder and settings file.
- **Helpers:** on Windows the yt-dlp/FFmpeg that Kutu installed are reused, so open Kutu once first.
  Elsewhere they're taken from PATH.
- **Test media** (a few short clips, a sound, an image) is generated with FFmpeg on the first run into
  `tests/.media` and reused after that. Downloads come from a small local web server; no internet needed.
- **Hidden errors fail tests.** If Kutu writes anything to `logs/errors.txt` during a test, that test
  fails with the error, even if everything on screen looked right.

| File | Covers |
|---|---|
| `test_i18n.py` | every language has every text, with the right `{placeholders}` |
| `test_text_fit.py` | every text fits its spot, in every language and state (measured, no screenshots) |
| `test_engine.py` | downloading, cutting, speed, size limits, converting, GIFs |
| `test_tools.py` | helper updates and checksum checks |
| `test_accessibility.py` | every control has a name a screen reader can say, in every state |
| `test_notices.py` | the license notices every build ships |
| `test_installer.py` | the installer script: Responsible use page and messages in every language |
| `test_updater.py` | Kutu's own updates: GitHub's answer, checks before installing, the notice |
| `test_ui_download.py` | the Download page |
| `test_ui_convert.py` | the Convert page |
| `test_ui_app.py` | keyboard, history, settings, errors, first-run setup, updates, closing |
