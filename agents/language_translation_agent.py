"""
Language Translation Agent for Customer Complaints
- Reads an Excel with language detection results for Description, Case Title, and Resolution Response
- Translates Arabic text to English for each field
- Creates new columns: Description_English, Case_Title_English, Resolution_Response_English
"""

import os
import asyncio
import pandas as pd
from typing import Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIModel
from openai import AsyncAzureOpenAI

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


class TranslationResult(BaseModel):
    """Structured output for translation results"""
    english_text: str = Field(description="The complete translation into English")
    notes: Optional[str] = Field(default=None, description="Optional brief notes about nuances")


def create_agent():
    """Create and return the translation agent using Azure OpenAI"""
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
        result_type=TranslationResult,
        system_prompt="""You are a professional translator to English (en-US).
Translate the provided text into natural English, preserving meaning, tone, and context.
Do not add explanations or commentary. Return only the translation."""
    )
    return agent


async def translate_text(agent: Agent, text: str) -> str:
    """Translate a single text to English using the agent"""
    result = await agent.run(f"Translate this text to English:\n\n{text}")
    return result.data.english_text


async def translate_field(agent: Agent, text: str, language: str, field_name: str, case_number: str) -> str:
    """Translate a single field if it's Arabic, otherwise return original"""
    # Handle empty or missing text
    if pd.isna(text) or not str(text).strip():
        return ""

    text_str = str(text)

    # Check if language is English
    lang_lower = str(language).lower()
    is_english = any(x in lang_lower for x in ['english', 'en', 'eng'])

    if is_english:
        print(f"  {field_name}: Already English, skipping translation")
        return text_str
    else:
        # Translate Arabic text
        try:
            translated = await translate_text(agent, text_str)
            print(f"  {field_name}: Translated ✓")
            return translated
        except Exception as e:
            print(f"  {field_name}: Translation failed - {e}")
            return ""


async def process_translation(input_path: str, output_path: str):
    """Load dataset, translate non-English complaints, and save results"""
    print("Language Translation Agent - Multi-Field Mode")
    print("=" * 80)
    print(f"\nLoading dataset from: {input_path}")

    df = pd.read_excel(input_path)
    print(f"Found {len(df)} rows\n")

    # Check for required columns from language detection output
    required_cols = ['Case Number', 'Description', 'Case Title', 'Resolution Response',
                     'Description_Language', 'Case_Title_Language', 'Resolution_Language']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}. Available: {list(df.columns)}")

    print(f"✓ Found all required columns\n")

    # Create the translation agent
    agent = create_agent()

    # Process each row and create English translations
    description_english = []
    case_title_english = []
    resolution_english = []

    total_translated = 0
    total_skipped = 0

    for idx, row in df.iterrows():
        case_number = row.get('Case Number', f'Row_{idx}')
        print(f"\nProcessing Case {case_number}:")

        # Translate Description
        desc_en = await translate_field(
            agent,
            row.get('Description', ''),
            row.get('Description_Language', ''),
            'Description',
            case_number
        )
        description_english.append(desc_en)

        # Translate Case Title
        title_en = await translate_field(
            agent,
            row.get('Case Title', ''),
            row.get('Case_Title_Language', ''),
            'Case Title',
            case_number
        )
        case_title_english.append(title_en)

        # Translate Resolution Response
        resolution_en = await translate_field(
            agent,
            row.get('Resolution Response', ''),
            row.get('Resolution_Language', ''),
            'Resolution Response',
            case_number
        )
        resolution_english.append(resolution_en)

        # Count translations
        fields_translated = sum([
            'arabic' in str(row.get('Description_Language', '')).lower(),
            'arabic' in str(row.get('Case_Title_Language', '')).lower(),
            'arabic' in str(row.get('Resolution_Language', '')).lower()
        ])
        total_translated += fields_translated
        total_skipped += (3 - fields_translated)

    # Add the new columns
    df['Description_English'] = description_english
    df['Case_Title_English'] = case_title_english
    df['Resolution_Response_English'] = resolution_english

    # Save to new Excel file
    df.to_excel(output_path, index=False)

    # Print summary
    print("\n" + "=" * 80)
    print("\n✅ SUMMARY:")
    print(f"Total cases processed: {len(df)}")
    print(f"Total fields translated: {total_translated}")
    print(f"Total fields skipped (already English): {total_skipped}")
    print(f"\nNew columns created:")
    print("  - Description_English")
    print("  - Case_Title_English")
    print("  - Resolution_Response_English")
    print(f"\n✓ Results saved to: {output_path}")
    print("\nComplete!")


if __name__ == "__main__":
    INPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx"
    OUTPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA-CCS-V1-LanguageTranslationResult.xlsx"

    asyncio.run(process_translation(INPUT_PATH, OUTPUT_PATH))

