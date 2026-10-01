# MP4 / MP3 Downloader

A small desktop app for downloading a video from Youtube as MP4 or extracting its audio as MP3. Paste a supported video URL, choose the quality and save folder, then click **Download**.

## Setup

You need Python 3 and [FFmpeg](https://ffmpeg.org/) installed. Then, from this folder, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

On Windows, activate the environment with `.venv\Scripts\activate` and use `python` instead of `python3`.

## If a site asks you to sign in

The app can reuse cookies from a browser where you are already signed in:

```bash
python3 downloader.py --cookies-from-browser firefox
```

Leave off the browser name to auto-detect one, or pass a cookie file with `--cookies cookies.txt`.


