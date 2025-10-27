"""
Customer Complaint Classification Agent
Classifies complaints based on ADHA SOP categories and assigns departments
"""

import os
import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent
import asyncio

# Load environment variables
load_dotenv()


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
    deployment = os.getenv("AZURE_DEPLOYMENT")

    # Set Azure environment variables
    os.environ['AZURE_OPENAI_API_KEY'] = os.getenv("AZURE_SUBSCRIPTION_KEY")
    os.environ['OPENAI_API_VERSION'] = os.getenv("AZURE_API_VERSION")
    os.environ['AZURE_OPENAI_ENDPOINT'] = os.getenv("AZURE_ENDPOINT")

    agent = Agent(
        f'azure:{deployment}',
        output_type=ComplaintClassification,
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

    print(f"✓ Category: {result.output.category}")
    print(f"  Department: {result.output.primary_department}")
    print(f"  Severity: {result.output.severity}")
    print(f"  Resolution Time: {result.output.estimated_resolution_time}")
    print(f"  Confidence: {result.output.confidence:.1%}")

    return {
        'Complaint_Number': complaint_id,
        'Complaint_Category': result.output.category,
        'Assigned_Department': result.output.primary_department,
        'Severity': result.output.severity,
        'Recommended_Resolution': result.output.recommended_resolution,
        'Estimated_Resolution_Time': result.output.estimated_resolution_time,
        'Classification_Confidence': result.output.confidence,
        'Classification_Reasoning': result.output.reasoning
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
    if 'English_Text' not in df.columns:
        print("⚠️  'English_Text' column not found. Using 'Complaint_Text' instead.")
        text_column = 'Complaint_Text'
    else:
        text_column = 'English_Text'
        print(f"✓ Using '{text_column}' column for classification\n")

    # Create agent
    agent = create_agent()

    # Process each complaint
    results = []
    for idx, row in df.iterrows():
        complaint_id = row.get('Complaint_Number', f'Row_{idx}')
        text = row.get(text_column, '')

        # Skip empty text
        if pd.isna(text) or not str(text).strip():
            print(f"\nSkipping {complaint_id}: Empty text")
            continue

        result = await classify_complaint(agent, str(text), complaint_id)
        results.append(result)

    # Save results
    results_df = pd.DataFrame(results)

    # Merge with original data
    merged_df = df.merge(
        results_df[['Complaint_Number', 'Complaint_Category', 'Assigned_Department',
                    'Severity', 'Recommended_Resolution', 'Estimated_Resolution_Time',
                    'Classification_Confidence', 'Classification_Reasoning']],
        on='Complaint_Number',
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
