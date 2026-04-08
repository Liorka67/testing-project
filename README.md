# Matrix Manual Testing Development

Transform requirement documents into structured manual test cases using AI-powered generation.

## Overview

Matrix Manual Testing Development is a comprehensive tool that helps QA teams and developers convert requirement documents (PDF, DOCX, TXT, Markdown) into structured test scenarios and detailed test cases. The application uses AI to analyze business processes and generate executable manual test cases with proper traceability.

## Key Features

- **Document Processing**: Support for PDF, DOCX, TXT, and Markdown formats
- **Chapter Extraction**: Intelligent document parsing and chapter organization
- **AI-Powered Generation**: Business-focused test scenario and test case generation
- **Bilingual Support**: Hebrew and English content generation
- **Integration Ready**: Export to Jira, TFS/Azure DevOps, and file formats (JSON, CSV)
- **Quality Validation**: Built-in test case quality scoring and validation
- **Web Interface**: User-friendly Streamlit-based UI

## Quick Start

### Prerequisites

- Python 3.8+
- OpenAI API key (for AI generation)

### Installation

1. Clone the repository
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set your OpenAI API key:
   ```bash
   export OPENAI_API_KEY="your-api-key-here"
   ```

### Running the Application

```bash
streamlit run app/ui/streamlit_app.py
```

The application will open in your browser at `http://localhost:8501`.

## Usage Workflow

1. **Upload Document**: Upload your requirement document (PDF, DOCX, TXT, MD)
2. **Review Chapters**: Edit and organize extracted chapters
3. **Generate Scenarios**: Create business-focused test scenarios
4. **Generate Test Cases**: Convert scenarios into detailed test cases
5. **Export**: Export to external systems or download as files

## Configuration

Edit `config/config.yaml` to customize:
- AI service settings
- Integration configurations (Jira, TFS/Azure DevOps)
- Document processing parameters
- Test generation settings

## Testing

Run the test suite:
```bash
pytest tests/
```

## Documentation

Comprehensive documentation is available in the `docs/` folder:

- **Architecture**: Design decisions and implementation details
- **Development**: Setup guides and development notes
- **Integrations**: External system integration guides
- **Reports**: Status reports and implementation summaries
- **Archive**: Historical development files and fix documentation (`docs/archive/`)

## Project Structure

```
├── app/                    # Main application code
│   ├── core/              # Core models and configuration
│   ├── parsers/           # Document parsing logic
│   ├── generation/        # AI-powered generation
│   ├── storage/           # Data storage and export
│   ├── integrations/      # External system integrations
│   └── ui/                # Streamlit user interface
├── tests/                 # Test suite
├── config/                # Configuration files
├── docs/                  # Documentation
└── requirements.txt       # Python dependencies
```

## Contributing

1. Follow the existing code structure and patterns
2. Add tests for new functionality
3. Update documentation as needed
4. Ensure all tests pass before submitting

## License

[Add your license information here]