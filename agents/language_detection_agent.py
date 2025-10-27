"""
Simple Language Detection Agent for Customer Complaints
Classifies complaints as English or Arabic using Azure OpenAI
"""

import os
import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent
import asyncio

# Load environment variables
load_dotenv()


# Define the output structure
class LanguageResult(BaseModel):
    """Result of language classification"""
    language: str = Field(description="Either 'English' or 'Arabic'")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    reasoning: str = Field(description="Brief explanation of the classification")


# Create the AI agent
def create_agent():
    """Create and return the language detection agent"""
    deployment = os.getenv("AZURE_DEPLOYMENT")

    # Set Azure environment variables
    os.environ['AZURE_OPENAI_API_KEY'] = os.getenv("AZURE_SUBSCRIPTION_KEY")
    os.environ['OPENAI_API_VERSION'] = os.getenv("AZURE_API_VERSION")
    os.environ['AZURE_OPENAI_ENDPOINT'] = os.getenv("AZURE_ENDPOINT")

    agent = Agent(
        f'azure:{deployment}',
        output_type=LanguageResult,
        system_prompt="""You are a language classifier.
        Analyze the text and determine if it is English or Arabic.
        Provide your confidence level and reasoning."""
    )

    return agent


# Classify a single complaint
async def classify_complaint(agent, text, complaint_id):
    """Classify a single complaint text"""
    print(f"\nAnalyzing: {complaint_id}")
    print(f"Text preview: {text[:100]}...")

    result = await agent.run(f"Classify this text:\n\n{text}")

    print(f"✓ Language: {result.output.language}")
    print(f"  Confidence: {result.output.confidence:.1%}")
    print(f"  Reasoning: {result.output.reasoning}")

    return {
        'Complaint_Number': complaint_id,
        'Language': result.output.language,
        'Confidence': result.output.confidence,
        'Reasoning': result.output.reasoning,
        'Original_Text': text
    }


# Process the entire dataset
async def process_dataset(file_path, output_path):
    """Load dataset, classify all complaints, and save results"""
    print("🤖 Language Detection Agent")
    print("=" * 80)
    print(f"\nLoading dataset from: {file_path}")

    # Load data
    df = pd.read_excel(file_path)
    print(f"Found {len(df)} complaints to analyze\n")

    # Create agent
    agent = create_agent()

    # Process each complaint
    results = []
    for idx, row in df.iterrows():
        complaint_id = row.get('Complaint_Number', f'Row_{idx}')
        text = row.get('Complaint_Text', '')

        result = await classify_complaint(agent, text, complaint_id)
        results.append(result)

    # Save results
    results_df = pd.DataFrame(results)

    # Merge with original data and save as Excel only
    merged_df = df.merge(
        results_df[['Complaint_Number', 'Language', 'Confidence', 'Reasoning']],
        on='Complaint_Number',
        how='left'
    )

    merged_df.to_excel(output_path, index=False)

    # Print summary
    print("\n" + "=" * 80)
    print("\n📊 SUMMARY:")
    print(f"Total analyzed: {len(results_df)}")
    print("\nLanguage distribution:")
    print(results_df['Language'].value_counts())
    print(f"\nAverage confidence: {results_df['Confidence'].mean():.1%}")
    print(f"\n✓ Results saved to: {output_path}")
    print("\n✅ Complete!")


# Main execution
if __name__ == "__main__":
    DATA_PATH = "../Data/ADHA_Customer_Complaints_Sample_v1.xlsx"
    OUTPUT_PATH = "../Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx"

    asyncio.run(process_dataset(DATA_PATH, OUTPUT_PATH))
