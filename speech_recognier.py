
import json
import os
import sys
from pathlib import Path


def _add_nvidia_dll_paths():
    """Make pip-installed NVIDIA CUDA/cuDNN DLLs discoverable on Windows."""
    if sys.platform != "win32":
        return

    site_packages = Path(sys.prefix) / "Lib" / "site-packages" / "nvidia"
    if not site_packages.is_dir():
        return

    dll_dirs = []
    for bin_dir in site_packages.glob("*/bin"):
        if bin_dir.is_dir():
            dir_str = str(bin_dir)
            dll_dirs.append(dir_str)
            try:
                os.add_dll_directory(dir_str)
            except OSError:
                pass

    if dll_dirs:
        os.environ["PATH"] = os.pathsep.join(
            dll_dirs + [os.environ.get("PATH", "")]
        )


_add_nvidia_dll_paths()

import ctranslate2
from faster_whisper import WhisperModel


def _load_whisper_model(model_size="medium"):
    if ctranslate2.get_cuda_device_count() > 0:
        try:
            print(f"Loading Whisper '{model_size}' on CUDA (int8_float16)...")
            return WhisperModel(
                model_size,
                device="cuda",
                compute_type="int8_float16",
            )
        except Exception as error:
            print(f"[WARNING] CUDA initialization failed ({error}); falling back to CPU.")

    print(f"Loading Whisper '{model_size}' on CPU (int8)...")
    return WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8",
    )


# Load the multilingual Whisper model (GPU if available, else CPU)
model = _load_whisper_model("medium")


def transcribe_audio(audio_path):

    audio_path = Path(audio_path)

    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    # Perform speech recognition
    segments, info = model.transcribe(
        str(audio_path),
        beam_size=5,
        vad_filter=True
    )

    transcript = []
    full_text = []

    for segment in segments:

        text = segment.text.strip()

        full_text.append(text)

        transcript.append({
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "text": text
        })

    return {
        "language": info.language,
        "language_probability": round(info.language_probability, 3),
        "full_text": " ".join(full_text),
        "segments": transcript
    }


if __name__ == "__main__":

    job_dir = Path(r"D:\PROJECT\satya-setu\storage\video_processing\current_job")
    audio_path = job_dir / "audio.wav"

    result = transcribe_audio(audio_path)

    json_path = job_dir / "transcription.json"
    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=4)

    #txt_path = job_dir / "transcription.txt"
    txt_path = "transcription.txt"
    with open(txt_path, "w", encoding="utf-8") as file:
        file.write(result["full_text"])

    print("\nDetected Language:", result["language"])
    print("Language Confidence:", result["language_probability"])
    print(f"Saved: {json_path}")
    print(f"Saved: {txt_path}")

    print("\nTranscript:")
    print(result["full_text"])
