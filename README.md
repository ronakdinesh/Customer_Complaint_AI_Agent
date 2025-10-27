# Customer Complaint AI Agent

An intelligent complaint processing system that detects language and translates non-English complaints to English using Azure OpenAI.

## Features

- **Language Detection Agent**: Automatically classifies complaints as English or Arabic with confidence scores
- **Language Translation Agent**: Translates non-English complaints to English while preserving original text
- **Excel Processing**: Reads and writes data in Excel format
- **Azure OpenAI Integration**: Uses Azure OpenAI for reliable, enterprise-grade AI processing

## Project Structure

```
Customer_Complaint_AI_Agent/
├── agents/
│   ├── language_detection_agent.py    # Detects complaint language
│   └── language_translation_agent.py   # Translates non-English complaints
├── Data/
│   ├── ADHA_Customer_Complaints_Sample_v1.xlsx              # Input dataset
│   ├── ADHA-CCS-V1-LanguageDetectionResult.xlsx           # Language detection output
│   └── ADHA-CCS-V1-LanguageTranslationResult.xlsx          # Translation output
├── test.ipynb                          # Jupyter notebook for testing
├── requirements.txt                    # Python dependencies
└── README.md                          # This file
```

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/Customer_Complaint_AI_Agent.git
cd Customer_Complaint_AI_Agent
```

2. Create a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file with your Azure OpenAI credentials:
```env
AZURE_SUBSCRIPTION_KEY=your_api_key
AZURE_API_VERSION=2024-02-15-preview
AZURE_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_DEPLOYMENT=your_deployment_name
```

## Usage

### 1. Language Detection

Analyzes complaints and determines their language:

```bash
cd agents
python3 language_detection_agent.py
```

This will:
- Read from `../Data/ADHA_Customer_Complaints_Sample_v1.xlsx`
- Classify each complaint's language
- Save results to `../Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx`

### 2. Translation

Translates non-English complaints to English:

```bash
cd agents
python3 language_translation_agent.py
```

This will:
- Read from `../Data/ADHA-CCS-V1-LanguageDetectionResult.xlsx`
- Check the `Language` column
- Translate non-English `Complaint_Text` to English
- Save results with a new `English_Text` column to `../Data/ADHA-CCS-V1-LanguageTranslationResult.xlsx`

## Output Columns

### Language Detection Result
- `Complaint_Number`: Original complaint identifier
- `Language`: Detected language (English/Arabic)
- `Confidence`: Detection confidence score (0.0 to 1.0)
- `Reasoning`: Explanation of classification
- `Original_Text`: Original complaint text

### Translation Result
- All columns from detection result
- `English_Text`: Translated English text (empty if already English)

## Dependencies

- `pydantic-ai==0.0.14`: AI agent framework
- `pydantic==2.10.3`: Data validation
- `pandas==2.2.3`: Data processing
- `openpyxl==3.1.5`: Excel file handling
- `openai==1.55.3`: Azure OpenAI client
- `python-dotenv==1.0.0`: Environment variable management

## Requirements

- Python 3.10+
- Azure OpenAI account and credentials
- Anaconda/Miniconda (recommended)

## License

MIT License

## Contributing

Contributions welcome! Please open an issue or submit a pull request.

## Support

For issues or questions, please open an issue on GitHub.
