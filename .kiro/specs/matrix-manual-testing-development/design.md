# Design Document: Matrix Manual Testing Development

## Overview

The Matrix Manual Testing Development application is a Python-based local tool that transforms requirement documents into structured manual test cases through an AI-assisted, multi-phase workflow. The system operates entirely locally, providing QA analysts with an intuitive interface to analyze requirements, generate test scenarios, and produce detailed test cases enriched with contextual knowledge about the target system.

### Core Design Principles

1. **MVP-First Approach**: Deliver working functionality quickly with minimal complexity, then iterate based on user feedback
2. **Local-First Architecture**: All processing and storage occurs on the user's machine, ensuring data privacy and eliminating external dependencies except for optional AI service integration
3. **Modular Design**: Clear separation between document processing, AI generation, storage, and UI layers enables independent testing and future extensibility
4. **Workflow-Driven UX**: The interface guides users through a linear, multi-phase process with clear phase transitions and the ability to iterate on previous phases
5. **Structured Storage**: Hierarchical organization of artifacts with versioning support enables traceability and comparison over time
6. **Future-Ready Integration**: Design accommodates future Jira integration without requiring architectural changes

### Technology Stack

- **Language**: Python 3.10+
- **Document Parsing**: PyPDF2 (PDF), python-docx (DOCX), built-in file I/O (TXT/Markdown)
- **AI Integration**: OpenAI API or compatible LLM service (configurable)
- **Storage**: JSON-based file system storage with structured directory hierarchy
- **UI Framework**: 
  - **Primary (MVP)**: Streamlit (simple local web interface, built-in state management, rapid development)
  - **Alternative (MVP)**: CLI with rich text formatting (for terminal-based workflows)
  - **Future**: Flask, FastAPI, or desktop frameworks (post-MVP)
- **Configuration**: YAML-based configuration files
- **Logging**: Python logging module with configurable levels
- **Dependency Management**: Simple constructor-based dependency passing (no DI frameworks in MVP)
- **Testing**: 
  - **MVP**: pytest for unit tests, critical integration tests
  - **Post-MVP**: hypothesis for property-based tests

### MVP Implementation Strategy

The first implementation prioritizes simplicity, maintainability, and rapid delivery:

1. **Streamlit Interface (Preferred for MVP)**: 
   - Simple local web interface accessible via browser
   - Built-in state management eliminates complex session handling
   - Rapid prototyping with minimal boilerplate code
   - Easy to debug and iterate
   - Run with: `streamlit run app/ui/streamlit_app.py`

2. **CLI Alternative (Optional for MVP)**: 
   - Command-line interface with rich text formatting
   - For users who prefer terminal-based workflows
   - Same core modules, different presentation layer
   - Run with: `python app/ui/cli_app.py`

3. **Sequential Workflow Execution**: 
   - Linear progression: Phase 1 → Phase 2 → Phase 3
   - Clear phase indicators and navigation
   - Simple state management without complex orchestration
   - Users complete one phase before moving to the next

4. **Minimal Infrastructure**: 
   - No authentication or multi-user support
   - No complex session management
   - No database—pure file system storage
   - Single-user local execution
   - No web server complexity (Streamlit handles this)

5. **Simple Dependency Passing**:
   - Constructor-based dependency passing
   - No DI frameworks (e.g., no dependency-injector, injector libraries)
   - Explicit instantiation in main application entry point
   - Easy to understand and debug
   - Example: `generator = TestCaseGenerator(ai_connector, knowledge_indexer, template_manager)`

6. **Simple Knowledge Indexing (MVP)**:
   - Scan supported files in knowledge folder
   - Extract text content from each file
   - Store indexed content locally in JSON format
   - Use basic context retrieval: search for relevant snippets by keyword matching
   - No vector embeddings or advanced retrieval in MVP
   - Post-MVP: Add semantic search, embeddings, or RAG

7. **MVP Testing Strategy**:
   - Prioritize unit tests for core functionality
   - Add a few critical integration tests (end-to-end workflow)
   - Property-based tests introduced in later iteration
   - Focus on fast feedback and debugging

8. **Future-Ready Architecture**: 
   - Core modules (document parsing, AI service, storage) remain modular
   - Independent of UI choice
   - Easy migration to Flask, FastAPI, or desktop frameworks later
   - Clear interfaces enable component replacement

## Architecture

### High-Level Architecture (MVP)

The application follows a simplified layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                    User Interface Layer                  │
│              (Streamlit App or CLI)                      │
└─────────────────────────────────────────────────────────┘
                            │
┌─────────────────────────────────────────────────────────┐
│                   Workflow Controller                    │
│         (Phase Management & State Coordination)          │
└─────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
┌───────▼────────┐  ┌──────▼──────┐  ┌────────▼────────┐
│   Document     │  │     Test    │  │    Storage      │
│   Processing   │  │  Generation │  │    Manager      │
│    Module      │  │   Module    │  │                 │
└────────────────┘  └─────────────┘  └─────────────────┘
        │                   │                   │
        │                   │                   │
┌───────▼────────┐  ┌──────▼──────┐  ┌────────▼────────┐
│   Parsers      │  │  AI Service │  │  File System    │
│  (PDF, DOCX,   │  │  Connector  │  │   Operations    │
│   TXT, MD)     │  │             │  │                 │
└────────────────┘  └─────────────┘  └─────────────────┘
```

### Module Responsibilities

#### 1. User Interface Layer (MVP)
- **Streamlit App (Primary)**: 
  - Renders workflow phases using Streamlit widgets
  - Collects user inputs via file uploaders, text inputs, and buttons
  - Displays generated artifacts in expandable sections
  - Shows progress spinners during long operations
  - Displays error messages using st.error()
  - Uses st.session_state for workflow state management
- **CLI App (Alternative)**:
  - Text-based interface with rich formatting
  - Interactive prompts for user input
  - File selection via path input
  - Progress indicators using progress bars
  - Colored output for errors and success messages

#### 2. Workflow Controller
- Manages workflow state transitions (Phase 1 → Phase 2 → Phase 3)
- Coordinates between modules to execute phase operations
- Maintains session state and user progress
- Implements phase validation before allowing progression
- Handles backward navigation and state restoration
- Simple state machine: NOT_STARTED → PHASE_1 → PHASE_2 → PHASE_3 → COMPLETE

#### 3. Document Processing Module
- **Parser Factory**: Selects appropriate parser based on file extension
- **PDF Parser**: Extracts text and structure from PDF documents using PyPDF2
- **DOCX Parser**: Extracts text, headings, and formatting from Word documents using python-docx
- **Text Parser**: Processes plain text and Markdown files using built-in file I/O
- **Chapter Extractor**: Identifies logical sections using heading detection and heuristics
- **Knowledge Indexer (MVP - Simple)**:
  - Scans knowledge folder for supported file types
  - Extracts text content from each file
  - Stores indexed content in JSON format locally
  - Provides basic keyword-based context retrieval
  - No vector embeddings or semantic search in MVP

#### 4. Test Generation Module
- **Template Manager**: Loads and validates prompt templates from text files
- **AI Service Connector**: Interfaces with LLM APIs (OpenAI, local models)
- **Scenario Generator**: Creates test scenario names from chapter content
- **Test Case Generator**: Produces detailed test cases from scenarios
- **Context Builder**: Assembles relevant knowledge context using simple keyword matching
- **Batch Processor**: Manages sequential generation of multiple artifacts (no parallelization in MVP)

#### 5. Storage Manager
- **Output Store**: Manages hierarchical storage structure (project/chapter/scenario)
- **Artifact Repository**: Stores and retrieves generated artifacts with metadata
- **Version Manager**: Handles versioning of regenerated artifacts
- **Export Engine**: Converts stored artifacts to various formats (JSON, CSV, Markdown, Jira-ready)
- **Metadata Tracker**: Maintains creation timestamps, source references, and generation parameters

### Workflow Phases

#### Phase 1: Document Analysis & Chapter Identification
1. User uploads requirement document
2. System parses document and extracts structure
3. System identifies chapters using heading hierarchy and content analysis
4. User reviews, edits, and approves chapter list
5. System stores approved chapters in Output Store

#### Phase 2: Knowledge Integration & Scenario Generation
1. User selects knowledge folder (or uses previously selected)
2. System indexes knowledge folder contents
3. User selects a chapter
4. System generates test scenario names using chapter content + knowledge context
5. User reviews, adds, removes, or modifies scenario names
6. User repeats for additional chapters or proceeds to Phase 3

#### Phase 3: Test Case Generation & Export
1. User selects chapter and scenario names
2. System generates detailed test cases using configurable template
3. System stores test cases with versioning
4. User reviews generated test cases
5. User can regenerate specific test cases if needed
6. User exports test cases in desired format

### Physical Project Structure (MVP)

The application follows a clear directory structure for maintainability and modularity:

```
matrix-manual-testing/
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── workflow_controller.py    # Phase management and state coordination
│   │   ├── models.py                 # Data models (Chapter, TestCase, etc.)
│   │   └── config.py                 # Configuration loading and validation
│   ├── parsers/
│   │   ├── __init__.py
│   │   ├── base_parser.py            # Abstract parser interface
│   │   ├── pdf_parser.py             # PDF document parser
│   │   ├── docx_parser.py            # Word document parser
│   │   ├── text_parser.py            # TXT and Markdown parser
│   │   ├── parser_factory.py         # Parser selection logic
│   │   └── chapter_extractor.py      # Chapter identification logic
│   ├── knowledge/
│   │   ├── __init__.py
│   │   ├── indexer.py                # Knowledge folder scanning and indexing
│   │   └── context_builder.py        # Context retrieval for AI prompts
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── ai_connector.py           # AI service integration
│   │   ├── scenario_generator.py     # Test scenario generation
│   │   ├── test_case_generator.py    # Test case generation
│   │   ├── template_manager.py       # Template loading and rendering
│   │   └── batch_processor.py        # Batch generation coordination
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── output_store.py           # Hierarchical storage management
│   │   ├── artifact_repository.py    # Artifact CRUD operations
│   │   ├── version_manager.py        # Versioning logic
│   │   └── export_engine.py          # Export to various formats
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── streamlit_app.py          # Streamlit interface (MVP primary)
│   │   └── cli_app.py                # CLI interface (MVP alternative)
│   └── utils/
│       ├── __init__.py
│       ├── logger.py                 # Logging configuration
│       └── validators.py             # Input validation utilities
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_parsers.py           # Parser unit tests
│   │   ├── test_knowledge.py         # Knowledge indexing tests
│   │   ├── test_generation.py        # Generation module tests
│   │   ├── test_storage.py           # Storage module tests
│   │   └── test_workflow.py          # Workflow controller tests
│   ├── integration/
│   │   ├── __init__.py
│   │   └── test_end_to_end.py        # Critical end-to-end workflow tests
│   └── fixtures/
│       ├── sample_requirements.pdf
│       ├── sample_requirements.docx
│       ├── sample_requirements.md
│       └── sample_knowledge/
│           ├── system_overview.md
│           └── api_documentation.pdf
├── config/
│   ├── config.yaml                   # Application configuration
│   └── templates/
│       └── test_case_template.txt    # Default test case generation template
├── output_store/                     # Generated artifacts (created at runtime)
│   └── .gitkeep
├── logs/                             # Application logs (created at runtime)
│   └── .gitkeep
├── requirements.txt                  # Python dependencies
├── setup.py                          # Package setup
├── README.md                         # Project documentation
└── .gitignore

```

**Key Design Decisions**:

1. **app/core**: Contains workflow orchestration, data models, and configuration—the heart of the application
2. **app/parsers**: All document parsing logic isolated for easy testing and extension
3. **app/knowledge**: Simple knowledge indexing and context retrieval (MVP uses basic keyword matching)
4. **app/generation**: AI integration and test artifact generation logic
5. **app/storage**: All persistence logic centralized for consistent data management
6. **app/ui**: UI implementations (Streamlit and CLI) kept separate from core logic
7. **tests/unit**: Fast unit tests for individual components
8. **tests/integration**: Critical end-to-end tests for workflow validation
9. **config/**: Configuration and templates externalized for easy customization
10. **output_store/**: Runtime-generated artifacts stored in hierarchical structure

### MVP vs Post-MVP Features

**MVP Scope (First Implementation)**:
- ✅ Streamlit or CLI interface
- ✅ Sequential workflow execution (Phase 1 → 2 → 3)
- ✅ Simple constructor-based dependency passing
- ✅ Basic keyword-based knowledge indexing
- ✅ Local JSON file storage
- ✅ Unit tests + critical integration tests
- ✅ Single-user local execution
- ✅ Basic error handling and logging
- ✅ Export to JSON, CSV, Markdown

**Post-MVP Enhancements**:
- 🔄 Property-based testing with hypothesis
- 🔄 Advanced knowledge retrieval (semantic search, embeddings, RAG)
- 🔄 Parallel/batch AI generation
- 🔄 Flask/FastAPI web interface with authentication
- 🔄 Direct Jira integration
- 🔄 Advanced caching and performance optimization
- 🔄 Multi-project management UI
- 🔄 Collaborative features (multi-user)
- 🔄 Advanced analytics and reporting

## Components and Interfaces

### Dependency Management (MVP)

The MVP uses simple constructor-based dependency passing without DI frameworks:

```python
# Example: Main application entry point (streamlit_app.py or cli_app.py)

def initialize_application():
    """Initialize all components with explicit dependency passing"""
    
    # Load configuration
    config = Config.load_from_file("config/config.yaml")
    
    # Initialize storage
    output_store = OutputStore(config.storage_path)
    
    # Initialize AI service
    ai_connector = AIServiceConnector(config.ai_service)
    
    # Initialize knowledge indexer
    knowledge_indexer = KnowledgeIndexer()
    
    # Initialize template manager
    template_manager = TemplateManager(config.template_path)
    
    # Initialize generators (explicit dependency passing)
    scenario_generator = ScenarioGenerator(
        ai_connector=ai_connector,
        knowledge_indexer=knowledge_indexer
    )
    
    test_case_generator = TestCaseGenerator(
        ai_connector=ai_connector,
        knowledge_indexer=knowledge_indexer,
        template_manager=template_manager
    )
    
    # Initialize document processor
    parser_factory = ParserFactory()
    chapter_extractor = ChapterExtractor()
    
    # Initialize workflow controller
    workflow_controller = WorkflowController(
        parser_factory=parser_factory,
        chapter_extractor=chapter_extractor,
        scenario_generator=scenario_generator,
        test_case_generator=test_case_generator,
        output_store=output_store
    )
    
    return workflow_controller

# Usage in Streamlit app
if __name__ == "__main__":
    controller = initialize_application()
    # Run Streamlit UI with controller
```

**Benefits of this approach**:
- Easy to understand and debug
- No magic or hidden dependencies
- Clear dependency graph
- Simple to test (easy to mock dependencies)
- No additional libraries required

**Post-MVP**: Consider dependency injection frameworks if complexity grows significantly.

### Core Components

#### DocumentParser (Abstract Base Class)
```python
class DocumentParser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """Parse document and return structured content"""
        pass
    
    @abstractmethod
    def extract_chapters(self, parsed_doc: ParsedDocument) -> List[Chapter]:
        """Identify logical chapters from parsed content"""
        pass
```

#### ChapterExtractor
```python
class ChapterExtractor:
    def extract_from_document(
        self, 
        parsed_doc: ParsedDocument,
        min_chapter_length: int = 100
    ) -> List[Chapter]:
        """Extract chapters using heading detection and heuristics"""
        pass
    
    def merge_chapters(
        self, 
        chapters: List[Chapter], 
        indices: List[int]
    ) -> Chapter:
        """Merge multiple chapters into one"""
        pass
    
    def split_chapter(
        self, 
        chapter: Chapter, 
        split_point: int
    ) -> Tuple[Chapter, Chapter]:
        """Split a chapter at specified position"""
        pass
```

#### KnowledgeIndexer
```python
class KnowledgeIndexer:
    """Simple knowledge indexing for MVP - scans files, extracts text, stores locally"""
    
    def index_folder(self, folder_path: str) -> KnowledgeBase:
        """
        Scan folder for supported files and extract text content.
        MVP: Simple text extraction, no embeddings or semantic search.
        """
        pass
    
    def get_relevant_context(
        self, 
        query: str, 
        max_tokens: int = 2000
    ) -> str:
        """
        Retrieve relevant knowledge snippets for query.
        MVP: Basic keyword matching and text snippet extraction.
        Post-MVP: Semantic search, embeddings, or RAG.
        """
        pass
    
    def refresh_index(self) -> None:
        """Re-scan and re-index knowledge folder contents"""
        pass
    
    def save_index(self, output_path: str) -> None:
        """Persist index to JSON file for faster subsequent loads"""
        pass
    
    def load_index(self, index_path: str) -> KnowledgeBase:
        """Load previously saved index from JSON file"""
        pass
```

#### AIServiceConnector
```python
class AIServiceConnector:
    def __init__(self, config: AIConfig):
        """Initialize with API credentials and model settings"""
        pass
    
    def generate_completion(
        self, 
        prompt: str, 
        temperature: float = 0.7,
        max_tokens: int = 2000
    ) -> str:
        """Generate text completion from prompt"""
        pass
    
    def generate_batch(
        self, 
        prompts: List[str]
    ) -> List[str]:
        """Generate multiple completions efficiently"""
        pass
```

#### ScenarioGenerator
```python
class ScenarioGenerator:
    def __init__(
        self, 
        ai_connector: AIServiceConnector,
        knowledge_indexer: KnowledgeIndexer
    ):
        pass
    
    def generate_scenarios(
        self, 
        chapter: Chapter,
        num_scenarios: int = 5
    ) -> List[TestScenario]:
        """Generate test scenario names for chapter"""
        pass
```

#### TestCaseGenerator
```python
class TestCaseGenerator:
    def __init__(
        self,
        ai_connector: AIServiceConnector,
        knowledge_indexer: KnowledgeIndexer,
        template_manager: TemplateManager
    ):
        pass
    
    def generate_test_case(
        self,
        chapter: Chapter,
        scenario: TestScenario
    ) -> TestCase:
        """Generate detailed test case from scenario"""
        pass
    
    def generate_batch(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario]
    ) -> List[TestCase]:
        """Generate multiple test cases with error handling"""
        pass
```

#### TemplateManager
```python
class TemplateManager:
    def load_template(self, template_path: str) -> Template:
        """Load and validate prompt template"""
        pass
    
    def render_template(
        self,
        template: Template,
        variables: Dict[str, str]
    ) -> str:
        """Render template with provided variables"""
        pass
    
    def get_default_template(self) -> Template:
        """Return built-in default template"""
        pass
```

#### OutputStore
```python
class OutputStore:
    def __init__(self, base_path: str):
        """Initialize storage at specified path"""
        pass
    
    def save_chapters(
        self, 
        project_id: str, 
        chapters: List[Chapter]
    ) -> None:
        """Store chapter list for project"""
        pass
    
    def save_scenarios(
        self,
        project_id: str,
        chapter_id: str,
        scenarios: List[TestScenario]
    ) -> None:
        """Store scenarios for chapter"""
        pass
    
    def save_test_case(
        self,
        project_id: str,
        chapter_id: str,
        scenario_id: str,
        test_case: TestCase,
        version: Optional[int] = None
    ) -> str:
        """Store test case with versioning, return artifact ID"""
        pass
    
    def get_test_case_versions(
        self,
        artifact_id: str
    ) -> List[TestCase]:
        """Retrieve all versions of a test case"""
        pass
    
    def export_artifacts(
        self,
        project_id: str,
        format: ExportFormat
    ) -> str:
        """Export all artifacts in specified format"""
        pass
```

#### WorkflowController
```python
class WorkflowController:
    def __init__(
        self,
        doc_processor: DocumentProcessor,
        test_generator: TestGenerator,
        storage: OutputStore
    ):
        pass
    
    def start_phase_1(
        self, 
        document_path: str
    ) -> WorkflowState:
        """Begin document analysis phase"""
        pass
    
    def complete_phase_1(
        self, 
        approved_chapters: List[Chapter]
    ) -> WorkflowState:
        """Finalize chapter identification"""
        pass
    
    def start_phase_2(
        self,
        knowledge_folder: str,
        chapter_id: str
    ) -> WorkflowState:
        """Begin scenario generation for chapter"""
        pass
    
    def complete_phase_2(
        self,
        chapter_id: str,
        approved_scenarios: List[TestScenario]
    ) -> WorkflowState:
        """Finalize scenarios for chapter"""
        pass
    
    def start_phase_3(
        self,
        chapter_id: str,
        scenario_ids: List[str]
    ) -> WorkflowState:
        """Begin test case generation"""
        pass
    
    def get_current_state(self) -> WorkflowState:
        """Retrieve current workflow state"""
        pass
```

### Interface Contracts

#### Parser Interface
All document parsers must implement:
- `parse(file_path: str) -> ParsedDocument`
- `extract_chapters(parsed_doc: ParsedDocument) -> List[Chapter]`

#### AI Service Interface
All AI service connectors must implement:
- `generate_completion(prompt: str, **kwargs) -> str`
- `generate_batch(prompts: List[str]) -> List[str]`

#### Export Interface
All export formatters must implement:
- `format_test_case(test_case: TestCase) -> str`
- `format_batch(test_cases: List[TestCase]) -> str`

## Data Models

### Core Domain Models

#### ParsedDocument
```python
@dataclass
class ParsedDocument:
    """Represents a parsed requirement document"""
    file_path: str
    file_type: str  # 'pdf', 'docx', 'txt', 'md'
    content: str
    structure: List[DocumentSection]
    metadata: Dict[str, Any]
    parsed_at: datetime
```

#### DocumentSection
```python
@dataclass
class DocumentSection:
    """Represents a section within a document"""
    level: int  # Heading level (1-6)
    title: str
    content: str
    start_position: int
    end_position: int
```

#### Chapter
```python
@dataclass
class Chapter:
    """Represents a logical chapter from requirements"""
    id: str  # UUID
    name: str
    description: str
    content: str
    source_document: str
    created_at: datetime
    modified_at: datetime
    metadata: Dict[str, Any]
```

#### TestScenario
```python
@dataclass
class TestScenario:
    """Represents a test scenario name"""
    id: str  # UUID
    chapter_id: str
    name: str
    description: Optional[str]
    created_at: datetime
    metadata: Dict[str, Any]
```

#### TestCase
```python
@dataclass
class TestCase:
    """Represents a detailed manual test case"""
    id: str  # UUID
    chapter_id: str
    scenario_id: str
    title: str
    preconditions: List[str]
    test_steps: List[TestStep]
    expected_results: List[str]
    postconditions: Optional[List[str]]
    priority: Optional[str]  # 'high', 'medium', 'low'
    tags: List[str]
    created_at: datetime
    version: int
    metadata: Dict[str, Any]
```

#### TestStep
```python
@dataclass
class TestStep:
    """Represents a single test step"""
    step_number: int
    action: str
    expected_result: str
    notes: Optional[str]
```

#### KnowledgeBase
```python
@dataclass
class KnowledgeBase:
    """Represents indexed knowledge folder (MVP: simple text-based index)"""
    folder_path: str
    documents: List[KnowledgeDocument]
    indexed_at: datetime
    total_size_bytes: int
    index_version: str  # For future compatibility

#### KnowledgeDocument
```python
@dataclass
class KnowledgeDocument:
    """Represents a document in knowledge folder"""
    file_path: str
    file_type: str
    content: str  # Full text content extracted from document
    summary: Optional[str]  # Optional summary for large documents
    indexed_at: datetime
    keywords: List[str]  # MVP: Simple keyword extraction for basic search
```

#### WorkflowState
```python
@dataclass
class WorkflowState:
    """Represents current workflow state"""
    project_id: str
    current_phase: int  # 1, 2, or 3
    requirement_document: Optional[str]
    knowledge_folder: Optional[str]
    chapters: List[Chapter]
    scenarios: Dict[str, List[TestScenario]]  # chapter_id -> scenarios
    test_cases: Dict[str, List[TestCase]]  # scenario_id -> test_cases
    created_at: datetime
    updated_at: datetime
```

#### AIConfig
```python
@dataclass
class AIConfig:
    """Configuration for AI service"""
    provider: str  # 'openai', 'anthropic', 'local'
    api_key: Optional[str]
    model_name: str
    temperature: float
    max_tokens: int
    timeout_seconds: int
    retry_attempts: int
```

#### Template
```python
@dataclass
class Template:
    """Represents a prompt template"""
    name: str
    content: str
    variables: List[str]  # Required variable names
    version: str
```

#### ExportFormat
```python
class ExportFormat(Enum):
    """Supported export formats"""
    JSON = "json"
    CSV = "csv"
    MARKDOWN = "markdown"
    JIRA_CSV = "jira_csv"
    JIRA_JSON = "jira_json"
```

### Storage Schema

The Output Store uses a hierarchical directory structure:

```
output_store/
├── projects/
│   └── {project_id}/
│       ├── metadata.json
│       ├── chapters/
│       │   ├── chapters.json
│       │   └── {chapter_id}/
│       │       ├── chapter.json
│       │       ├── scenarios.json
│       │       └── test_cases/
│       │           └── {scenario_id}/
│       │               ├── {test_case_id}_v1.json
│       │               ├── {test_case_id}_v2.json
│       │               └── metadata.json
│       └── exports/
│           ├── {timestamp}_export.json
│           ├── {timestamp}_export.csv
│           └── {timestamp}_export.md
└── knowledge_bases/
    └── {knowledge_base_hash}/
        ├── index.json
        └── documents/
            └── {document_hash}.json
```

### Configuration Files

#### config.yaml
```yaml
application:
  name: "Matrix Manual Testing Development"
  version: "1.0.0"
  storage_path: "./output_store"
  log_level: "INFO"

ai_service:
  provider: "openai"
  model: "gpt-4"
  temperature: 0.7
  max_tokens: 2000
  timeout: 60
  retry_attempts: 3

document_processing:
  supported_formats: ["pdf", "docx", "txt", "md"]
  min_chapter_length: 100
  max_chapter_length: 10000

test_generation:
  default_scenarios_per_chapter: 5
  batch_size: 10
  template_path: "./templates/test_case_template.txt"

performance:
  knowledge_folder_max_size_gb: 1
  cache_enabled: true
  parallel_generation: false

security:
  require_consent_for_external_services: true
  log_sanitization: true
```

#### test_case_template.txt (Default Template)
```
You are a QA analyst creating detailed manual test cases.

CHAPTER CONTENT:
{chapter_content}

SCENARIO NAME:
{scenario_name}

RELEVANT SYSTEM KNOWLEDGE:
{context_knowledge}

Generate a detailed manual test case with the following structure:
1. Title: A clear, descriptive title
2. Preconditions: List all prerequisites and setup requirements
3. Test Steps: Numbered steps with specific actions
4. Expected Results: Clear expected outcome for each step
5. Postconditions: Any cleanup or state verification needed

Format the output as JSON with this structure:
{
  "title": "...",
  "preconditions": ["...", "..."],
  "test_steps": [
    {"step_number": 1, "action": "...", "expected_result": "..."},
    ...
  ],
  "postconditions": ["..."]
}
```


## Correctness Properties

A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

### Property 1: Multi-format Document Parsing

For any document in supported formats (PDF, DOCX, TXT, Markdown), the parser should successfully extract content without errors and identify chapter structure based on heading hierarchy.

**Validates: Requirements 1.1, 1.2, 1.7**

### Property 2: Chapter Extraction Completeness

For any parsed document, all extracted chapters should have non-empty names and content that corresponds to the document's logical sections.

**Validates: Requirements 1.3**

### Property 3: Chapter Storage Round-Trip

For any list of chapters, storing them in the Output Store and then retrieving them should return chapters with identical content and metadata.

**Validates: Requirements 1.4, 3.1**

### Property 4: Chapter Editing Operations

For any chapter list, applying editing operations (rename, merge, split, add, remove) should produce the expected modifications while preserving data integrity of unaffected chapters.

**Validates: Requirements 1.6**

### Property 5: Folder Validation

For any folder path, validation should correctly identify whether the folder exists and is accessible, returning appropriate success or error status.

**Validates: Requirements 2.2**

### Property 6: Knowledge Folder Scanning

For any folder containing documents, scanning should identify all files with supported extensions and no files with unsupported extensions.

**Validates: Requirements 2.3**

### Property 7: Knowledge Indexing Completeness

For any folder with documents in supported formats, indexing should create index entries for all documents, and the total count should match the number of supported files in the folder.

**Validates: Requirements 2.4**

### Property 8: Knowledge Index Refresh

For any knowledge folder, after modifying its contents (adding, removing, or changing files) and refreshing the index, the index should accurately reflect the current folder state.

**Validates: Requirements 2.6**

### Property 9: Minimum Scenario Generation

For any chapter, scenario generation should produce at least the configured minimum number of scenarios (default 5).

**Validates: Requirements 3.4**

### Property 10: Scenario Storage and Retrieval

For any generated scenarios, storing them with chapter association and then retrieving by chapter ID should return the same scenarios with correct associations.

**Validates: Requirements 3.5**

### Property 11: Scenario Modification Operations

For any scenario list, applying add, remove, or modify operations should produce the expected changes while maintaining list integrity.

**Validates: Requirements 3.7**

### Property 12: Test Case Generation with Required Structure

For any chapter and scenario, generating a test case should produce output containing all required fields: title, preconditions, test steps, and expected results.

**Validates: Requirements 4.1, 4.4**

### Property 13: Template Variable Substitution

For any template containing variables (chapter_content, scenario_name, context_knowledge) and corresponding input values, rendering the template should produce output with all variables correctly substituted.

**Validates: Requirements 4.3, 8.2, 8.4**

### Property 14: Test Case Storage with Associations

For any generated test case, storing it in the Output Store and then retrieving it should return the same test case with correct chapter_id and scenario_id associations preserved.

**Validates: Requirements 4.5, 5.4**

### Property 15: Batch Generation with Error Resilience

For any list of scenarios where some may cause generation failures, batch processing should continue with remaining scenarios and successfully generate test cases for all non-failing scenarios.

**Validates: Requirements 4.6, 4.7, 10.2**

### Property 16: Hierarchical Storage Structure

For any stored artifacts (chapters, scenarios, test cases), the file paths should follow the hierarchical pattern: project/chapter/scenario, with each artifact stored in its correct location.

**Validates: Requirements 5.1**

### Property 17: Artifact Metadata Completeness

For any stored artifact, its metadata should contain all required fields: unique identifier, timestamp, source chapter reference, and generation parameters.

**Validates: Requirements 5.2, 5.3**

### Property 18: Human-Readable Persistence Format

For any stored artifact, the persisted file should be valid JSON format that can be parsed and read by standard text editors.

**Validates: Requirements 5.5**

### Property 19: Application Restart Persistence

For any artifacts stored in the Output Store, restarting the application and loading the store should retrieve all previously stored artifacts with identical content and metadata.

**Validates: Requirements 5.6, 2.5**

### Property 20: Multi-Format Export

For any test case, exporting it in each supported format (JSON, CSV, Markdown, Jira CSV, Jira JSON) should produce valid output in that format without errors.

**Validates: Requirements 5.7**

### Property 21: Test Case Versioning

For any test case that is regenerated, the system should create a new version with incremented version number while preserving all previous versions, and all versions should be retrievable.

**Validates: Requirements 5.8**

### Property 22: Version Comparison

For any test case with multiple versions, requesting comparison should return both the old and new versions with their complete content.

**Validates: Requirements 5.9**

### Property 23: Workflow Phase Progression

For any workflow state where a phase is completed, the system should allow navigation to the next phase and update the current phase indicator accordingly.

**Validates: Requirements 7.2**

### Property 24: Backward Navigation

For any workflow state in phase 2 or 3, the system should allow navigation back to previous phases without data loss.

**Validates: Requirements 7.3**

### Property 25: Error Message Generation

For any error condition (parsing, generation, file system), the system should generate both a log entry and a user-facing error message with descriptive information.

**Validates: Requirements 7.7, 10.1, 10.6**

### Property 26: Template Loading with Fallback

For any template file path, if loading fails (file not found, invalid syntax), the system should fall back to the default template and log a warning.

**Validates: Requirements 8.1, 8.6**

### Property 27: Template Syntax Validation

For any template string, validation should correctly identify syntax errors (missing variables, invalid placeholders) and return appropriate validation results.

**Validates: Requirements 8.3**

### Property 28: Jira Field Mapping

For any test case exported to Jira-ready formats, the output should map test case fields to standard Jira field names (summary, preconditions, steps, expected results).

**Validates: Requirements 9.1, 9.5, 9.6**

### Property 29: Export Metadata Schema

For any artifact in the Output Store, the schema should include export metadata fields (export_status, external_id, last_exported_at) to support future Jira integration.

**Validates: Requirements 9.4**

### Property 30: Input Validation Before Processing

For any user input (file path, folder path, text input), validation should occur and complete before any processing operations begin.

**Validates: Requirements 10.3**

### Property 31: State Persistence on Error

For any unexpected error that causes termination, the system should persist the current workflow state to disk before exiting, allowing recovery on restart.

**Validates: Requirements 10.4**

### Property 32: Retry Logic for Transient Failures

For any operation that fails with a transient error (network timeout, temporary file lock), the system should retry up to the configured maximum retry count before reporting failure.

**Validates: Requirements 10.5**

### Property 33: Knowledge Cache Efficiency

For any knowledge folder, loading the knowledge base twice in succession should use cached data on the second load, avoiding redundant file system operations.

**Validates: Requirements 11.5**

### Property 34: Local Storage Only

For any data storage operation, the resulting files should be written to the local file system under the configured output_store path, with no network transmission.

**Validates: Requirements 12.1**

### Property 35: Consent-Based External Transmission

For any operation that would transmit data to external services, if user consent is not explicitly granted in configuration, no external network calls should be made.

**Validates: Requirements 12.2**

### Property 36: Output Store File Permissions

For any newly created output store directory or file, the file permissions should be set to restrict access to the current user only (e.g., 0700 for directories, 0600 for files on Unix systems).

**Validates: Requirements 12.5**

### Property 37: Log Sanitization

For any log entry generated during document processing or test generation, the log message should not contain verbatim content from requirement documents or test cases, only references and metadata.

**Validates: Requirements 12.6**

## Error Handling

### Error Categories

The application handles errors across several categories:

1. **Document Parsing Errors**
   - Unsupported file format
   - Corrupted or unreadable files
   - Missing or inaccessible file paths
   - Malformed document structure

2. **Knowledge Folder Errors**
   - Folder does not exist
   - Insufficient permissions
   - Folder size exceeds limits
   - No supported documents found

3. **AI Service Errors**
   - API authentication failure
   - Rate limiting or quota exceeded
   - Network timeout
   - Invalid response format
   - Service unavailable

4. **Storage Errors**
   - Disk space exhausted
   - Permission denied
   - Invalid file paths
   - Corrupted storage structure

5. **Validation Errors**
   - Invalid user input
   - Template syntax errors
   - Configuration errors
   - Schema validation failures

6. **Workflow Errors**
   - Invalid phase transition
   - Missing required data
   - State corruption

### Error Handling Strategies

#### Graceful Degradation
- When AI service is unavailable, inform user and allow manual scenario/test case entry
- When knowledge folder is inaccessible, proceed with generation using only requirement document context
- When export format fails, attempt alternative formats

#### Retry Logic
- Transient network errors: Exponential backoff with configurable max retries (default 3)
- File system locks: Brief retry with linear backoff (default 3 attempts, 1 second apart)
- AI service rate limits: Respect retry-after headers, queue requests

#### Error Recovery
- Auto-save workflow state every 5 minutes and before risky operations
- On crash, offer to restore last saved state on restart
- Maintain transaction log for storage operations to enable rollback

#### User Communication
- Display error messages in plain language with suggested actions
- Provide "Show Details" option for technical error information
- Log all errors with full stack traces for debugging
- Distinguish between user-correctable errors and system errors

#### Logging Strategy
- ERROR level: All exceptions and failures
- WARNING level: Fallback activations, retries, degraded functionality
- INFO level: Phase transitions, generation completions, file operations
- DEBUG level: Detailed operation traces, AI prompts/responses (sanitized)

### Error Message Examples

```python
# Document parsing error
"Unable to parse document 'requirements.pdf'. The file may be corrupted or password-protected. Please verify the file can be opened in a PDF reader."

# Knowledge folder error
"Cannot access knowledge folder '/path/to/folder'. Please check that the folder exists and you have read permissions."

# AI service error
"Test case generation failed due to AI service timeout. The service may be experiencing high load. Click 'Retry' to attempt again or 'Skip' to continue with other scenarios."

# Storage error
"Cannot save test case due to insufficient disk space. Please free up space and try again. Required: 10MB, Available: 2MB"

# Validation error
"Template validation failed: Missing required variable 'chapter_content'. Please check your template file."
```

## Testing Strategy

### MVP Testing Approach

The MVP prioritizes fast feedback and debugging with a pragmatic testing strategy:

**Phase 1 (MVP)**:
- **Unit tests**: Comprehensive coverage of core functionality using pytest
- **Critical integration tests**: A few end-to-end workflow tests to validate the complete system
- **Manual testing**: UI testing via Streamlit interface during development

**Phase 2 (Post-MVP)**:
- **Property-based tests**: Introduce hypothesis for comprehensive input coverage
- **Extended integration tests**: More complex scenarios and edge cases
- **Performance tests**: Validate performance requirements

### Dual Testing Approach (Post-MVP)

Once the MVP is stable, the application will adopt both unit testing and property-based testing for comprehensive coverage:

- **Unit tests**: Verify specific examples, edge cases, error conditions, and integration points between components
- **Property tests**: Verify universal properties across all inputs through randomized testing

These approaches are complementary—unit tests catch concrete bugs and validate specific scenarios, while property tests verify general correctness across a wide input space.

### Unit Testing Strategy (MVP Priority)

**Framework**: Use `pytest` for unit testing

**Coverage Areas**:

1. **Document Parsing** (High Priority)
   - Test each parser with valid sample documents
   - Test error handling for corrupted files
   - Test edge cases: empty documents, very large documents, special characters
   - Test chapter extraction with various heading structures

2. **Knowledge Indexing** (High Priority)
   - Test indexing with various folder structures
   - Test handling of mixed file types
   - Test basic keyword-based context retrieval
   - Test index save/load functionality
   - Test refresh after folder modifications

3. **Test Generation** (High Priority)
   - Test template loading and validation
   - Test variable substitution with various inputs
   - Test AI service connector with mocked responses
   - Test batch processing with partial failures
   - Test generation with and without knowledge context

4. **Storage Operations** (High Priority)
   - Test hierarchical directory creation
   - Test metadata persistence
   - Test versioning logic
   - Test export to each format
   - Test state persistence and recovery

5. **Workflow Management** (Medium Priority)
   - Test phase transitions
   - Test backward navigation
   - Test state validation
   - Test error recovery

6. **Error Handling** (Medium Priority)
   - Test each error category with specific error conditions
   - Test retry logic with simulated transient failures
   - Test fallback mechanisms
   - Test error message generation

7. **Configuration** (Low Priority)
   - Test loading valid and invalid config files
   - Test default value fallbacks
   - Test configuration validation

### Integration Testing (MVP - Critical Tests Only)

**Test Scenarios**:

1. **End-to-End Workflow** (Critical - Must Have)
   - Upload requirement document → identify chapters → generate scenarios → generate test cases → export
   - Verify all artifacts are correctly stored and associated
   - Verify workflow state is maintained throughout

2. **Knowledge Integration** (Important)
   - Select knowledge folder → generate scenarios with context → verify context is used
   - Modify knowledge folder → refresh → verify updated context

3. **Error Recovery** (Nice to Have - Post-MVP)
   - Simulate crash during generation → restart → verify state recovery
   - Simulate AI service failure → verify fallback and retry

4. **Multi-Session Persistence** (Important)
   - Complete workflow → close application → reopen → verify all data is loaded

### Property-Based Testing (Post-MVP)

**Framework**: Use `hypothesis` library for Python property-based testing

**Configuration**:
- Minimum 100 iterations per property test (due to randomization)
- Each property test must reference its design document property using a comment tag
- Tag format: `# Feature: matrix-manual-testing-development, Property {number}: {property_text}`

**Example Property Test**:
```python
from hypothesis import given, strategies as st
import hypothesis

@given(
    chapters=st.lists(
        st.builds(Chapter, 
            id=st.uuids(),
            name=st.text(min_size=1, max_size=100),
            content=st.text(min_size=10, max_size=5000)
        ),
        min_size=1,
        max_size=20
    )
)
@hypothesis.settings(max_examples=100)
def test_chapter_storage_round_trip(chapters):
    """
    Feature: matrix-manual-testing-development, Property 3: Chapter Storage Round-Trip
    For any list of chapters, storing them in the Output Store and then retrieving 
    them should return chapters with identical content and metadata.
    """
    store = OutputStore("./test_output")
    project_id = "test_project"
    
    # Store chapters
    store.save_chapters(project_id, chapters)
    
    # Retrieve chapters
    retrieved = store.get_chapters(project_id)
    
    # Verify round-trip
    assert len(retrieved) == len(chapters)
    for original, retrieved_chapter in zip(chapters, retrieved):
        assert original.id == retrieved_chapter.id
        assert original.name == retrieved_chapter.name
        assert original.content == retrieved_chapter.content
```

### Performance Testing (Post-MVP)

**Test Cases**:

1. Large document processing (100+ pages) - target: < 60 seconds for chapter identification
2. Scenario generation - target: < 30 seconds per chapter
3. Batch test case generation - target: 10+ scenarios per minute
4. Knowledge folder indexing (1GB) - target: < 5 minutes initial indexing
5. Cache effectiveness - target: 90%+ cache hit rate on repeated loads

### Security Testing (Post-MVP)

**Test Cases**:

1. Verify no external network calls without consent configuration
2. Verify file permissions on created directories and files
3. Verify log sanitization - no document content in logs
4. Verify local-only storage - no cloud uploads

### Test Data

**Fixtures**:
- Sample requirement documents in each supported format (PDF, DOCX, TXT, MD)
- Sample knowledge folders with various document types and sizes
- Mock AI service responses for consistent testing
- Sample templates with various variable configurations

**Generators** (Post-MVP):
- Random document structure generator for property tests
- Random chapter/scenario/test case generators
- Random file system structure generator

### Continuous Testing (Post-MVP)

- Run unit tests on every commit
- Run property tests nightly (due to longer execution time)
- Run integration tests before releases
- Run performance tests weekly
- Monitor test coverage (target: 80%+ line coverage)

