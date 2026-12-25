
import os
import shutil
import sys
from pathlib import Path


# ---------------- CONFIGURATION ----------------

MODEL_SIZE = "large-v3-turbo"

def prepare_cuda_dll_paths():
    if os.name != "nt":
        return

    search_roots = [
        Path(sys.prefix),
        Path(sys.prefix) / "Lib" / "site-packages",
    ]
    search_dirs = []

    for root in search_roots:
        if root.exists():
            search_dirs.extend(root.glob("**/nvidia/*/bin"))

    search_dirs.extend(
        Path(directory)
        for directory in os.getenv("PATH", "").split(os.pathsep)
        if directory
    )

    seen = set()
    for directory in search_dirs:
        directory = directory.resolve()
        if directory in seen or not directory.is_dir():
            continue
        seen.add(directory)
        os.environ["PATH"] = str(directory) + os.pathsep + os.getenv("PATH", "")
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(str(directory))
            except OSError:
                pass


def cuda_runtime_available():
    if os.name != "nt":
        return shutil.which("nvidia-smi") is not None

    for directory in os.getenv("PATH", "").split(os.pathsep):
        if not directory:
            continue
        path = Path(directory)
        if path.is_dir() and any(path.glob("cublas64_*.dll")):
            return True
    return False


prepare_cuda_dll_paths()

from faster_whisper import WhisperModel

# GPU is the default. Missing CUDA DLLs are handled by load_model(), which
# falls back to CPU when CUDA cannot be initialized.
DEVICE = os.getenv("WHISPER_DEVICE", "cuda").lower()

COMPUTE_TYPE = os.getenv(
    "WHISPER_COMPUTE_TYPE",
    "float16" if DEVICE == "cuda" else "int8"
)

# Set True to automatically detect language
AUTO_LANGUAGE = True


# ---------------- LOAD MODEL ----------------

def load_model():

    global model_device

    if DEVICE not in ("cuda", "cpu"):
        raise ValueError("WHISPER_DEVICE must be 'cuda' or 'cpu'.")

    if DEVICE == "cpu":
        print(f"Loading {MODEL_SIZE} on CPU...")
        model_device = "cpu"
        return WhisperModel(
            MODEL_SIZE,
            device="cpu",
            compute_type=COMPUTE_TYPE
        )

    try:
        print(f"Loading {MODEL_SIZE} on GPU...")

        model = WhisperModel(
            MODEL_SIZE,
            device=DEVICE,
            compute_type=COMPUTE_TYPE
        )

        print("GPU model loaded successfully.")
        model_device = "cuda"
        return model

    except Exception as e:

        print(f"GPU unavailable: {e}")
        print("Switching to CPU...")
        model_device = "cpu"

        return WhisperModel(
            MODEL_SIZE,
            device="cpu",
            compute_type="int8"
        )


model = load_model()


# ---------------- SPEECH RECOGNITION ----------------

CUDA_RUNTIME_MARKERS = (
    "cublas64_",
    "cudart64_",
    "cudnn64_",
    "cufft64_",
    "cuda runtime",
)


def is_cuda_runtime_error(error):
    message = str(error).lower()
    return "cuda" in message or any(
        marker in message
        for marker in CUDA_RUNTIME_MARKERS
    )


def switch_to_cpu():
    global model, model_device

    print("CUDA runtime unavailable; switching to CPU...")
    model_device = "cpu"
    model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")


def transcribe_audio(audio_path, language=None):

    global model, model_device

    audio_path = Path(audio_path)

    if not audio_path.exists():
        raise FileNotFoundError(f"Audio not found: {audio_path}")

    if language is None and not AUTO_LANGUAGE:
        language = "hi"

    try:
        segments, info = model.transcribe(
            str(audio_path),

            language=language,

            task="transcribe",

            beam_size=5,
            best_of=5,

            temperature=0,

            vad_filter=True,

            vad_parameters={
                "min_silence_duration_ms": 500
            },

            condition_on_previous_text=True,

            initial_prompt=(
                "This is an Indian social media video. "
                "It may contain Hindi, Bengali, English "
                "or a mixture of these languages."
            )
        )
    except Exception as error:
        if model_device == "cuda" and is_cuda_runtime_error(error):
            print(f"CUDA runtime unavailable during transcription: {error}")
            switch_to_cpu()
            return transcribe_audio(audio_path, language)
        raise

    transcript_segments = []
    full_text = []

    # Important: transcription starts during iteration
    try:
        for segment in segments:

            text = segment.text.strip()

            if not text:
                continue

            full_text.append(text)

            transcript_segments.append({
                "start": round(segment.start, 2),
                "end": round(segment.end, 2),
                "text": text
            })
    except Exception as error:
        # faster-whisper generates segments lazily, so missing CUDA DLLs can
        # surface here even when WhisperModel() initially loaded successfully.
        if model_device != "cuda" or not is_cuda_runtime_error(error):
            raise

        print(f"CUDA runtime unavailable during transcription: {error}")
        switch_to_cpu()
        return transcribe_audio(audio_path, language)

    return {
        "language": info.language,
        "language_probability": round(
            info.language_probability, 3
        ),
        "full_text": " ".join(full_text),
        "segments": transcript_segments
    }


# ---------------- TESTING ----------------

if __name__ == "__main__":

    audio_path = r"D:\PROJECT\satya-setu\storage\video_processing\current_job\audio.wav"

    language_input = input(
        "Language (hi/bn/en or auto): "
    ).strip().lower()

    language = None if language_input in ("", "auto") else language_input

    result = transcribe_audio(audio_path, language)

    print("\nDetected language:", result["language"])
    print("Language confidence:", result["language_probability"])

    print("\nTranscript:\n")
    print(result["full_text"])
    f=open(r"D:\PROJECT\satya-setu\storage\video_processing\current_job\transcript.txt","w",encoding="utf-8")
    f.write(result["full_text"])
    f.close()
    print("\nTimestamped segments:")

    for segment in result["segments"]:
        print(
            f"[{segment['start']} - {segment['end']}] "
            f"{segment['text']}"
        )
