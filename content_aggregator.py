
"""
Satya Setu - Content Aggregator

Combines video metadata, speech transcription,
and extracted frames into one structured document.

OCR is not included yet.
Claim extraction and verification are handled separately.
"""

import json
import uuid

from pathlib import Path
from datetime import datetime, timezone


class ContentAggregator:

    def aggregate(
        self,
        metadata,
        transcription,
        frames=None,
        video_id=None,
        source_info=None
    ):

        # Check input data
        if not isinstance(metadata, dict):
            raise ValueError("Metadata must be a dictionary.")

        if not isinstance(transcription, dict):
            raise ValueError("Transcription must be a dictionary.")

        if not transcription.get("segments"):
            raise ValueError("No transcription segments found.")

        # Generate video ID if not provided
        if not video_id:
            video_id = f"SS_{uuid.uuid4().hex[:12]}"

        duration = metadata.get("duration")

        if duration is not None:
            duration = float(duration)

        # ----------------------------------
        # 1. VIDEO METADATA
        # ----------------------------------

        width = metadata.get("width")
        height = metadata.get("height")

        resolution = None

        if width and height:
            resolution = f"{width}x{height}"

        file_size = metadata.get("size")
        if file_size is None:
            file_size = metadata.get("size_bytes")

        video_metadata = {
            "duration_seconds": duration,
            "file_size_bytes": file_size,
            "format": metadata.get("format"),
            "resolution": resolution,
            "width": width,
            "height": height,
            "fps": metadata.get("fps"),
            "video_codec": metadata.get("video_codec"),
            "audio_codec": metadata.get("audio_codec"),
            "has_audio": metadata.get("has_audio")
        }

        # ----------------------------------
        # 2. SPEECH TRANSCRIPTION
        # ----------------------------------

        segments = []
        transcript_lines = []

        for index, segment in enumerate(transcription["segments"]):

            # Support both dictionaries and segment objects
            if isinstance(segment, dict):
                start = segment.get("start")
                end = segment.get("end")
                text = segment.get("text")
            else:
                start = getattr(segment, "start", None)
                end = getattr(segment, "end", None)
                text = getattr(segment, "text", None)

            if start is None or end is None or text is None:
                raise ValueError(f"Invalid transcript segment: {index}")

            start = float(start)
            end = float(end)
            text = str(text).strip()

            if not text:
                continue

            if start < 0 or end < start:
                raise ValueError(f"Invalid timestamps in segment: {index}")

            # Keep timestamps within video duration
            if duration is not None:
                start = min(start, duration)
                end = min(end, duration)

            segments.append({
                "segment_id": f"SEG_{len(segments) + 1:04d}",
                "start": round(start, 3),
                "end": round(end, 3),
                "text": text
            })

            transcript_lines.append(text)

        if not segments:
            raise ValueError("No usable transcript segments found.")

        full_transcript = "\n".join(transcript_lines)

        speech_data = {
            "available": True,
            "primary_language": (
                transcription.get("language")
                or transcription.get("primary_language")
                or "unknown"
            ),
            "language_probability": transcription.get(
                "language_probability"
            ),
            "segment_count": len(segments),
            "full_transcript": full_transcript,
            "segments": segments
        }

        # ----------------------------------
        # 3. VIDEO FRAME REFERENCES
        # ----------------------------------

        frame_references = []

        for index, frame in enumerate(frames or []):

            if not isinstance(frame, dict):
                continue

            frame_path = frame.get("path") or frame.get("frame_path")

            if not frame_path:
                continue

            timestamp = frame.get("timestamp")

            if timestamp is not None:
                timestamp = float(timestamp)

                if timestamp < 0:
                    continue

                if duration is not None:
                    timestamp = min(timestamp, duration)

            frame_number = frame.get("frame_number")

            if frame_number is not None:
                frame_id = f"FRAME_{int(frame_number):04d}"
            else:
                frame_id = f"FRAME_{index + 1:04d}"

            frame_references.append({
                "frame_id": frame_id,
                "timestamp": (
                    round(timestamp, 3)
                    if timestamp is not None else None
                ),
                "path": str(frame_path)
            })

        frame_references.sort(
            key=lambda frame: (
                frame["timestamp"] is None,
                frame["timestamp"] or 0
            )
        )

        # ----------------------------------
        # 4. FINAL AGGREGATED DOCUMENT
        # ----------------------------------

        document = {
            "schema_version": "1.0.0",
            "video_id": video_id,
            "created_at": datetime.now(timezone.utc).isoformat(),

            "source": source_info or {},

            "video_metadata": video_metadata,

            "speech": speech_data,

            "visual_data": {
                "frames_available": len(frame_references) > 0,
                "frame_count": len(frame_references),
                "frame_references": frame_references,

                # OCR will be added later
                "ocr_available": False,
                "ocr_status": "not_implemented",
                "ocr_results": None
            },

            "analysis_status": {
                "aggregation": "completed",
                "context_analysis": "pending",
                "claim_extraction": "pending",
                "claim_classification": "pending",
                "evidence_verification": "pending"
            }
        }

        return document

    # ----------------------------------
    # 5. SAVE DOCUMENT AS JSON
    # ----------------------------------

    def save_json(self, document, output_path):

        path = Path(output_path)

        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w", encoding="utf-8") as file:
            json.dump(
                document,
                file,
                ensure_ascii=False,
                indent=4
            )

        return str(path.resolve())


# Easy-to-use function
def aggregate_video_content(
    metadata,
    transcription,
    frames=None,
    video_id=None,
    source_info=None,
    output_path=None
):

    aggregator = ContentAggregator()

    document = aggregator.aggregate(
        metadata=metadata,
        transcription=transcription,
        frames=frames,
        video_id=video_id,
        source_info=source_info
    )

    if output_path:
        aggregator.save_json(document, output_path)

    return document
