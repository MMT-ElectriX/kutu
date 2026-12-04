# Kutu

**One free, open-source app to download and convert your media. No ads, no accounts, no "upgrade for 1080p".**

Paste a link → **Video (MP4)** or **Audio (MP3)**. Drop a file → pick a format. That's it.

| 2025 | 2026 |
|---|---|
| ![Kutu 2025](docs/kutu_2025.png) | ![Kutu 2026](docs/kutu_2026.png) |

## What it does
- **Home screen** with four big actions and your recent history underneath.
- **Download video** at the best quality the site offers, up to 4K, with no paywall. Paste a link and Kutu shows the **title, thumbnail and size of every available quality** before you download.
- **Formats**: MP4, MKV or MOV for video; MP3, M4A, WAV, FLAC or Opus for audio.
- **Edit-friendly mode** (on by default): the video opens in Premiere, CapCut, Vegas, DaVinci, etc. YouTube only serves 1440p and 4K as VP9/AV1, so Kutu re-encodes those to H.264 at the *same* resolution instead of quietly dropping you to 1080p.
- **Speed**: 0.5× to 2× for downloads and conversions. Audio keeps its pitch.
- **Convert files**: images (PNG / JPG / WEBP) and video/audio.
- **Never overwrites**: files are named like `Title [1080p, 2x].mp4`, and identical names get ` (2)`.
- **History** with thumbnails, settings, date, failures and the full log of every job.
- **Helpers handled for you**: on first run Kutu downloads yt-dlp, FFmpeg and Deno from their official sources and keeps them updated.
- **In your language**: English, Türkçe, Español, Português, Français, Русский. Want yours? See [TRANSLATING.md](TRANSLATING.md).
- Drag and drop files or links onto the window.

## Run
- **Easiest:** double-click `Kutu.bat`. The first run sets up Python packages in `%LOCALAPPDATA%\Kutu` (needs Python 3.10+); after that it opens instantly. If setup fails, everything it tried is in `setup_log.txt`.
- **Standalone exe:** run `build_exe.bat` → `dist\Kutu\Kutu.exe`.

Files go to `Downloads\Kutu` (click the path at the bottom to change it).

## Notes
- If downloads from a site suddenly break, click **Check for updates**. Sites change things; yt-dlp keeps up.
- Only download content you have the right to use.

## License
MIT
