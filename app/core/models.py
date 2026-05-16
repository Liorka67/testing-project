"""Core data models for the application"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
import json
import uuid


class ExportFormat(Enum):
    """Supported export formats"""
    JSON = "json"
    CSV = "csv"


@dataclass
class SystemModel:
    """Represents the extracted system model from chapter content"""
    actors: List[str] = field(default_factory=list)
    entities: List[str] = field(default_factory=list)
    user_actions: List[str] = field(default_factory=list)
    system_actions: List[str] = field(default_factory=list)
    system_states: List[str] = field(default_factory=list)
    state_transitions: List[str] = field(default_factory=list)
    validations: List[str] = field(default_factory=list)
    business_rules: List[str] = field(default_factory=list)
    data_structures: List[str] = field(default_factory=list)
    error_conditions: List[str] = field(default_factory=list)
    data_constraints: List[str] = field(default_factory=list)


@dataclass
class Risk:
    """Represents an identified risk in the system"""
    risk_type: str  # Happy Flow, Alternative Flow, Negative Flow, etc.
    affected_entity: str  # What component/entity is affected
    probable_failure: str  # What could go wrong
    impact_level: float  # 1-5 scale
    likelihood_level: float  # 1-5 scale
    risk_score: float = field(init=False)  # Calculated: impact × likelihood
    
    def __post_init__(self):
        self.risk_score = self.impact_level * self.likelihood_level


@dataclass
class RiskMap:
    """Collection of identified risks organized by category"""
    happy_flow_risks: List[Risk] = field(default_factory=list)
    alternative_flow_risks: List[Risk] = field(default_factory=list)
    negative_flow_risks: List[Risk] = field(default_factory=list)
    validation_risks: List[Risk] = field(default_factory=list)
    boundary_condition_risks: List[Risk] = field(default_factory=list)
    edge_case_risks: List[Risk] = field(default_factory=list)
    state_transition_risks: List[Risk] = field(default_factory=list)
    partial_data_risks: List[Risk] = field(default_factory=list)
    concurrency_risks: List[Risk] = field(default_factory=list)
    integration_risks: List[Risk] = field(default_factory=list)
    ui_consistency_risks: List[Risk] = field(default_factory=list)
    authorization_risks: List[Risk] = field(default_factory=list)
    business_rule_risks: List[Risk] = field(default_factory=list)
    
    def get_all_risks(self) -> List[Risk]:
        """Get all risks from all categories"""
        all_risks = []
        for category_risks in [
            self.happy_flow_risks, self.alternative_flow_risks, self.negative_flow_risks,
            self.validation_risks, self.boundary_condition_risks, self.edge_case_risks,
            self.state_transition_risks, self.partial_data_risks, self.concurrency_risks,
            self.integration_risks, self.ui_consistency_risks, self.authorization_risks,
            self.business_rule_risks
        ]:
            all_risks.extend(category_risks)
        return all_risks


@dataclass
class DocumentSection:
    """Represents a section within a document"""
    level: int  # Heading level (1-6)
    title: str
    content: str
    start_position: int
    end_position: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DocumentSection':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class ParsedDocument:
    """Represents a parsed requirement document"""
    file_path: str
    file_type: str  # 'pdf', 'docx', 'txt', 'md'
    content: str
    structure: List[DocumentSection]
    document_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    metadata: Dict[str, Any] = field(default_factory=dict)
    parsed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    images: List[str] = field(default_factory=list)  # Base64-encoded image strings
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'file_path': self.file_path,
            'file_type': self.file_type,
            'content': self.content,
            'structure': [s.to_dict() for s in self.structure],
            'document_id': self.document_id,
            'metadata': self.metadata,
            'parsed_at': self.parsed_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ParsedDocument':
        """Create from dictionary"""
        structure = [DocumentSection.from_dict(s) for s in data.get('structure', [])]
        return cls(
            file_path=data['file_path'],
            file_type=data['file_type'],
            content=data['content'],
            structure=structure,
            metadata=data.get('metadata', {}),
            parsed_at=data.get('parsed_at', datetime.now().isoformat())
        )
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'ParsedDocument':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


@dataclass
class FlowNode:
    """Represents a classified node from flow extraction"""
    node_id: str
    node_text: str
    node_type: str  # start, action, decision, end
    classification: str  # business_actor_action, business_decision, business_outcome, technical_supporting_step, generic_noise
    confidence: float  # 0.0 to 1.0
    description: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'FlowNode':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class Chapter:
    """Represents a logical chapter from requirements"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    content: str = ""
    source_document: str = ""
    source_document_id: str = ""  # Document ID for traceability and isolation
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    modified_at: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Chapter':
        """Create from dictionary"""
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'Chapter':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


@dataclass
class TestScenario:
    """Represents a test scenario name with source traceability and risk-based prioritization"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    chapter_id: str = ""
    source_document_id: str = ""  # Document ID for traceability and isolation
    name: str = ""
    description: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Source traceability fields
    source_nodes: List[str] = field(default_factory=list)  # Node IDs/names from source flow
    source_transitions: List[str] = field(default_factory=list)  # Transition IDs/labels from source
    flow_type: Optional[str] = None  # 'happy', 'alternate', 'exception', 'rejection', 'recovery'
    is_end_to_end: bool = False  # True if E2E scenario

    # Risk-based prioritization fields
    priority: str = "Medium"  # High, Medium, Low
    risk_score: float = 0.0  # 1-25 (impact_score × likelihood_score)
    impact_score: float = 0.0  # 1-5
    likelihood_score: float = 0.0  # 1-5
    rationale: str = ""  # Explanation for the risk assessment

    # Scenario categorization for senior QA level testing
    category: str = "FUNCTIONAL"  # FUNCTIONAL, NEGATIVE, EDGE_CASE, BUSINESS_RULE, INTEGRATION
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestScenario':
        """Create from dictionary"""
        return cls(**data)
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TestScenario':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))
    
    def get_priority_stars(self) -> str:
        """Get visual priority representation using stars"""
        priority_upper = (self.priority or "").upper()
        if priority_upper == "HIGH":
            return "★★★★★"
        elif priority_upper == "MEDIUM":
            return "★★★"
        else:  # LOW or any other value
            return "★"

    def calculate_priority_from_risk_score(self) -> str:
        """Calculate priority based on risk score"""
        if self.risk_score >= 16:
            return "High"
        elif self.risk_score >= 9:
            return "Medium"
        else:
            return "Low"


@dataclass
class TestStep:
    """Represents a single test step"""
    step_number: int
    action: str
    expected_result: str
    notes: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestStep':
        """Create from dictionary with fallback for missing step_number"""
        # DEBUG: Log what we're getting
        if not isinstance(data, dict):
            raise TypeError(f"Expected dict, got {type(data)}: {data}")

        # CRITICAL FIX: Handle missing step_number with fallback
        step_number = data.get('step_number')
        if step_number is None:
            # Try to infer from context or use placeholder
            # This handles cases where step_number wasn't in the JSON
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Missing step_number in TestStep data. Keys: {list(data.keys())}")
            # Use a default value - this will be overridden later if needed
            step_number = 0

        return cls(
            step_number=step_number,
            action=data.get('action', ''),
            expected_result=data.get('expected', data.get('expected_result', '')),
            notes=data.get('notes')
        )


@dataclass
class TestCase:
    """Represents a detailed manual test case with source traceability"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    chapter_id: str = ""
    scenario_id: str = ""
    source_document_id: str = ""  # Document ID for traceability and isolation
    title: str = ""
    description: str = ""  # One sentence explaining what this test validates
    preconditions: List[str] = field(default_factory=list)
    test_steps: List[TestStep] = field(default_factory=list)
    expected_results: List[str] = field(default_factory=list)
    postconditions: Optional[List[str]] = None
    priority: Optional[str] = None  # 'high', 'medium', 'low'
    tags: List[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    version: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)
    # Source traceability fields
    source_nodes: List[str] = field(default_factory=list)  # Node IDs/names from source flow
    source_transitions: List[str] = field(default_factory=list)  # Transition IDs/labels from source
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'id': self.id,
            'chapter_id': self.chapter_id,
            'scenario_id': self.scenario_id,
            'source_document_id': self.source_document_id,
            'title': self.title,
            'description': self.description,
            'preconditions': self.preconditions,
            'test_steps': [step.to_dict() for step in self.test_steps],
            'expected_results': self.expected_results,
            'postconditions': self.postconditions,
            'priority': self.priority,
            'tags': self.tags,
            'created_at': self.created_at,
            'version': self.version,
            'metadata': self.metadata,
            'source_nodes': self.source_nodes,
            'source_transitions': self.source_transitions
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TestCase':
        """Create from dictionary with comprehensive error handling"""
        import logging
        logger = logging.getLogger(__name__)

        try:
            # Parse test steps with error handling
            test_steps = []
            steps_data = data.get('test_steps', [])

            for i, step in enumerate(steps_data):
                try:
                    parsed_step = TestStep.from_dict(step)
                    # CRITICAL: Ensure step_number is sequential
                    if parsed_step.step_number <= 0:
                        parsed_step.step_number = i + 1
                        logger.warning(f"Fixed invalid step_number {step.get('step_number')} to {i + 1}")
                    test_steps.append(parsed_step)
                except Exception as e:
                    logger.error(f"Failed to parse step {i}: {e}. Step data: {step}")
                    import traceback
                    traceback.print_exc()
                    raise ValueError(f"Failed to parse test step {i}: {e}") from e

            return cls(
                id=data.get('id', str(uuid.uuid4())),
                chapter_id=data.get('chapter_id', ''),
                scenario_id=data.get('scenario_id', ''),
                source_document_id=data.get('source_document_id', ''),
                title=data.get('title', ''),
                preconditions=data.get('preconditions', []),
                test_steps=test_steps,
                expected_results=data.get('expected_results', []),
                postconditions=data.get('postconditions'),
                priority=data.get('priority'),
                tags=data.get('tags', []),
                created_at=data.get('created_at', datetime.now().isoformat()),
                version=data.get('version', 1),
                metadata=data.get('metadata', {}),
                source_nodes=data.get('source_nodes', []),
                source_transitions=data.get('source_transitions', [])
            )
        except Exception as e:
            import traceback
            logger.error(f"CRITICAL: Failed to create TestCase from dict: {e}")
            logger.error(f"TestCase data keys: {list(data.keys()) if isinstance(data, dict) else 'NOT A DICT'}")
            traceback.print_exc()
            raise
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'TestCase':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


@dataclass
class KnowledgeDocument:
    """Represents a document in knowledge folder"""
    file_path: str
    file_type: str
    content: str
    summary: Optional[str] = None
    indexed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    keywords: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeDocument':
        """Create from dictionary"""
        return cls(**data)


@dataclass
class KnowledgeBase:
    """Represents indexed knowledge folder"""
    folder_path: str
    documents: List[KnowledgeDocument] = field(default_factory=list)
    indexed_at: str = field(default_factory=lambda: datetime.now().isoformat())
    total_size_bytes: int = 0
    index_version: str = "1.0"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'folder_path': self.folder_path,
            'documents': [doc.to_dict() for doc in self.documents],
            'indexed_at': self.indexed_at,
            'total_size_bytes': self.total_size_bytes,
            'index_version': self.index_version
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'KnowledgeBase':
        """Create from dictionary"""
        documents = [KnowledgeDocument.from_dict(doc) for doc in data.get('documents', [])]
        return cls(
            folder_path=data['folder_path'],
            documents=documents,
            indexed_at=data.get('indexed_at', datetime.now().isoformat()),
            total_size_bytes=data.get('total_size_bytes', 0),
            index_version=data.get('index_version', '1.0')
        )
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'KnowledgeBase':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))


@dataclass
class WorkflowState:
    """Represents current workflow state"""
    project_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    current_phase: int = 1  # 1, 2, or 3
    requirement_document: Optional[str] = None
    knowledge_folder: Optional[str] = None
    chapters: List[Chapter] = field(default_factory=list)
    scenarios: Dict[str, List[TestScenario]] = field(default_factory=dict)  # chapter_id -> scenarios
    test_cases: Dict[str, List[TestCase]] = field(default_factory=dict)  # scenario_id -> test_cases
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'project_id': self.project_id,
            'current_phase': self.current_phase,
            'requirement_document': self.requirement_document,
            'knowledge_folder': self.knowledge_folder,
            'chapters': [ch.to_dict() for ch in self.chapters],
            'scenarios': {
                ch_id: [sc.to_dict() for sc in scenarios]
                for ch_id, scenarios in self.scenarios.items()
            },
            'test_cases': {
                sc_id: [tc.to_dict() for tc in test_cases]
                for sc_id, test_cases in self.test_cases.items()
            },
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'WorkflowState':
        """Create from dictionary"""
        chapters = [Chapter.from_dict(ch) for ch in data.get('chapters', [])]
        scenarios = {
            ch_id: [TestScenario.from_dict(sc) for sc in sc_list]
            for ch_id, sc_list in data.get('scenarios', {}).items()
        }
        test_cases = {
            sc_id: [TestCase.from_dict(tc) for tc in tc_list]
            for sc_id, tc_list in data.get('test_cases', {}).items()
        }
        return cls(
            project_id=data.get('project_id', str(uuid.uuid4())),
            current_phase=data.get('current_phase', 1),
            requirement_document=data.get('requirement_document'),
            knowledge_folder=data.get('knowledge_folder'),
            chapters=chapters,
            scenarios=scenarios,
            test_cases=test_cases,
            created_at=data.get('created_at', datetime.now().isoformat()),
            updated_at=data.get('updated_at', datetime.now().isoformat())
        )
    
    def to_json(self) -> str:
        """Convert to JSON string"""
        return json.dumps(self.to_dict(), indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'WorkflowState':
        """Create from JSON string"""
        return cls.from_dict(json.loads(json_str))
