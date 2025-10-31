"""
ADHA Multi-Agent Complaint Processing Pipeline
Orchestrates 3 agents in sequence:
1. Language Detection Agent
2. Language Translation Agent
3. Complaint Classification Agent
"""

import os
import sys
import asyncio
import time
from pathlib import Path

# Add the agents directory to Python path
AGENTS_DIR = Path(__file__).parent
DATA_DIR = AGENTS_DIR.parent / "Data"

# Import agent processing functions
from language_detection_agent import process_dataset as detect_language
from language_translation_agent import process_translation as translate_complaints
from complaint_classification_agent import process_classification as classify_complaints


class PipelineStage:
    """Track progress and timing for each pipeline stage"""
    def __init__(self, name, stage_num, total_stages):
        self.name = name
        self.stage_num = stage_num
        self.total_stages = total_stages
        self.start_time = None
        self.end_time = None

    def start(self):
        """Start timing this stage"""
        print(f"\n{'='*80}")
        print(f"[Stage {self.stage_num}/{self.total_stages}] {self.name}")
        print(f"{'='*80}")
        self.start_time = time.time()

    def complete(self):
        """Mark stage as complete and show duration"""
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        minutes = int(duration // 60)
        seconds = int(duration % 60)

        time_str = f"{minutes}m {seconds}s" if minutes > 0 else f"{seconds}s"
        print(f"\n✓ {self.name} complete!")
        print(f"⏱️  Time: {time_str}")


async def run_pipeline(input_file: str, output_dir: str = None):
    """
    Run the complete multi-agent pipeline

    Args:
        input_file: Path to the input Excel file
        output_dir: Directory to save output files (defaults to Data folder)
    """
    pipeline_start = time.time()

    # Setup paths
    if output_dir is None:
        output_dir = DATA_DIR
    else:
        output_dir = Path(output_dir)

    input_path = Path(input_file)

    # Define intermediate file paths
    stage1_output = output_dir / "ADHA-CCS-V1-LanguageDetectionResult.xlsx"
    stage2_output = output_dir / "ADHA-CCS-V1-LanguageTranslationResult.xlsx"
    stage3_output = output_dir / "ADHA-CCS-V1-FinalProcessedComplaints.xlsx"

    # Print header
    print("\n" + "="*80)
    print("🔄 ADHA Multi-Agent Complaint Processing Pipeline")
    print("="*80)
    print(f"\n📁 Input: {input_path.name}")
    print(f"📂 Output Directory: {output_dir}")

    try:
        # ============================================================
        # STAGE 1: Language Detection
        # ============================================================
        stage1 = PipelineStage("Language Detection Agent", 1, 3)
        stage1.start()

        await detect_language(str(input_path), str(stage1_output))

        stage1.complete()

        # ============================================================
        # STAGE 2: Language Translation
        # ============================================================
        stage2 = PipelineStage("Language Translation Agent", 2, 3)
        stage2.start()

        await translate_complaints(str(stage1_output), str(stage2_output))

        stage2.complete()

        # ============================================================
        # STAGE 3: Complaint Classification
        # ============================================================
        stage3 = PipelineStage("Complaint Classification Agent", 3, 3)
        stage3.start()

        await classify_complaints(str(stage2_output), str(stage3_output))

        stage3.complete()

        # ============================================================
        # Pipeline Summary
        # ============================================================
        pipeline_end = time.time()
        total_duration = pipeline_end - pipeline_start
        total_minutes = int(total_duration // 60)
        total_seconds = int(total_duration % 60)

        print("\n" + "="*80)
        print("✅ PIPELINE COMPLETE!")
        print("="*80)
        print(f"\n📊 Summary:")
        print(f"   Stage 1 (Language Detection):  {int(stage1.end_time - stage1.start_time)}s")
        print(f"   Stage 2 (Translation):          {int(stage2.end_time - stage2.start_time)}s")
        print(f"   Stage 3 (Classification):       {int(stage3.end_time - stage3.start_time)}s")
        print(f"\n⏱️  Total Pipeline Time: {total_minutes}m {total_seconds}s" if total_minutes > 0 else f"\n⏱️  Total Pipeline Time: {total_seconds}s")
        print(f"\n📄 Final Output: {stage3_output.name}")
        print(f"📍 Location: {stage3_output}")
        print("\n" + "="*80)

        return str(stage3_output)

    except Exception as e:
        print(f"\n❌ Pipeline Error: {str(e)}")
        print("\nPipeline stopped. Check the error above for details.")
        raise


def main():
    """Main entry point for the pipeline"""
    # Default input file (updated to ADHA_Complaints.xlsx)
    default_input = Path("/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA_Complaints.xlsx")

    # Check if custom input provided via command line
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    else:
        input_file = str(default_input)

    # Verify input file exists
    if not Path(input_file).exists():
        print(f"❌ Error: Input file not found: {input_file}")
        sys.exit(1)

    # Run the pipeline
    try:
        asyncio.run(run_pipeline(input_file))
    except KeyboardInterrupt:
        print("\n\n⚠️  Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Pipeline failed: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
