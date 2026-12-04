# Translating Kutu

Each language is one file in [`assets/lang/`](assets/lang): `en.json`, `tr.json`, `es.json`… Kutu picks
them up automatically: a new file shows up in the language menu, no code changes needed.

## Add a language

1. Copy `assets/lang/en.json` to `assets/lang/<code>.json`, using the two-letter
   [ISO 639-1 code](https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes) (`de`, `it`, `pl`…).
2. Set the name at the top, written in the language itself:
   ```json
   "_meta": { "name": "Deutsch", "english_name": "German" },
   ```
3. Translate the values (right side). Keep the keys (left side) as they are.
4. Check it (see below) and open a pull request.

A half-finished file still works: anything missing shows in English.

## Fix or improve a language

Edit its file and open a pull request. Small fixes are very welcome. If English gains new texts later,
the checks list exactly which keys your language is missing.

## Rules of thumb

- **Keep `{placeholders}` exactly** as in English: `{n}`, `{fmt}`, `{mb}`, `{name}`… Kutu fills them in.
  You can move them around in the sentence, but don't translate or remove them.
- **Short and plain.** Kutu talks like a helpful friend, not a manual. Buttons are a few words.
  Prefer the everyday word over the technical one.
- **Product and format names stay**: YouTube, FFmpeg, yt-dlp, MP4, GIF, H.264…
- **Folder names stay English** (`Videos`, `Audio`, `Images`): they're real folder names on disk.
- **Sizes stay "MB"**, the same everywhere in the app.
- **`\n`** is a line break, **`<b>…</b>`** and **`<br>`** are bold and line breaks in the help text: keep them.
- Labels quoted inside other texts (like “Check for updates”) should match your translation of that label.

### Counting (plural forms)

Texts with a number `{n}` can have one form per plural category instead of a single string:

```json
"n_videos": { "one": "{n} video", "other": "{n} videos" }
```

Categories follow [Unicode CLDR](https://www.unicode.org/cldr/charts/latest/supplemental/language_plural_rules.html):
English and most languages use `one` and `other`; Russian uses `one`, `few` and `many` (1 файл, 3 файла,
5 файлов). If your language needs rules Kutu doesn't know yet, say so in your pull request: it's a few lines
in `kutu_app/i18n.py` (`plural_form`). Where a language doesn't change words for numbers (Turkish, for
example), a plain string is fine. A trick that avoids plurals altogether: "Files converted: {n}".

## Check your work

```
pip install -r requirements-dev.txt
pytest tests/test_i18n.py        # instant: missing texts, broken {placeholders}, plural forms
pytest -k text_fit               # ~1 min per language: does every text fit on screen
```

`text_fit` puts Kutu through every screen and state in your language and measures each text against the
space it has. If something is too long it tells you which text and by how much, for example:

```
de · dl_btn › QLabel: 'Trotzdem herunterladen: Ich weiß, dass…' needs 545 px, has 493
```

Then find a shorter way to say it. To look at it yourself, run Kutu (`Kutu.bat`) and pick your language
from the chip in the top-right corner.
