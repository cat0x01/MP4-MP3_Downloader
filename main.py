from __future__ import annotations

import argparse
import re
import shutil
import threading
from dataclasses import dataclass
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import yt_dlp
from yt_dlp.cookies import SUPPORTED_BROWSERS


APP_TITLE = "MP4 / MP3 Downloader"


@dataclass(frozen=True)
class AppOptions:
    cookies_from_browser: tuple[str, str | None, str | None, str | None] | None = None
    cookie_file: str | None = None
    js_runtimes: dict[str, dict[str, str | None]] | None = None


class DownloaderApp(ctk.CTk):
    def __init__(self, options: AppOptions) -> None:
        super().__init__()
        self.app_options = options

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(APP_TITLE)
        self.geometry("780x520")
        self.minsize(680, 470)

        self.output_dir = ctk.StringVar(value=str(Path.home() / "Downloads"))
        self.url_var = ctk.StringVar()
        self.mode_var = ctk.StringVar(value="MP4 Video")
        self.video_quality_var = ctk.StringVar(value="Best available")
        self.audio_quality_var = ctk.StringVar(value="320 kbps")
        self.status_var = ctk.StringVar(value="Ready")
        self.progress_var = ctk.DoubleVar(value=0)

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        main = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        main.grid(row=0, column=0, sticky="nsew", padx=28, pady=24)
        main.grid_columnconfigure(0, weight=1)

        title = ctk.CTkLabel(
            main,
            text=APP_TITLE,
            font=ctk.CTkFont(size=30, weight="bold"),
        )
        title.grid(row=0, column=0, sticky="w", pady=(0, 6))

        subtitle = ctk.CTkLabel(
            main,
            text="Download high quality video or extract MP3 audio from a link.",
            text_color=("gray35", "gray72"),
            font=ctk.CTkFont(size=15),
        )
        subtitle.grid(row=1, column=0, sticky="w", pady=(0, 24))

        form = ctk.CTkFrame(main, corner_radius=8)
        form.grid(row=2, column=0, sticky="ew")
        form.grid_columnconfigure(0, weight=1)

        url_label = ctk.CTkLabel(form, text="Video URL", anchor="w")
        url_label.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 6))

        url_entry = ctk.CTkEntry(
            form,
            textvariable=self.url_var,
            height=42,
            placeholder_text="Paste YouTube or supported video URL here",
        )
        url_entry.grid(row=1, column=0, sticky="ew", padx=18)

        options = ctk.CTkFrame(form, fg_color="transparent")
        options.grid(row=2, column=0, sticky="ew", padx=18, pady=(18, 0))
        options.grid_columnconfigure((0, 1, 2), weight=1, uniform="options")

        self._add_option_menu(
            options,
            column=0,
            label="Download type",
            variable=self.mode_var,
            values=["MP4 Video", "MP3 Audio"],
            command=lambda _: self._toggle_quality_controls(),
        )

        self.video_quality_menu = self._add_option_menu(
            options,
            column=1,
            label="Video quality",
            variable=self.video_quality_var,
            values=["Best available", "2160p", "1440p", "1080p", "720p", "480p"],
        )

        self.audio_quality_menu = self._add_option_menu(
            options,
            column=2,
            label="Audio quality",
            variable=self.audio_quality_var,
            values=["320 kbps", "256 kbps", "192 kbps", "128 kbps"],
        )

        folder_label = ctk.CTkLabel(form, text="Save folder", anchor="w")
        folder_label.grid(row=3, column=0, sticky="ew", padx=18, pady=(18, 6))

        folder_row = ctk.CTkFrame(form, fg_color="transparent")
        folder_row.grid(row=4, column=0, sticky="ew", padx=18, pady=(0, 18))
        folder_row.grid_columnconfigure(0, weight=1)

        folder_entry = ctk.CTkEntry(
            folder_row,
            textvariable=self.output_dir,
            height=40,
        )
        folder_entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        browse_button = ctk.CTkButton(
            folder_row,
            text="Browse",
            width=110,
            height=40,
            command=self._choose_folder,
        )
        browse_button.grid(row=0, column=1)

        action_row = ctk.CTkFrame(main, fg_color="transparent")
        action_row.grid(row=3, column=0, sticky="ew", pady=(24, 0))
        action_row.grid_columnconfigure(0, weight=1)

        self.download_button = ctk.CTkButton(
            action_row,
            text="Download",
            height=46,
            width=160,
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self._start_download,
        )
        self.download_button.grid(row=0, column=1)

        self.progress = ctk.CTkProgressBar(main, height=14)
        self.progress.grid(row=4, column=0, sticky="ew", pady=(24, 10))
        self.progress.set(0)

        status = ctk.CTkLabel(
            main,
            textvariable=self.status_var,
            anchor="w",
            text_color=("gray35", "gray72"),
        )
        status.grid(row=5, column=0, sticky="ew")

        note = ctk.CTkLabel(
            main,
            text="Tip: MP4 video downloads may require FFmpeg so yt-dlp can merge best video and audio.",
            anchor="w",
            text_color=("gray42", "gray60"),
            font=ctk.CTkFont(size=13),
        )
        note.grid(row=6, column=0, sticky="ew", pady=(24, 0))

        self._toggle_quality_controls()

    def _add_option_menu(
        self,
        parent: ctk.CTkFrame,
        column: int,
        label: str,
        variable: ctk.StringVar,
        values: list[str],
        command=None,
    ) -> ctk.CTkOptionMenu:
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 10, 0))
        wrapper.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(wrapper, text=label, anchor="w").grid(row=0, column=0, sticky="ew", pady=(0, 6))
        menu = ctk.CTkOptionMenu(
            wrapper,
            variable=variable,
            values=values,
            height=38,
            command=command,
        )
        menu.grid(row=1, column=0, sticky="ew")
        return menu

    def _toggle_quality_controls(self) -> None:
        is_video = self.mode_var.get() == "MP4 Video"
        self.video_quality_menu.configure(state="normal" if is_video else "disabled")
        self.audio_quality_menu.configure(state="disabled" if is_video else "normal")

    def _choose_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.output_dir.get() or str(Path.home()))
        if folder:
            self.output_dir.set(folder)

    def _start_download(self) -> None:
        url = self.url_var.get().strip()
        output_path = Path(self.output_dir.get()).expanduser()

        if not url:
            messagebox.showwarning(APP_TITLE, "Please paste a video URL first.")
            return

        if not output_path.exists():
            try:
                output_path.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                messagebox.showerror(APP_TITLE, f"Could not create save folder:\n{exc}")
                return

        self.download_button.configure(state="disabled", text="Downloading...")
        self.status_var.set("Preparing download...")
        self.progress.set(0)

        worker = threading.Thread(
            target=self._download,
            args=(url, output_path),
            daemon=True,
        )
        worker.start()

    def _download(self, url: str, output_path: Path) -> None:
        try:
            options = self._build_ydl_options(output_path)
            with yt_dlp.YoutubeDL(options) as ydl:
                ydl.download([url])
        except Exception as exc:  # yt-dlp raises several specialized exception types.
            self.after(0, self._download_failed, str(exc))
        else:
            self.after(0, self._download_finished)

    def _build_ydl_options(self, output_path: Path) -> dict:
        base_options = {
            "outtmpl": str(output_path / "%(title).200s.%(ext)s"),
            "noplaylist": True,
            "progress_hooks": [self._progress_hook],
            "quiet": True,
            "no_warnings": False,
        }
        if self.app_options.cookies_from_browser:
            base_options["cookiesfrombrowser"] = self.app_options.cookies_from_browser
        if self.app_options.cookie_file:
            base_options["cookiefile"] = self.app_options.cookie_file
        if self.app_options.js_runtimes:
            base_options["js_runtimes"] = self.app_options.js_runtimes

        if self.mode_var.get() == "MP3 Audio":
            quality = self.audio_quality_var.get().split()[0]
            return {
                **base_options,
                "format": "bestaudio/best",
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": quality,
                    }
                ],
            }

        height = self._selected_video_height()
        if height is None:
            video_format = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best"
        else:
            video_format = (
                f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
                f"bestvideo[height<={height}]+bestaudio/"
                f"best[height<={height}]"
            )

        return {
            **base_options,
            "format": video_format,
            "merge_output_format": "mp4",
        }

    def _selected_video_height(self) -> int | None:
        quality = self.video_quality_var.get()
        if quality == "Best available":
            return None
        return int(quality.removesuffix("p"))

    def _progress_hook(self, data: dict) -> None:
        status = data.get("status")
        if status == "downloading":
            total = data.get("total_bytes") or data.get("total_bytes_estimate") or 0
            downloaded = data.get("downloaded_bytes") or 0
            speed = data.get("_speed_str", "").strip()
            eta = data.get("_eta_str", "").strip()

            if total:
                progress = max(0, min(downloaded / total, 1))
                percent = progress * 100
                message = f"Downloading... {percent:.1f}%"
                if speed:
                    message += f" at {speed}"
                if eta:
                    message += f" | ETA {eta}"
                self.after(0, self._set_progress, progress, message)
            else:
                self.after(0, self.status_var.set, "Downloading...")
        elif status == "finished":
            self.after(0, self._set_progress, 1, "Processing file...")

    def _set_progress(self, progress: float, message: str) -> None:
        self.progress.set(progress)
        self.status_var.set(message)

    def _download_finished(self) -> None:
        self.progress.set(1)
        self.status_var.set("Done")
        self.download_button.configure(state="normal", text="Download")
        messagebox.showinfo(APP_TITLE, "Download completed successfully.")

    def _download_failed(self, error: str) -> None:
        self.download_button.configure(state="normal", text="Download")
        self.status_var.set("Download failed")
        messagebox.showerror(APP_TITLE, f"Download failed:\n{self._friendly_error(error)}")

    def _friendly_error(self, error: str) -> str:
        if "Sign in to confirm" in error or "not a bot" in error:
            cookie_hint = (
                "Start the app with browser cookies, for example:\n"
                "python3 downloader.py --cookies-from-browser firefox\n\n"
                "You can also let the app auto-detect a browser:\n"
                "python3 downloader.py --cookies-from-browser"
            )
            if self.app_options.cookies_from_browser or self.app_options.cookie_file:
                cookie_hint = (
                    "Cookies were enabled, but YouTube still rejected the request. "
                    "Make sure that browser is signed in to YouTube, close the browser so "
                    "its cookie database is readable, or export cookies with yt-dlp's "
                    "--cookies option."
                )
            return f"{error}\n\n{cookie_hint}"
        return error


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=APP_TITLE)
    parser.add_argument(
        "--cookies-from-browser",
        nargs="?",
        const="auto",
        metavar="BROWSER[+KEYRING][:PROFILE][::CONTAINER]",
        help=(
            "Load cookies from a browser profile. Use without a value to auto-detect "
            "a supported browser, or pass firefox, chrome, chromium, brave, edge, etc."
        ),
    )
    parser.add_argument(
        "--cookies",
        dest="cookie_file",
        help="Read cookies from a Netscape-format cookies.txt file.",
    )
    parser.add_argument(
        "--js-runtimes",
        help="Comma-separated JavaScript runtimes for yt-dlp, for example node,deno.",
    )
    return parser.parse_args()


def _build_app_options(args: argparse.Namespace) -> AppOptions:
    cookie_spec = None
    if args.cookies_from_browser:
        browser_spec = args.cookies_from_browser
        if browser_spec == "auto":
            browser_spec = _detect_browser_for_cookies()
            if browser_spec is None:
                raise SystemExit(
                    "Could not auto-detect a supported browser with cookies. "
                    "Try --cookies-from-browser firefox or --cookies-from-browser chrome."
                )
            print(f"Using cookies from detected browser: {browser_spec}")
        cookie_spec = _parse_browser_cookie_spec(browser_spec)

    js_runtimes = _parse_js_runtimes(args.js_runtimes)

    return AppOptions(
        cookies_from_browser=cookie_spec,
        cookie_file=args.cookie_file,
        js_runtimes=js_runtimes,
    )


def _parse_browser_cookie_spec(spec: str) -> tuple[str, str | None, str | None, str | None]:
    match = re.fullmatch(
        r"(?x)"
        r"(?P<name>[^+:]+)"
        r"(?:\s*\+\s*(?P<keyring>[^:]+))?"
        r"(?:\s*:\s*(?!:)(?P<profile>.+?))?"
        r"(?:\s*::\s*(?P<container>.+))?",
        spec,
    )
    if match is None:
        raise SystemExit(f"Invalid --cookies-from-browser value: {spec}")

    browser_name, keyring, profile, container = match.group("name", "keyring", "profile", "container")
    browser_name = browser_name.lower()
    if browser_name not in SUPPORTED_BROWSERS:
        supported = ", ".join(sorted(SUPPORTED_BROWSERS))
        raise SystemExit(f'Unsupported browser "{browser_name}". Supported browsers: {supported}')

    return browser_name, profile, keyring.upper() if keyring else None, container


def _detect_browser_for_cookies() -> str | None:
    home = Path.home()
    candidates = [
        ("firefox", [home / ".mozilla/firefox"], ["firefox", "firefox-esr"]),
        ("chrome", [home / ".config/google-chrome"], ["google-chrome", "google-chrome-stable"]),
        ("chromium", [home / ".config/chromium"], ["chromium", "chromium-browser"]),
        ("brave", [home / ".config/BraveSoftware/Brave-Browser"], ["brave-browser", "brave"]),
        ("edge", [home / ".config/microsoft-edge"], ["microsoft-edge", "microsoft-edge-stable"]),
        ("vivaldi", [home / ".config/vivaldi"], ["vivaldi"]),
    ]

    for browser, profile_dirs, executables in candidates:
        if any(path.exists() for path in profile_dirs) or any(shutil.which(exe) for exe in executables):
            return browser
    return None


def _parse_js_runtimes(value: str | None) -> dict[str, dict[str, str | None]] | None:
    if value:
        runtimes = [runtime.strip() for runtime in value.split(",") if runtime.strip()]
    else:
        runtimes = []

    for runtime in ("node", "deno", "bun"):
        if shutil.which(runtime) and runtime not in runtimes:
            runtimes.append(runtime)

    if not runtimes:
        return None

    parsed_runtimes = {}
    for runtime in runtimes:
        name, _, path = runtime.partition(":")
        parsed_runtimes[name.lower()] = {"path": path or None}
    return parsed_runtimes


if __name__ == "__main__":
    app = DownloaderApp(_build_app_options(_parse_args()))
    app.mainloop()
