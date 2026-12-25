
"""
Satya Setu - Content Analyzer Test

Tests:
1. Content aggregation
2. Ollama connection
3. Qwen3 contextual understanding
4. JSON output generation
"""

import json

from llm.content_analyzer import ContentAnalyzer


# ------------------------------------------
# 1. SAMPLE VIDEO METADATA
# ------------------------------------------

metadata = {
    "duration": 30.0,
    "size": 5000000,
    "format": "mp4",
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "video_codec": "h264",
    "audio_codec": "aac",
    "has_audio": True
}


# ------------------------------------------
# 2. SAMPLE TRANSCRIPTION
# ------------------------------------------

transcription = {

    "language": "hi",

    "language_probability": 0.98,

    "segments": [

        {
            "start": 0.0,
            "end": 5.0,
            "text": "सरकार ने किसानों के लिए एक नई योजना की घोषणा की है।"
        },

        {
            "start": 5.0,
            "end": 12.0,
            "text": "इस योजना के तहत प्रत्येक किसान को दस हजार रुपये मिलेंगे।"
        },

        {
            "start": 12.0,
            "end": 20.0,
            "text": "यह पैसा सीधे किसानों के बैंक खाते में भेजा जाएगा।"
        },

        {
            "start": 20.0,
            "end": 27.0,
            "text": "इस योजना का लाभ देश के सभी किसानों को मिलेगा।"
        }

    ]
}


# ------------------------------------------
# 3. SAMPLE VIDEO FRAMES
# ------------------------------------------

frames = [

    {
        "frame_number": 1,
        "timestamp": 0.0,
        "path": "storage/frames/frame_0001.jpg"
    },

    {
        "frame_number": 2,
        "timestamp": 10.0,
        "path": "storage/frames/frame_0002.jpg"
    },

    {
        "frame_number": 3,
        "timestamp": 20.0,
        "path": "storage/frames/frame_0003.jpg"
    }

]


# ------------------------------------------
# 4. SOURCE INFORMATION
# ------------------------------------------

source_info = {

    "platform": "youtube",

    "source_url": "https://www.youtube.com/watch?v=example",

    "source_type": "video"

}


# ------------------------------------------
# 5. RUN CONTENT ANALYZER
# ------------------------------------------

def main():

    print("\n===================================")
    print(" SATYA SETU - CONTENT ANALYZER TEST")
    print("===================================\n")

    try:

        # Initialize analyzer
        analyzer = ContentAnalyzer()

        print("[1] Running content aggregation...")

        # Run complete analysis
        result = analyzer.analyze(

            metadata=metadata,

            transcription=transcription,

            frames=frames,

            video_id="SS_TEST_001",

            source_info=source_info

        )

        print("[SUCCESS] Content aggregation completed.")

        print("\n[2] Contextual understanding completed.")

        # Display contextual analysis
        print("\n========== CONTEXT ANALYSIS ==========\n")

        print(json.dumps(

            result["context_analysis"],

            indent=4,

            ensure_ascii=False

        ))

        # Display aggregation information
        aggregated_data = result["aggregated_content"]

        print("\n========== AGGREGATION SUMMARY ==========\n")

        print("Video ID:", aggregated_data["video_id"])

        print(
            "Language:",
            aggregated_data["speech"]["primary_language"]
        )

        print(
            "Transcript Segments:",
            aggregated_data["speech"]["segment_count"]
        )

        print(
            "Extracted Frames:",
            aggregated_data["visual_data"]["frame_count"]
        )

        print(
            "Transcript:",
            aggregated_data["speech"]["full_transcript"]
        )

        # Save final result
        output_path = "storage/reports/test_content_analysis.json"

        analyzer.save_result(
            result,
            output_path
        )

        print("\n[SUCCESS] Analysis saved to:", output_path)

        print("\n===================================")
        print(" TEST COMPLETED SUCCESSFULLY")
        print("===================================\n")

    except Exception as error:

        print("\n[ERROR] Content analysis failed.")

        print("Reason:", error)


# ------------------------------------------
# 6. EXECUTION
# ------------------------------------------

if __name__ == "__main__":
    main()
