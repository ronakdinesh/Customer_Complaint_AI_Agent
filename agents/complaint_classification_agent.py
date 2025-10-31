"""
Customer Complaint Classification Agent
Classifies complaints based on ADHA SOP categories and assigns departments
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


# Define the classification output structure
class ComplaintClassification(BaseModel):
    """Result of complaint classification based on ADHA SOP"""
    category: str = Field(description="Category: Delay, Eligibility, Maintenance, System Issue, Document Issue, Service Quality, or Financial / Loan Disbursement")
    primary_department: str = Field(description="The department responsible for handling this complaint")
    severity: str = Field(description="Severity level: Routine, Complex, or Critical")
    recommended_resolution: str = Field(description="Recommended resolution steps based on ADHA SOP")
    estimated_resolution_time: str = Field(description="Estimated time to resolve: e.g., 7 days, 14 days, 30 days")
    confidence: float = Field(description="Confidence score between 0.0 and 1.0")
    reasoning: str = Field(description="Brief explanation of why this category was chosen")


# Create the AI agent
def create_agent():
    """Create and return the classification agent"""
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
        result_type=ComplaintClassification,
        system_prompt="""You are an ADHA complaint classification expert.

Classify customer complaints into these categories based on ADHA SOP:

1. **Delay** - Delays in grant/loan approval, long processing time, no updates
   Keywords: "delay", "waiting", "no update", "under review", "pending"
   Department: Customer Application Processing Sector

2. **Eligibility** - Eligibility rejection or unclear criteria
   Keywords: "rejected", "not eligible", "criteria", "approval", "qualification"
   Department: Strategy & Policy Sector

3. **Maintenance** - Structural issues, delayed inspection, repair needs
   Keywords: "cracks", "inspection", "repair", "maintenance", "structural"
   Department: Housing Services Sector

4. **System Issue** - Problems with Iskan/TAMM app or system errors
   Keywords: "system", "app", "update failed", "error", "technical", "login"
   Department: IT Department

5. **Document Issue** - Missing or incorrect documentation
   Keywords: "document", "missing", "upload", "rejection message", "paperwork"
   Department: Customer Service Center

6. **Service Quality** - Poor communication or response
   Keywords: "customer service", "no response", "call center", "communication"
   Department: Customer Experience Department

7. **Financial / Loan Disbursement** - Payment delays or exemption issues
   Keywords: "payment", "loan", "disbursement", "exemption", "transfer", "money"
   Department: Housing Benefits & Loan Sector

Severity Guidelines:
- **Routine**: Standard processing issues, no urgent impact
- **Complex**: Multiple departments involved, policy clarification needed
- **Critical**: Urgent impact on customer, media exposure, or safety concerns

Resolution Guidelines (Based on ADHA SOP):

**For Delay complaints:**
- Verify current application status in system
- Check processing timeline against SLA
- Coordinate with Customer Application Processing Sector
- Provide customer with updated timeline
- Estimated time: 7-14 days

**For Eligibility complaints:**
- Review DHP scoring and demographic data
- Verify eligibility criteria application
- Coordinate with Strategy & Policy Sector
- Provide detailed explanation of decision
- Estimated time: 14-21 days

**For Maintenance complaints:**
- Schedule inspection visit
- Coordinate with Housing Services Sector
- Assess structural issues
- Provide repair timeline
- Estimated time: 10-30 days depending on severity

**For System Issue complaints:**
- Create Jira ticket for IT Department
- Verify system logs and error details
- Provide temporary workaround if available
- Track resolution progress
- Estimated time: 3-7 days

**For Document Issue complaints:**
- Identify missing/incorrect documents
- Contact customer with specific requirements
- Customer Service Center to verify submissions
- Re-process application once complete
- Estimated time: 5-10 days

**For Service Quality complaints:**
- Escalate to Customer Experience Department
- Review communication logs
- Provide formal apology and corrective action
- Assign dedicated liaison officer
- Estimated time: 3-7 days

**For Financial / Loan Disbursement complaints:**
- Coordinate with FAB/DOF
- Verify payment processing status
- Check exemption eligibility
- Coordinate with Housing Benefits & Loan Sector
- Estimated time: 7-14 days

Provide specific, actionable resolution steps based on the complaint content."""
    )

    return agent


# Classify a single complaint
async def classify_complaint(agent, text, complaint_id):
    """Classify a single complaint text"""
    print(f"\nClassifying: {complaint_id}")
    print(f"Text preview: {text[:100]}...")

    result = await agent.run(f"Classify this complaint:\n\n{text}")

    print(f"✓ Category: {result.data.category}")
    print(f"  Department: {result.data.primary_department}")
    print(f"  Severity: {result.data.severity}")
    print(f"  Resolution Time: {result.data.estimated_resolution_time}")
    print(f"  Confidence: {result.data.confidence:.1%}")

    return {
        'Complaint_Number': complaint_id,
        'Complaint_Category': result.data.category,
        'Assigned_Department': result.data.primary_department,
        'Severity': result.data.severity,
        'Recommended_Resolution': result.data.recommended_resolution,
        'Estimated_Resolution_Time': result.data.estimated_resolution_time,
        'Classification_Confidence': result.data.confidence,
        'Classification_Reasoning': result.data.reasoning
    }


# Process the entire dataset
async def process_classification(file_path, output_path):
    """Load dataset, classify all complaints, and save results"""
    print("🏢 ADHA Complaint Classification Agent")
    print("=" * 80)
    print(f"\nLoading dataset from: {file_path}")

    # Load data
    df = pd.read_excel(file_path)
    print(f"Found {len(df)} complaints to classify\n")

    # Check for required column
    if 'Description_English' in df.columns:
        text_column = 'Description_English'
        print(f"✓ Using '{text_column}' column for classification\n")
    elif 'English_Text' in df.columns:
        text_column = 'English_Text'
        print(f"✓ Using '{text_column}' column for classification\n")
    else:
        print("⚠️  'Description_English' or 'English_Text' column not found. Using 'Description' instead.")
        text_column = 'Description'

    # Create agent
    agent = create_agent()

    # Process each complaint
    results = []
    for idx, row in df.iterrows():
        # Use Case Number if available
        complaint_id = row.get('Case Number', row.get('Complaint_Number', f'Row_{idx}'))
        text = row.get(text_column, '')

        # Skip empty text
        if pd.isna(text) or not str(text).strip():
            print(f"\nSkipping {complaint_id}: Empty text")
            continue

        result = await classify_complaint(agent, str(text), complaint_id)
        results.append(result)

    # Save results
    results_df = pd.DataFrame(results)

    # Determine the ID column to use for merging
    id_column = 'Case Number' if 'Case Number' in df.columns else 'Complaint_Number'

    # Rename Complaint_Number to match the dataset's ID column
    results_df = results_df.rename(columns={'Complaint_Number': id_column})

    # Merge with original data
    merged_df = df.merge(
        results_df[[id_column, 'Complaint_Category', 'Assigned_Department',
                    'Severity', 'Recommended_Resolution', 'Estimated_Resolution_Time',
                    'Classification_Confidence', 'Classification_Reasoning']],
        on=id_column,
        how='left'
    )

    merged_df.to_excel(output_path, index=False)

    # Print summary
    print("\n" + "=" * 80)
    print("\n📊 CLASSIFICATION SUMMARY:")
    print(f"Total classified: {len(results_df)}")
    print("\nCategory distribution:")
    print(results_df['Complaint_Category'].value_counts())
    print("\nDepartment distribution:")
    print(results_df['Assigned_Department'].value_counts())
    print("\nSeverity distribution:")
    print(results_df['Severity'].value_counts())
    print(f"\nAverage confidence: {results_df['Classification_Confidence'].mean():.1%}")
    print(f"\n✓ Results saved to: {output_path}")
    print("\n✅ Complete!")


# Main execution
if __name__ == "__main__":
    INPUT_PATH = "../Data/ADHA-CCS-V1-LanguageTranslationResult.xlsx"
    OUTPUT_PATH = "../Data/ADHA-CCS-V1-ClassificationResult.xlsx"

    asyncio.run(process_classification(INPUT_PATH, OUTPUT_PATH))
