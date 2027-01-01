
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

STORAGE_DIR = BASE_DIR / "storage" / "video_processing"

MAX_VIDEO_SIZE_MB = 500
MAX_VIDEO_DURATION = 900       # 15 minutes
MAX_FRAMES = 120
FRAME_INTERVAL = 5             # seconds

SUPPORTED_DOMAINS = {
    "youtube.com",
    "youtu.be",
    "instagram.com",
    "facebook.com",
    "fb.watch",
    "tiktok.com",
    "x.com",
    "twitter.com",
    "reddit.com",
}


# ==========================================
# CUSTOM EXCEPTIONS
# ==========================================

class VideoProcessingError(Exception):
    pass


# ==========================================
# URL VALIDATION
# ==========================================

def validate_video_url(url: str) -> str:

    parsed = urlparse(url.strip())

    if parsed.scheme not in ("http", "https"):
        raise VideoProcessingError("Only HTTP/HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise VideoProcessingError("Invalid video URL.")

    if parsed.username or parsed.password:
        raise VideoProcessingError("URLs containing credentials are not allowed.")

    hostname = parsed.hostname.lower()

    allowed = any(
        hostname == domain or hostname.endswith("." + domain)
        for domain in SUPPORTED_DOMAINS
    )

    if not allowed:
        raise VideoProcessingError(
            f"Unsupported platform: {hostname}"
        )

    if parsed.port not in (None, 80, 443):
        raise VideoProcessingError("Non-standard URL ports are not allowed.")

    return url.strip()


# ==========================================
# SYSTEM DEPENDENCY CHECK
# ==========================================

def check_dependencies():

    missing = [
        executable
        for executable in ("ffmpeg", "ffprobe")
        if shutil.which(executable) is None
    ]

    if missing:
        raise VideoProcessingError(
            f"Missing FFmpeg executable(s): {', '.join(missing)}. "
            "Install FFmpeg (including ffprobe) and add its bin directory "
            "to PATH. On Windows, run "
            "`winget install --id Gyan.FFmpeg.Shared --exact`, then restart "
            "VS Code so it reloads PATH. The ffmpeg-python package does not install these "
            "executables."
        )


# ==========================================
# VIDEO METADATA
# ==========================================

def get_video_metadata(video_path: Path) -> dict:   

    command = [
        "ffprobe",
        "-v", "error",
        "-show_streams",
        "-show_format",
        "-of", "json",
        str(video_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True,
        timeout=60
    )

    data = json.loads(result.stdout)

    video_stream = next(
        (
            stream for stream in data["streams"]
            if stream["codec_type"] == "video"
        ),
        None
    )

    audio_stream = next(
        (
            stream for stream in data["streams"]
            if stream["codec_type"] == "audio"
        ),
        None
    )

    if video_stream is None:
        raise VideoProcessingError("No video stream found.")

    return {
        "duration": float(data["format"].get("duration", 0)),
        "size_bytes": int(data["format"].get("size", 0)),
        "format": data["format"].get("format_name"),
        "width": video_stream.get("width"),
        "height": video_stream.get("height"),
        "fps": video_stream.get("r_frame_rate"),
        "video_codec": video_stream.get("codec_name"),
        "audio_codec": (
            audio_stream.get("codec_name")
            if audio_stream else None
        ),
        "has_audio": audio_stream is not None,
    }


# ==========================================
# VIDEO DOWNLOAD
# ==========================================

def download_video(url: str, output_dir: Path) -> dict:

    output_dir.mkdir(parents=True, exist_ok=True)

    # Remove stale downloads so a failed/previous run cannot be selected
    # when yt-dlp is given a new URL.
    for stale_path in output_dir.glob("source.*"):
        if stale_path.is_file():
            stale_path.unlink()

    options = {
        "format": "bestvideo+bestaudio/best",
        "outtmpl": str(output_dir / "source.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "max_filesize": MAX_VIDEO_SIZE_MB * 1024 * 1024,
        "socket_timeout": 30,
        "retries": 2,
        "fragment_retries": 2,
        "merge_output_format": "mp4",
        "overwrites": True,
    }

    cookies_file = os.getenv("YTDLP_COOKIES_FILE")
    cookies_from_browser = os.getenv("YTDLP_COOKIES_FROM_BROWSER")

    if cookies_file:
        cookies_path = Path(cookies_file).expanduser()
        if not cookies_path.is_file():
            raise VideoProcessingError(
                "YTDLP_COOKIES_FILE does not point to an existing cookies file."
            )
        options["cookiefile"] = str(cookies_path)

    if cookies_from_browser:
        browser_parts = [
            part or None
            for part in cookies_from_browser.split("|")
        ]
        browser = browser_parts[0]
        if not browser:
            raise VideoProcessingError(
                "YTDLP_COOKIES_FROM_BROWSER must start with a browser name."
            )
        options["cookiesfrombrowser"] = tuple(
            browser_parts[:4]
        ) if len(browser_parts) > 1 else (browser,)

    try:

        with yt_dlp.YoutubeDL(options) as ydl:

            # Metadata preflight
            info = ydl.extract_info(
                url,
                download=False
            )

            if info.get("is_live"):
                raise VideoProcessingError(
                    "Live streams are not supported."
                )

            duration = info.get("duration")

            if duration and duration > MAX_VIDEO_DURATION:
                raise VideoProcessingError(
                    "Video exceeds the 15-minute limit."
                )

            # Actual download
            ydl.download([url])

            files = [
                path for path in output_dir.glob("source.*")
                if path.is_file()
                and path.suffix.lower() not in (".part", ".ytdl")
            ]

            if not files:
                raise VideoProcessingError(
                    "Downloaded video file not found."
                )

            video_path = max(
                files,
                key=lambda path: path.stat().st_size
            )

            if video_path.stat().st_size > MAX_VIDEO_SIZE_MB * 1024 * 1024:
                raise VideoProcessingError(
                    "Downloaded file exceeds size limit."
                )

            return {
                "video_path": video_path,
                "title": info.get("title"),
                "platform": info.get("extractor_key"),
                "video_id": info.get("id"),
                "uploader": info.get("uploader"),
                "source_url": url,
            }

    except VideoProcessingError:
        raise

    except Exception as error:
        error_text = str(error)
        if "Sign in to confirm you're not a bot" in error_text or "not a bot" in error_text:
            raise VideoProcessingError(
                "YouTube requires authentication in this environment. "
                "Set YTDLP_COOKIES_FILE to a Netscape-format exported cookies "
                "file, or YTDLP_COOKIES_FROM_BROWSER (for example "
                "'chrome' or 'chrome|Profile 1'). Restart the backend after "
                "setting the variable."
            ) from error
        raise VideoProcessingError(
            f"Video download failed: {error_text}"
        ) from error


# ==========================================
# AUDIO EXTRACTION
# ==========================================

def extract_audio(video_path: Path, output_dir: Path):

    audio_path = output_dir / "audio.wav"

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(audio_path)
    ]

    try:

        subprocess.run(
            command,
            capture_output=True,
            check=True,
            timeout=600
        )

        return audio_path

    except subprocess.CalledProcessError as error:
        raise VideoProcessingError(
            "Audio extraction failed."
        ) from error


# ==========================================
# FRAME EXTRACTION
# ==========================================

def extract_frames(
    video_path: Path,
    output_dir: Path,
    duration: float
):

    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    interval = max(
        FRAME_INTERVAL,
        duration / MAX_FRAMES
    )

    fps_filter = f"fps=1/{interval:.4f}"

    command = [
        "ffmpeg",
        "-y",
        "-i", str(video_path),
        "-vf",
        f"{fps_filter},scale=1280:-2",
        "-q:v", "3",
        "-frames:v", str(MAX_FRAMES),
        str(frames_dir / "frame_%04d.jpg")
    ]

    try:

        subprocess.run(
            command,
            capture_output=True,
            check=True,
            timeout=600
        )

    except subprocess.CalledProcessError as error:
        raise VideoProcessingError(
            "Frame extraction failed."
        ) from error

    frames = sorted(frames_dir.glob("*.jpg"))

    return [
        {
            "frame_path": str(frame),
            "frame_number": index + 1,
            "timestamp_seconds": round(index * interval, 2)
        }
        for index, frame in enumerate(frames)
    ]


# ==========================================
# MAIN VIDEO PROCESSOR
# ==========================================

def process_video_url(url: str) -> dict:

    check_dependencies()

    url = validate_video_url(url)

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    # Download video into a temporary job directory.
    job_dir = STORAGE_DIR / "current_job"

    if job_dir.exists():
        shutil.rmtree(job_dir)

    job_dir.mkdir(parents=True, exist_ok=True)

    download_info = download_video(url, job_dir)

    video_path = download_info["video_path"]

    metadata = get_video_metadata(video_path)

    if metadata["duration"] <= 0:
        raise VideoProcessingError("Invalid video duration.")

    if metadata["duration"] > MAX_VIDEO_DURATION:
        raise VideoProcessingError(
            "Video exceeds the 15-minute limit."
        )

    if metadata["size_bytes"] > MAX_VIDEO_SIZE_MB * 1024 * 1024:
        raise VideoProcessingError(
            "Video exceeds the maximum allowed file size."
        )

    # Extract audio only if available.
    audio_path = None

    if metadata["has_audio"]:
        audio_path = extract_audio(video_path, job_dir)

    # Extract representative video frames.
    frames = extract_frames(
        video_path,
        job_dir,
        metadata["duration"]
    )

    # Processing manifest.
    manifest = {
        "status": "processed",
        "source": {
            **download_info,
            "video_path": str(download_info["video_path"]),
        },
        "video": {
            **metadata,
            "video_path": str(video_path),
        },
        "audio": {
            "available": audio_path is not None,
            "audio_path": (
                str(audio_path) if audio_path else None
            )
        },
        "frames": {
            "total_frames": len(frames),
            "frame_directory": str(job_dir / "frames"),
            "items": frames,
        }
    }

    manifest_path = job_dir / "manifest.json"

    with open(manifest_path, "w", encoding="utf-8") as file:
        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )

    return {
        "status": "success",
        "job_directory": str(job_dir),
        "manifest_path": str(manifest_path),
        "video_path": str(video_path),
        "audio_path": str(audio_path) if audio_path else None,
        "metadata": metadata,
        "frames": frames,
    }


# ==========================================
# LOCAL TEST
# ==========================================

if __name__ == "__main__":

    video_url = input("Enter social media video URL: ")

    try:

        result = process_video_url(video_url)

        print("\nVIDEO PROCESSING COMPLETED")
        print(json.dumps(result, indent=4, ensure_ascii=False))

    except VideoProcessingError as error:

        print(f"\nPROCESSING ERROR: {error}")
