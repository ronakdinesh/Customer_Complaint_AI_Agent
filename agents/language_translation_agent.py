"""
Language Translation Agent for Customer Complaints
- Reads an Excel with 'Language' and 'Complaint_Text' columns
- If Language != English, translates 'Complaint_Text' to English
- Saves translation into a new 'English_Text' column
"""

import os
import asyncio
import pandas as pd
from typing import Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent

load_dotenv()


class TranslationResult(BaseModel):
    """Structured output for translation results"""
    english_text: str = Field(description="The complete translation into English")
    notes: Optional[str] = Field(default=None, description="Optional brief notes about nuances")


def create_agent():
    """Create and return the translation agent using Azure OpenAI"""
    deployment = os.getenv("AZURE_DEPLOYMENT")

    # Set Azure environment variables
    os.environ["AZURE_OPENAI_API_KEY"] = os.getenv("AZURE_SUBSCRIPTION_KEY") or ""
    os.environ["OPENAI_API_VERSION"] = os.getenv("AZURE_API_VERSION") or ""
    os.environ["AZURE_OPENAI_ENDPOINT"] = os.getenv("AZURE_ENDPOINT") or ""

    agent = Agent(
        f'azure:{deployment}',
        output_type=TranslationResult,
        system_prompt="""You are a professional translator to English (en-US).
Translate the provided text into natural English, preserving meaning, tone, and context.
Do not add explanations or commentary. Return only the translation."""
    )
    return agent


async def translate_text(agent: Agent, text: str) -> str:
    """Translate a single text to English using the agent"""
    result = await agent.run(f"Translate this text to English:\n\n{text}")
    return result.output.english_text


async def process_translation(input_path: str, output_path: str):
    """Load dataset, translate non-English complaints, and save results"""
    print("Language Translation Agent")
    print("=" * 80)
    print(f"\nLoading dataset from: {input_path}")

    df = pd.read_excel(input_path)
    print(f"Found {len(df)} rows\n")

    # Check for required columns
    if 'Language' not in df.columns:
        raise ValueError(f"'Language' column not found. Available columns: {list(df.columns)}")
    if 'Complaint_Text' not in df.columns:
        raise ValueError(f"'Complaint_Text' column not found. Available columns: {list(df.columns)}")

    print(f"✓ Found 'Language' and 'Complaint_Text' columns\n")

    # Create the translation agent
    agent = create_agent()

    # Process each row
    english_texts = []
    translated_count = 0
    skipped_count = 0

    for idx, row in df.iterrows():
        lang = str(row.get('Language', '')).strip()
        text = row.get('Complaint_Text', '')
        
        # Handle empty or missing text
        if pd.isna(text) or not str(text).strip():
            english_texts.append("")
            continue

        # Check if language is English
        lang_lower = lang.lower()
        is_english = any(x in lang_lower for x in ['english', 'en', 'eng'])
        
        if is_english:
            # For English text, keep the original
            english_texts.append(str(text))
            skipped_count += 1
            print(f"Row {idx+1}: Language={lang} → Skipped (already English)")
        else:
            # Translate non-English text
            try:
                translated = await translate_text(agent, str(text))
                english_texts.append(translated)
                translated_count += 1
                print(f"Row {idx+1}: Language={lang} → Translated ✓")
            except Exception as e:
                print(f"Row {idx+1}: Translation failed: {e}")
                # On error, keep original text or empty string
                english_texts.append("")

    # Add the new column
    df['English_Text'] = english_texts

    # Save to new Excel file
    df.to_excel(output_path, index=False)

    # Print summary
    print("\n" + "=" * 80)
    print("\n✅ SUMMARY:")
    print(f"Total rows: {len(df)}")
    print(f"Translated (non-English): {translated_count}")
    print(f"Skipped (already English): {skipped_count}")
    print(f"\n✓ Results saved to: {output_path}")
    print("\nComplete!")


if __name__ == "__main__":
    INPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx"
    OUTPUT_PATH = "/Users/ronak/Documents/Coding Projects/ADHA/Customer_complaint_agent/Data/ADHA-CCS-V1-LanguageTranslationResult.xlsx"

    asyncio.run(process_translation(INPUT_PATH, OUTPUT_PATH))

