
"""
Satya Setu - Main Pipeline
--------------------------

This is the central orchestrator of Satya Setu.

It coordinates:

1. Content Analyzer
2. Claim Extractor
3. Research Planner

Video processing and speech recognition
are supplied as inputs from their existing modules.

The pipeline saves the output of every stage.
"""

import json

from pathlib import Path

from content_analyzer import ContentAnalyzer
from claim_extractor import ClaimExtractor
from research_planner import ResearchPlanner


# ------------------------------------------
# CONFIGURATION
# ------------------------------------------

OUTPUT_DIRECTORY = Path(__file__).resolve().parent / "output"


class SatyaSetuPipeline:

    def __init__(self):

        self.analyzer = ContentAnalyzer()

        self.claim_extractor = ClaimExtractor()

        self.research_planner = ResearchPlanner()

        OUTPUT_DIRECTORY.mkdir(
            parents=True,
            exist_ok=True
        )

    # --------------------------------------
    # 1. SAVE JSON OUTPUT
    # --------------------------------------

    def save_json(self, data, filename):

        path = OUTPUT_DIRECTORY / filename

        with open(path, "w", encoding="utf-8") as file:

            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4
            )

        return str(path.resolve())

    # --------------------------------------
    # 2. RUN COMPLETE PIPELINE
    # --------------------------------------

    def run(
        self,
        metadata,
        transcription,
        frames=None,
        video_id=None,
        source_info=None
    ):

        print("\n================================")
        print("       SATYA SETU PIPELINE")
        print("================================")

        # ----------------------------------
        # STAGE 1: CONTENT ANALYSIS
        # ----------------------------------

        print("\n[1/3] Analyzing video context...")

        content_result = self.analyzer.analyze(

            metadata=metadata,

            transcription=transcription,

            frames=frames,

            video_id=video_id,

            source_info=source_info

        )

        self.save_json(
            content_result,
            "content_analysis.json"
        )

        print("Content analysis completed.")

        # ----------------------------------
        # STAGE 2: CLAIM EXTRACTION
        # ----------------------------------

        print("\n[2/3] Extracting factual claims...")

        claims_result = self.claim_extractor.extract(
            content_result
        )

        self.save_json(
            claims_result,
            "extracted_claims.json"
        )

        print(
            f"Extracted {claims_result['total_claims']} claims."
        )

        # ----------------------------------
        # STAGE 3: RESEARCH PLANNING
        # ----------------------------------

        print("\n[3/3] Creating research plans...")

        research_result = self.research_planner.plan(

            claims_data=claims_result,

            video_context=content_result["context_analysis"]

        )

        self.save_json(
            research_result,
            "research_plans.json"
        )

        print("Research planning completed.")

        # ----------------------------------
        # FINAL PIPELINE OUTPUT
        # ----------------------------------

        final_result = {

            "video_id": content_result["video_id"],

            "content_analysis": content_result,

            "claim_extraction": claims_result,

            "research_planning": research_result,

            "pipeline_status": "completed"

        }

        self.save_json(
            final_result,
            "satya_setu_result.json"
        )

        print("\n================================")
        print("      PIPELINE COMPLETED")
        print("================================")

        print(
            "Total claims:",
            claims_result["total_claims"]
        )

        print(
            "Research plans:",
            research_result["total_research_plans"]
        )

        print(
            "\nOutput directory:",
            OUTPUT_DIRECTORY.resolve()
        )

        return final_result


# ------------------------------------------
# EASY-TO-USE FUNCTION
# ------------------------------------------

def run_satya_setu(
    metadata,
    transcription,
    frames=None,
    video_id=None,
    source_info=None
):

    pipeline = SatyaSetuPipeline()

    return pipeline.run(

        metadata=metadata,

        transcription=transcription,

        frames=frames,

        video_id=video_id,

        source_info=source_info

    )
