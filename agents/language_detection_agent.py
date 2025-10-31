"""
Simple Language Detection Agent for Customer Complaints
Classifies complaints as English or Arabic using Azure OpenAI
"""

import os
import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from openai import AsyncAzureOpenAI
import asyncio

# Load environment variables
load_dotenv()


# Custom Azure OpenAI client wrapper to fix parallel_tool_calls compatibility
class AzureOpenAIClientWrapper:
    """Wrapper that removes parallel_tool_calls parameter from Azure OpenAI calls"""

    def __init__(self, client: AsyncAzureOpenAI):
        self._client = client
        self.chat = self.ChatWrapper(client.chat)

    class ChatWrapper:
        def __init__(self, chat_client):
            self._chat = chat_client
            self.completions = self.CompletionsWrapper(chat_client.completions)

        class CompletionsWrapper:
            def __init__(self, completions_client):
                self._completions = completions_client

            async def create(self, **kwargs):
                # Remove parallel_tool_calls if present
                if 'parallel_tool_calls' in kwargs:
                    del kwargs['parallel_tool_calls']
                return await self._completions.create(**kwargs)

    def __getattr__(self, name):
        return getattr(self._client, name)


# Define the output structure for multi-field language detection
class FieldLanguageResult(BaseModel):
    """Result of language classification for a single field"""
    language: str = Field(description="Either 'English' or 'Arabic'")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")

class MultiFieldLanguageResult(BaseModel):
    """Result of language classification for multiple fields"""
    description_language: str = Field(description="Language of Description field")
    description_confidence: float = Field(description="Confidence for Description")
    case_title_language: str = Field(description="Language of Case Title field")
    case_title_confidence: float = Field(description="Confidence for Case Title")
    resolution_language: str = Field(description="Language of Resolution Response field")
    resolution_confidence: float = Field(description="Confidence for Resolution Response")


# Initialize Azure OpenAI client
def create_azure_client():
    """Create and return Azure OpenAI client"""
    return AsyncAzureOpenAI(
        api_key=os.getenv("AZURE_SUBSCRIPTION_KEY"),
        api_version=os.getenv("AZURE_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )


# Create the AI agent for multi-field detection
def create_agent():
    """Create and return the language detection agent"""
    # Create Azure OpenAI client
    base_client = AsyncAzureOpenAI(
        api_key=os.getenv("AZURE_SUBSCRIPTION_KEY"),
        api_version=os.getenv("AZURE_API_VERSION"),
        azure_endpoint=os.getenv("AZURE_ENDPOINT")
    )

    # Wrap client to remove parallel_tool_calls parameter
    client = AzureOpenAIClientWrapper(base_client)

    deployment = os.getenv("AZURE_DEPLOYMENT")

    # Create OpenAI model with wrapped Azure client
    model = OpenAIModel(deployment, openai_client=client)

    agent = Agent(
        model,
        result_type=MultiFieldLanguageResult,
        system_prompt="""You are a language classifier for customer complaint data.
        You will receive three text fields: Description, Case Title, and Resolution Response.
        For each field, determine if it is English or Arabic and provide a confidence score.
        Analyze each field independently."""
    )

    return agent


# Classify multiple fields in a complaint
async def classify_complaint(agent, description, case_title, resolution, case_number):
    """Classify language for multiple fields in a complaint"""
    print(f"\nAnalyzing Case: {case_number}")

    # Handle empty/null values
    description = str(description) if pd.notna(description) else ""
    case_title = str(case_title) if pd.notna(case_title) else ""
    resolution = str(resolution) if pd.notna(resolution) else ""

    # Show previews
    if description:
        print(f"  Description preview: {description[:50]}...")
    if case_title:
        print(f"  Case Title: {case_title[:50]}...")
    if resolution:
        print(f"  Resolution preview: {resolution[:50]}...")

    prompt = f"""Classify the language of these three fields:

Description: {description}

Case Title: {case_title}

Resolution Response: {resolution}"""

    result = await agent.run(prompt)

    print(f"✓ Description: {result.data.description_language} ({result.data.description_confidence:.1%})")
    print(f"✓ Case Title: {result.data.case_title_language} ({result.data.case_title_confidence:.1%})")
    print(f"✓ Resolution: {result.data.resolution_language} ({result.data.resolution_confidence:.1%})")

    return {
        'Case_Number': case_number,
        'Description_Language': result.data.description_language,
        'Description_Confidence': result.data.description_confidence,
        'Case_Title_Language': result.data.case_title_language,
        'Case_Title_Confidence': result.data.case_title_confidence,
        'Resolution_Language': result.data.resolution_language,
        'Resolution_Confidence': result.data.resolution_confidence
    }


# Process the entire dataset
async def process_dataset(file_path, output_path):
    """Load dataset, classify all complaints, and save results"""
    print("Language Detection Agent - Multi-Field Mode")
    print("=" * 80)
    print(f"\nLoading dataset from: {file_path}")

    # Load data
    df = pd.read_excel(file_path)
    print(f"Found {len(df)} complaints to analyze\n")

    # Verify required columns exist
    required_cols = ['Case Number', 'Description', 'Case Title', 'Resolution Response']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}. Available: {list(df.columns)}")

    print(f"✓ Found required columns: {required_cols}\n")

    # Create agent
    agent = create_agent()

    # Prepare enriched dataframe preserving all original columns
    enriched_rows = []
    for idx, row in df.iterrows():
        case_number = row.get('Case Number', f'Row_{idx}')
        description = row.get('Description', '')
        case_title = row.get('Case Title', '')
        resolution = row.get('Resolution Response', '')

        result = await classify_complaint(agent, description, case_title, resolution, case_number)

        # Build a merged row from the original with detection outputs
        merged_row = row.to_dict()
        merged_row.update(result)
        enriched_rows.append(merged_row)

    # Convert back to DataFrame and save to Excel for downstream agents
    enriched_df = pd.DataFrame(enriched_rows)

    # Ensure consistent column ordering
    priority_cols = ['Case Number', 'Case Title', 'Description', 'Resolution Response',
                     'Description_Language', 'Description_Confidence',
                     'Case_Title_Language', 'Case_Title_Confidence',
                     'Resolution_Language', 'Resolution_Confidence']
    front_cols = [c for c in priority_cols if c in enriched_df.columns]
    other_cols = [c for c in enriched_df.columns if c not in front_cols]
    enriched_df = enriched_df[front_cols + other_cols]

    enriched_df.to_excel(output_path, index=False)

    # Print summary
    print("\n" + "=" * 80)
    print("\n📊 SUMMARY:")
    print(f"Total analyzed: {len(enriched_df)}")
    print("\nLanguage distribution by field:")
    print("\nDescription:")
    print(enriched_df['Description_Language'].value_counts())
    print(f"Average confidence: {enriched_df['Description_Confidence'].mean():.1%}")
    print("\nCase Title:")
    print(enriched_df['Case_Title_Language'].value_counts())
    print(f"Average confidence: {enriched_df['Case_Title_Confidence'].mean():.1%}")
    print("\nResolution Response:")
    print(enriched_df['Resolution_Language'].value_counts())
    print(f"Average confidence: {enriched_df['Resolution_Confidence'].mean():.1%}")
    print(f"\n✓ Results saved to: {output_path}")
    print("\nComplete!")


# Main execution
if __name__ == "__main__":
    INPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA_Complaints.xlsx"
    OUTPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx"

    asyncio.run(process_dataset(INPUT_PATH, OUTPUT_PATH))
