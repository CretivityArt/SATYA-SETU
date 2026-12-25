
"""
Satya Setu - Claim Extractor
---------------------------

Responsibilities:
1. Receive output from content_analyzer.py.
2. Identify individual factual claims.
3. Preserve the original claim wording.
4. Associate claims with transcript timestamps.
5. Return structured JSON.

This module does NOT:
- Classify claims.
- Verify claims.
- Generate true/false verdicts.
- Retrieve external evidence.
"""

import json
import requests

from pathlib import Path


# ------------------------------------------
# CONFIGURATION
# ------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:8b"


class ClaimExtractor:

    def __init__(self, model=MODEL_NAME):

        self.model = model

    # --------------------------------------
    # 1. CREATE EXTRACTION PROMPT
    # --------------------------------------

    def create_prompt(self, content_data):

        aggregated_data = content_data["aggregated_content"]

        speech = aggregated_data["speech"]

        segments = speech["segments"]

        context = content_data.get("context_analysis", {})

        # Prepare timestamped transcript
        transcript_data = []

        for segment in segments:

            transcript_data.append({
                "segment_id": segment["segment_id"],
                "start": segment["start"],
                "end": segment["end"],
                "text": segment["text"]
            })

        prompt = f"""
You are the factual claim extraction engine of Satya Setu,
an AI-powered misinformation intelligence platform.

Your task is to identify individual factual claims
from the provided video transcript.

VIDEO CONTEXT:

Main Topic: {context.get("main_topic", "unknown")}

Summary: {context.get("summary", "unknown")}

Primary Language: {speech.get("primary_language", "unknown")}

TIMESTAMPED TRANSCRIPT:

{json.dumps(transcript_data, ensure_ascii=False, indent=2)}

WHAT IS A FACTUAL CLAIM?

A factual claim is a statement that can potentially
be checked against evidence.

Examples:
- The government announced a new financial scheme.
- A medicine reduces blood pressure.
- An earthquake occurred in Kolkata.
- The population of a city is 10 million.

DO NOT EXTRACT:

- Personal opinions.
- Questions without factual assertions.
- Greetings and introductions.
- Pure emotional statements.
- General expressions without verifiable information.
- Commands or calls to action without factual assertions.

EXTRACTION RULES:

1. Extract each distinct factual claim separately.
2. Preserve the original wording and language.
3. Do not translate or rewrite the claim.
4. Do not invent missing information.
5. Do not treat opinions as factual claims.
6. A claim may span multiple transcript segments.
7. Include the segment IDs that contain the claim.
8. Do not generate timestamps yourself.
9. Do not determine whether claims are true or false.
10. Do not extract the same claim multiple times.

IMPORTANT:

A statement does not need to be false or suspicious
to qualify as a factual claim.

Extract ordinary factual statements as well.

OUTPUT FORMAT:

Return ONLY valid JSON using this structure:

{{
    "claims": [
        {{
            "claim_text": "Original factual statement",
            "source_segment_ids": ["SEG_0001"]
        }}
    ]
}}

If no factual claims are found, return:

{{
    "claims": []
}}
"""

        return prompt

    # --------------------------------------
    # 2. SEND PROMPT TO OLLAMA
    # --------------------------------------

    def ask_ollama(self, prompt):

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json"
        }

        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=300
        )

        response.raise_for_status()

        result = response.json()

        return result.get("response", "")

    # --------------------------------------
    # 3. PARSE LLM RESPONSE
    # --------------------------------------

    def parse_response(self, response_text):

        if not response_text:
            raise ValueError("Ollama returned an empty response.")

        response_text = response_text.strip()

        # Remove accidental Markdown formatting
        if response_text.startswith("```"):

            response_text = response_text.replace("```json", "", 1)
            response_text = response_text.replace("```", "")

        try:
            result = json.loads(response_text)

        except json.JSONDecodeError:

            start = response_text.find("{")
            end = response_text.rfind("}")

            if start == -1 or end == -1:
                raise ValueError("Invalid JSON from Ollama.")

            result = json.loads(response_text[start:end + 1])

        if not isinstance(result, dict):
            raise ValueError("LLM response must be a JSON object.")

        if "claims" not in result:
            raise ValueError("Missing claims field in LLM response.")

        if not isinstance(result["claims"], list):
            raise ValueError("Claims must be a list.")

        return result

    # --------------------------------------
    # 4. ADD TIMESTAMPS TO CLAIMS
    # --------------------------------------

    def attach_timestamps(self, claims, segments):

        # Create a lookup for transcript segments
        segment_lookup = {}

        for segment in segments:

            segment_lookup[segment["segment_id"]] = segment

        extracted_claims = []

        for index, claim in enumerate(claims):

            claim_text = claim.get("claim_text", "").strip()

            segment_ids = claim.get("source_segment_ids", [])

            if not claim_text or not isinstance(segment_ids, list):
                continue

            # Find the original transcript segments
            matched_segments = []

            for segment_id in segment_ids:

                segment = segment_lookup.get(segment_id)

                if segment:
                    matched_segments.append(segment)

            # Ignore claims without valid source segments
            if not matched_segments:
                continue

            # Calculate claim timestamp from source segments
            start_time = min(
                segment["start"] for segment in matched_segments
            )

            end_time = max(
                segment["end"] for segment in matched_segments
            )

            extracted_claims.append({

                "claim_id": f"CLAIM_{len(extracted_claims) + 1:04d}",

                "claim_text": claim_text,

                "language": "original",

                "source_segment_ids": [
                    segment["segment_id"]
                    for segment in matched_segments
                ],

                "timestamp": {
                    "start": start_time,
                    "end": end_time
                }

            })

        return extracted_claims

    # --------------------------------------
    # 5. EXTRACT FACTUAL CLAIMS
    # --------------------------------------

    def extract(self, content_data):

        # Step 1: Get aggregated transcript
        if not isinstance(content_data, dict):
            raise ValueError("Content analysis must be a dictionary.")

        aggregated_data = content_data.get("aggregated_content")

        if not isinstance(aggregated_data, dict):
            raise ValueError("Aggregated content is missing.")

        speech = aggregated_data.get("speech", {})

        segments = speech.get("segments", [])

        if not segments:
            raise ValueError("No transcript segments available.")

        # Step 2: Create extraction prompt
        prompt = self.create_prompt(content_data)

        # Step 3: Ask Qwen3 to extract claims
        llm_response = self.ask_ollama(prompt)

        # Step 4: Parse LLM response
        parsed_response = self.parse_response(llm_response)

        # Step 5: Attach original timestamps
        claims = self.attach_timestamps(
            parsed_response["claims"],
            segments
        )

        # Step 6: Prepare final output
        result = {

            "video_id": aggregated_data["video_id"],

            "language": speech.get(
                "primary_language", "unknown"
            ),

            "total_claims": len(claims),

            "claims": claims,

            "extraction_status": "completed"

        }

        return result

    # --------------------------------------
    # 6. SAVE CLAIMS AS JSON
    # --------------------------------------

    def save_result(self, result, output_path):

        path = Path(output_path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(path, "w", encoding="utf-8") as file:

            json.dump(
                result,
                file,
                ensure_ascii=False,
                indent=4
            )

        return str(path.resolve())


# ------------------------------------------
# EASY-TO-USE FUNCTION
# ------------------------------------------

def extract_video_claims(
    content_data,
    output_path=None
):

    extractor = ClaimExtractor()

    result = extractor.extract(content_data)

    if output_path:

        extractor.save_result(
            result,
            output_path
        )

    return result
