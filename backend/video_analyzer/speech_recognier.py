
from faster_whisper import WhisperModel
from pathlib import Path


# Load the multilingual Whisper model
model = WhisperModel(
    "small",
    device="cpu",
    compute_type="int8"
)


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

    audio_path = r"D:\PROJECT\satya-setu\storage\video_processing\current_job\audio.wav"

    result = transcribe_audio(audio_path)

    print("\nDetected Language:", result["language"])
    print("Language Confidence:", result["language_probability"])

    print("\nTranscript:")
    print(result["full_text"])
