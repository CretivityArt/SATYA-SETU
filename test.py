
"""
Satya Setu - Actual Storage Pipeline Test

INPUT:
    storage/transcription.txt
    storage/manifest.json

No sample transcript.
No randomly generated metadata.
Uses actual stored video data.
"""

import json
import requests

from pathlib import Path
from satya_setu_pipeline import run_satya_setu


# ==========================================
# 1. CONFIGURATION
# ==========================================

STORAGE_DIR = Path(
    r"D:\PROJECT\satya-setu\storage\video_processing\current_job"
)

TRANSCRIPT_JSON_FILE = STORAGE_DIR / "transcription.json"
TRANSCRIPT_FILE = STORAGE_DIR / "transcription.txt"
MANIFEST_FILE = STORAGE_DIR / "manifest.json"

OUTPUT_DIR = Path(__file__).resolve().parent / "output"

VIDEO_ID = "SS_ACTUAL_TEST_001"
MODEL_NAME = "qwen3:4b"


# ==========================================
# 2. LOAD ACTUAL MANIFEST
# ==========================================

def load_manifest():

    if not MANIFEST_FILE.exists():
        raise FileNotFoundError(
            f"Manifest not found: {MANIFEST_FILE}"
        )

    with open(
        MANIFEST_FILE,
        "r",
        encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    if not isinstance(manifest, dict):
        raise ValueError(
            "manifest.json must contain a JSON object."
        )

    print("[PASS] Actual manifest.json loaded.")

    return manifest


# ==========================================
# 3. LOAD ACTUAL TRANSCRIPT TXT
# ==========================================

def load_transcript(duration):

    if TRANSCRIPT_JSON_FILE.exists():
        with open(
            TRANSCRIPT_JSON_FILE,
            "r",
            encoding="utf-8-sig"
        ) as file:
            transcription = json.load(file)

        if not isinstance(transcription, dict) or not transcription.get("segments"):
            raise ValueError(
                f"Invalid or empty transcription.json: {TRANSCRIPT_JSON_FILE}"
            )

        print("[PASS] Actual transcription.json loaded.")
        print("Detected language:", transcription.get("language", "unknown"))
        print("Segments:", len(transcription["segments"]))
        return transcription

    if not TRANSCRIPT_FILE.exists():
        raise FileNotFoundError(
            f"Transcript not found in {STORAGE_DIR}. "
            "Run `python speech_recognier.py` first to generate "
            "transcription.json / transcription.txt from audio.wav."
        )

    with open(
        TRANSCRIPT_FILE,
        "r",
        encoding="utf-8-sig"
    ) as file:

        transcript_text = file.read().strip()

    if not transcript_text:
        raise ValueError(
            "The actual transcription.txt file is empty."
        )

    # ContentAggregator expects timestamped segments.
    # Plain TXT has no segment timestamps, so the
    # complete transcript is represented as one segment.

    transcription = {

        "language": "unknown",

        "language_probability": None,

        "segments": [

            {
                "start": 0.0,
                "end": float(duration),
                "text": transcript_text
            }

        ]

    }

    print("[PASS] Actual transcription.txt loaded.")

    print(
        "Transcript characters:",
        len(transcript_text)
    )

    return transcription


# ==========================================
# 4. CHECK OLLAMA
# ==========================================

def check_ollama():

    print("\nChecking Ollama...")

    response = requests.get(
        "http://localhost:11434/api/tags",
        timeout=10
    )

    response.raise_for_status()

    models = response.json().get("models", [])

    if not any(
        model.get("name", "").startswith(MODEL_NAME)
        for model in models
    ):

        raise RuntimeError(
            f"{MODEL_NAME} is not available in Ollama."
        )

    print("[PASS] Ollama connected.")
    print(f"[PASS] {MODEL_NAME} available.")


# ==========================================
# 5. PREPARE ACTUAL INPUT DATA
# ==========================================

def prepare_data():

    manifest = load_manifest()

    # Processed manifests store media properties under ``video`` while
    # older manifests may keep them under metadata or video_metadata.
    video_data = manifest.get("video")
    if not isinstance(video_data, dict):
        video_data = {}

    metadata = (
        manifest.get("metadata")
        or manifest.get("video_metadata")
        or video_data
        or manifest
    )

    if not isinstance(metadata, dict):
        raise ValueError(
            "Invalid video metadata in manifest.json."
        )

    duration = (
        metadata.get("duration")
        or video_data.get("duration")
        or manifest.get("duration")
    )

    if duration is None:
        raise ValueError(
            "Video duration is missing from manifest.json. "
            "Cannot construct the required transcript segment."
        )

    duration = float(duration)

    if duration <= 0:
        raise ValueError(
            "Invalid video duration in manifest.json."
        )

    # ContentAggregator reads duration directly from metadata. Keep it
    # available there even when it came from the nested video object.
    metadata = {**metadata, "duration": duration}

    transcription = load_transcript(duration)

    transcript_source = (
        TRANSCRIPT_JSON_FILE
        if TRANSCRIPT_JSON_FILE.exists()
        else TRANSCRIPT_FILE
    )

    source_info = {
        "manifest": manifest,
        "manifest_file": str(MANIFEST_FILE.resolve()),
        "transcript_file": str(transcript_source.resolve())
    }

    return metadata, transcription, source_info


# ==========================================
# 6. RUN PIPELINE
# ==========================================

def main():

    print("=" * 55)
    print("       SATYA SETU ACTUAL DATA TEST")
    print("=" * 55)

    check_ollama()

    metadata, transcription, source_info = prepare_data()

    print("\nRunning complete pipeline...")

    result = run_satya_setu(

        metadata=metadata,

        transcription=transcription,

        frames=[],

        video_id=VIDEO_ID,

        source_info=source_info

    )

    # ======================================
    # 7. DISPLAY RESULTS
    # ======================================

    print("\nCONTENT ANALYSIS")

    print(
        json.dumps(
            result["content_analysis"]["context_analysis"],
            indent=4,
            ensure_ascii=False
        )
    )

    claims = result["claim_extraction"]["claims"]

    print("\nEXTRACTED CLAIMS")

    for claim in claims:

        print("\nClaim ID:", claim["claim_id"])

        print("Claim:", claim["claim_text"])

        print("Timestamp:", claim.get("timestamp"))

    plans = result["research_planning"]["research_plans"]

    print("\nRESEARCH PLANS")

    for plan in plans:

        print("\nClaim ID:", plan.get("claim_id"))

        print("Queries:", plan.get("search_queries"))

    # ======================================
    # 8. VERIFY OUTPUT FILES
    # ======================================

    expected_files = [

        "content_analysis.json",

        "extracted_claims.json",

        "research_plans.json",

        "satya_setu_result.json"

    ]

    print("\nOUTPUT VERIFICATION")

    for filename in expected_files:

        path = OUTPUT_DIR / filename

        if not path.exists():

            raise FileNotFoundError(
                f"Missing output: {path}"
            )

        print("[PASS]", filename)

    print("\nTotal claims:", len(claims))

    print("Total research plans:", len(plans))

    print("Pipeline status:", result["pipeline_status"])

    print("\nSATYA SETU TEST COMPLETED.")


if __name__ == "__main__":
    main()
