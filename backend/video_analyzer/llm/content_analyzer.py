
"""
Satya Setu - Content Analyzer
-----------------------------

Responsibilities:
1. Aggregate video metadata, transcript and frames.
2. Send aggregated content to Qwen3 through Ollama.
3. Understand the video's context.
4. Return structured JSON analysis.

This module does NOT:
- Extract individual factual claims.
- Verify claims.
- Generate true/false verdicts.
- Perform OCR.
"""

import json
import requests

from pathlib import Path

from content_aggregator import ContentAggregator


# ------------------------------------------
# CONFIGURATION
# ------------------------------------------

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen3:8b"


class ContentAnalyzer:

    def __init__(self, model=MODEL_NAME):

        self.model = model

        # Content aggregator
        self.aggregator = ContentAggregator()

    # --------------------------------------
    # 1. AGGREGATE VIDEO CONTENT
    # --------------------------------------

    def aggregate_content(
        self,
        metadata,
        transcription,
        frames=None,
        video_id=None,
        source_info=None
    ):

        return self.aggregator.aggregate(
            metadata=metadata,
            transcription=transcription,
            frames=frames,
            video_id=video_id,
            source_info=source_info
        )

    # --------------------------------------
    # 2. CREATE ANALYSIS PROMPT
    # --------------------------------------

    def create_prompt(self, aggregated_data):

        speech = aggregated_data["speech"]

        transcript = speech["full_transcript"]
        language = speech["primary_language"]

        video_metadata = aggregated_data["video_metadata"]

        prompt = f"""
You are the contextual understanding engine of Satya Setu,
an AI-powered misinformation intelligence platform.

Analyze the provided video content carefully.

Your task is to understand WHAT the video is about,
WHY it was created, and WHAT subjects it discusses.

VIDEO INFORMATION:

Primary Language: {language}
Duration: {video_metadata.get("duration_seconds")} seconds
Resolution: {video_metadata.get("resolution")}
Video ID: {aggregated_data["video_id"]}

TRANSCRIPT:

{transcript}

YOUR TASK:

Identify the following information:

1. main_topic:
   The central topic discussed in the video.

2. content_category:
   One or more relevant categories, such as:
   politics, government_scheme, health, finance,
   education, science, technology, agriculture,
   entertainment, social_issue, public_safety,
   history, religion, sports, or other.

3. content_intent:
   The apparent purpose of the content.
   Examples: informational, educational, promotional,
   persuasive, entertainment, opinion, or unknown.

4. summary:
   A short and objective summary of the video.

5. key_entities:
   Important people, organizations, locations,
   institutions, and groups mentioned.

6. key_subjects:
   The major subjects or issues discussed.

7. risk_indicators:
   Potential warning signs that deserve further examination.
   Examples:
   - Unspecified government announcements
   - Specific financial promises
   - Medical claims
   - Sensational statements
   - Unsupported statistics
   - Calls for urgent action

8. requires_fact_checking:
   Whether the content contains factual statements
   that should be examined.

IMPORTANT RULES:

- Use the transcript as your primary information source.
- Do not invent people, organizations or events.
- Do not assume that a statement is true.
- Do not declare any claim true or false.
- Distinguish what the speaker says from established facts.
- If information is missing, use "unknown" or an empty list.
- Do not treat the presence of a risk indicator as proof
  of misinformation.
- Preserve the original language when identifying entities.

OUTPUT FORMAT:

Return ONLY valid JSON in this structure:

{{
    "main_topic": "string",
    "content_category": ["string"],
    "content_intent": "string",
    "summary": "string",
    "key_entities": [
        {{
            "name": "string",
            "type": "string"
        }}
    ],
    "key_subjects": ["string"],
    "risk_indicators": ["string"],
    "requires_fact_checking": true
}}
"""

        return prompt

    # --------------------------------------
    # 3. SEND CONTENT TO OLLAMA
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
    # 4. CONVERT LLM RESPONSE TO JSON
    # --------------------------------------

    def parse_response(self, response_text):

        if not response_text:
            raise ValueError("Ollama returned an empty response.")

        # Remove any accidental Markdown formatting
        response_text = response_text.strip()

        if response_text.startswith("```"):
            response_text = response_text.replace("```json", "", 1)
            response_text = response_text.replace("```", "")

        # Convert text into a Python dictionary
        try:
            result = json.loads(response_text)

        except json.JSONDecodeError:

            # Try extracting the JSON object
            start = response_text.find("{")
            end = response_text.rfind("}")

            if start == -1 or end == -1:
                raise ValueError(
                    "Ollama did not return valid JSON."
                )

            result = json.loads(response_text[start:end + 1])

        if not isinstance(result, dict):
            raise ValueError("Context analysis must be a JSON object.")

        # Check required fields
        required_fields = [
            "main_topic",
            "content_category",
            "content_intent",
            "summary",
            "key_entities",
            "key_subjects",
            "risk_indicators",
            "requires_fact_checking"
        ]

        for field in required_fields:
            if field not in result:
                raise ValueError(
                    f"Missing field in LLM response: {field}"
                )

        # Check field types
        if not isinstance(result["content_category"], list):
            raise ValueError("content_category must be a list.")

        if not isinstance(result["key_entities"], list):
            raise ValueError("key_entities must be a list.")

        if not isinstance(result["key_subjects"], list):
            raise ValueError("key_subjects must be a list.")

        if not isinstance(result["risk_indicators"], list):
            raise ValueError("risk_indicators must be a list.")

        if not isinstance(result["requires_fact_checking"], bool):
            raise ValueError(
                "requires_fact_checking must be true or false."
            )

        return result

    # --------------------------------------
    # 5. COMPLETE CONTENT ANALYSIS
    # --------------------------------------

    def analyze(
        self,
        metadata,
        transcription,
        frames=None,
        video_id=None,
        source_info=None
    ):

        # Step 1: Aggregate all video information
        aggregated_data = self.aggregate_content(
            metadata=metadata,
            transcription=transcription,
            frames=frames,
            video_id=video_id,
            source_info=source_info
        )

        # Step 2: Create the LLM prompt
        prompt = self.create_prompt(aggregated_data)

        # Step 3: Ask Qwen3 to understand the content
        llm_response = self.ask_ollama(prompt)

        # Step 4: Convert response into structured JSON
        context_analysis = self.parse_response(llm_response)

        # Step 5: Combine both outputs
        final_result = {
            "schema_version": "1.0.0",
            "video_id": aggregated_data["video_id"],

            "aggregated_content": aggregated_data,

            "context_analysis": context_analysis,

            "analysis_status": "completed"
        }

        return final_result

    # --------------------------------------
    # 6. SAVE FINAL RESULT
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

def analyze_video_content(
    metadata,
    transcription,
    frames=None,
    video_id=None,
    source_info=None,
    output_path=None
):

    analyzer = ContentAnalyzer()

    result = analyzer.analyze(
        metadata=metadata,
        transcription=transcription,
        frames=frames,
        video_id=video_id,
        source_info=source_info
    )

    if output_path:
        analyzer.save_result(
            result,
            output_path
        )

    return result
