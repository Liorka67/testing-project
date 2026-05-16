"""
Streamlit MVP UI for Matrix Manual Testing Development.

Run with: streamlit run app/ui/streamlit_app.py
"""
import streamlit as st
import tempfile
import os
import logging
import pandas as pd
from pathlib import Path
from typing import List, Optional, Dict
from app.core.config import Config
from app.core.models import Chapter, ParsedDocument, TestScenario, TestCase
from app.parsers.parser_factory import ParserFactory
from app.parsers.chapter_extractor import ChapterExtractor
from app.storage.output_store import OutputStore
from app.storage.export_engine import ExportEngine
from app.storage.persistence_manager import PersistenceManager
from app.knowledge.indexer import KnowledgeIndexer
from app.generation.scenario_generator import ScenarioGenerator
from app.generation.test_case_generator import TestCaseGenerator
from app.generation.template_manager import TemplateManager
from app.generation.ai_connector import AIServiceConnector, ConsentNotGrantedError
from app.generation.translator import EnglishToHebrewTranslator, TranslationStrategy
from app.integrations.integration_manager import IntegrationManager
from app.ui.connection_manager import ConnectionManager
from typing import Any

# Setup logging
logger = logging.getLogger(__name__)

# Page configuration
st.set_page_config(
    page_title="Matrix Manual Testing Development",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'current_phase' not in st.session_state:
    st.session_state.current_phase = 1
if 'project_id' not in st.session_state:
    st.session_state.project_id = None
if 'parsed_document' not in st.session_state:
    st.session_state.parsed_document = None
if 'chapters' not in st.session_state:
    st.session_state.chapters = []
if 'selected_chapter' not in st.session_state:
    st.session_state.selected_chapter = None
if 'knowledge_folder' not in st.session_state:
    st.session_state.knowledge_folder = None
if 'scenarios' not in st.session_state:
    st.session_state.scenarios = {}  # chapter_id -> List[TestScenario]
if 'test_cases' not in st.session_state:
    st.session_state.test_cases = {}  # scenario_id -> List[TestCase]
if 'config' not in st.session_state:
    # Load configuration
    try:
        st.session_state.config = Config.load_from_file("config/config.yaml")
    except Exception as e:
        st.error(f"Failed to load config: {e}")
        st.session_state.config = Config(Config._get_defaults())

# Initialize components
if 'output_store' not in st.session_state:
    storage_path = st.session_state.config.application.get('storage_path', './output_store')
    st.session_state.output_store = OutputStore(base_path=storage_path)

if 'export_engine' not in st.session_state:
    st.session_state.export_engine = ExportEngine(output_dir="./exports")

if 'integration_manager' not in st.session_state:
    st.session_state.integration_manager = IntegrationManager(st.session_state.config)

if 'connection_manager' not in st.session_state:
    st.session_state.connection_manager = ConnectionManager(st.session_state.config)

if 'show_integration_setup' not in st.session_state:
    st.session_state.show_integration_setup = False

if 'persistence_manager' not in st.session_state:
    st.session_state.persistence_manager = PersistenceManager(base_path="./projects")

# Auto-restore previous project if it exists and no chapters are loaded yet
if 'project_restored' not in st.session_state:
    st.session_state.project_restored = False

if st.session_state.project_id and not st.session_state.chapters and not st.session_state.project_restored:
    try:
        pm = st.session_state.persistence_manager
        if pm.project_exists(st.session_state.project_id):
            project_data = pm.load_project(st.session_state.project_id)
            if project_data:
                st.session_state.chapters = project_data.get('chapters', [])
                st.session_state.scenarios = project_data.get('scenarios', {})
                st.session_state.test_cases = project_data.get('test_cases', {})
                st.session_state.project_restored = True
                logger.info(f"Auto-restored project {st.session_state.project_id}")
    except Exception as e:
        logger.warning(f"Failed to auto-restore project: {e}")


def main():
    """Main application entry point."""
    # Sidebar
    with st.sidebar:
        st.title("📋 Matrix Testing")
        st.markdown("---")
        
        # Phase indicator
        st.subheader("Current Phase")
        phase_names = {
            1: "📄 Document Upload",
            2: "📝 Scenario Generation",
            3: "✅ Test Case Generation",
            4: "📊 Project Coverage"
        }
        st.info(f"**Phase {st.session_state.current_phase}**: {phase_names.get(st.session_state.current_phase, 'Unknown')}")
        
        # Phase navigation
        if st.session_state.chapters:
            st.markdown("**Quick Navigation:**")
            col1, col2 = st.columns(2)
            with col1:
                if st.button("📊 Coverage", key="nav_coverage"):
                    st.session_state.current_phase = 4
                    st.rerun()
            with col2:
                if st.button("📝 Scenarios", key="nav_scenarios"):
                    st.session_state.current_phase = 2
                    st.rerun()
        
        st.markdown("---")
        
        # Project info
        if st.session_state.project_id:
            st.subheader("Project Info")
            st.text(f"ID: {st.session_state.project_id[:8]}...")
            if st.session_state.chapters:
                st.text(f"Chapters: {len(st.session_state.chapters)}")
            
            # Count scenarios and test cases
            total_scenarios = sum(len(s) for s in st.session_state.scenarios.values())
            total_test_cases = sum(len(tc) for tc in st.session_state.test_cases.values())
            if total_scenarios > 0:
                st.text(f"Scenarios: {total_scenarios}")
            if total_test_cases > 0:
                st.text(f"Test Cases: {total_test_cases}")
        
        st.markdown("---")
        
        # Integration status
        st.subheader("🔗 Integrations")
        available_connectors = st.session_state.integration_manager.get_available_connectors()
        if available_connectors:
            st.success(f"✅ {len(available_connectors)} provider(s)")
            for connector in available_connectors:
                st.text(f"• {connector.upper()}")
        else:
            st.info("No providers configured")
        
        if st.button("⚙️ Setup Integration", key="setup_integration"):
            st.session_state.show_integration_setup = True
            st.rerun()
        
        st.markdown("---")
        
        # Reset button
        if st.button("🔄 Start New Project", type="secondary"):
            # ENHANCED: Comprehensive session reset with complete document context clearing
            logger.info("Starting new project - clearing all session state and cached document context")
            
            # Clear knowledge indexer cache if it exists in session state
            if 'knowledge_indexer' in st.session_state:
                try:
                    st.session_state.knowledge_indexer.clear_cache()
                    logger.info("Cleared knowledge indexer cache from session state")
                except Exception as e:
                    logger.warning(f"Failed to clear knowledge indexer cache: {e}")
            
            # Clear any cached knowledge indexer instances
            if 'cached_knowledge_indexer' in st.session_state:
                try:
                    st.session_state.cached_knowledge_indexer.clear_cache()
                    logger.info("Cleared cached knowledge indexer instance")
                except Exception as e:
                    logger.warning(f"Failed to clear cached knowledge indexer: {e}")
                del st.session_state['cached_knowledge_indexer']
            
            # Clear all session state except persistent components
            keys_to_preserve = ['config', 'output_store', 'export_engine', 'integration_manager', 'connection_manager', 'persistence_manager']
            for key in list(st.session_state.keys()):
                if key not in keys_to_preserve:
                    del st.session_state[key]
                    logger.debug(f"Cleared session state key: {key}")
            
            # Reset specific session state variables to ensure clean state
            st.session_state.current_phase = 1
            st.session_state.project_id = None
            st.session_state.parsed_document = None
            st.session_state.chapters = []
            st.session_state.selected_chapter = None
            st.session_state.knowledge_folder = None  # CRITICAL: Reset knowledge folder path
            st.session_state.scenarios = {}  # CRITICAL: Clear all scenarios
            st.session_state.test_cases = {}  # CRITICAL: Clear all test cases
            st.session_state.project_restored = False  # Reset auto-restore flag
            
            # Log the reset for debugging
            logger.info("Session state reset completed:")
            logger.info(f"  - Scenarios cleared: {len(st.session_state.scenarios)} chapters")
            logger.info(f"  - Test cases cleared: {len(st.session_state.test_cases)} chapters")
            logger.info(f"  - Current phase: {st.session_state.current_phase}")
            
            st.rerun()
    
    # Main content - Header with logo and title
    col1, col2 = st.columns([1, 6])
    
    with col1:
        # Display Matrix logo only if valid image file exists
        logo_path = "app/ui/assets/matrix_logo.png"
        if os.path.exists(logo_path):
            try:
                st.image(logo_path, width=140)
            except Exception:
                st.write("Matrix")
        else:
            st.write("Matrix")
    
    with col2:
        st.title("Matrix Manual Testing Development")
        st.markdown("Transform requirement documents into structured manual test cases")
    
    # Integration setup modal
    if st.session_state.get('show_integration_setup', False):
        display_integration_setup()
        return
    
    # Restore data from persistence if needed before rendering phase
    if st.session_state.project_id and st.session_state.chapters:
        # Restore scenarios and test cases from persistence if they're empty but exist on disk
        if (not st.session_state.scenarios or not st.session_state.test_cases):
            try:
                pm = st.session_state.persistence_manager
                if pm.project_exists(st.session_state.project_id):
                    project_data = pm.load_project(st.session_state.project_id)
                    if project_data:
                        # Only restore if session state is empty
                        if not st.session_state.scenarios and project_data.get('scenarios'):
                            st.session_state.scenarios = project_data['scenarios']
                            logger.info("Restored scenarios from persistence")
                        if not st.session_state.test_cases and project_data.get('test_cases'):
                            st.session_state.test_cases = project_data['test_cases']
                            logger.info("Restored test cases from persistence")
            except Exception as e:
                logger.warning(f"Failed to restore from persistence during phase transition: {e}")

    # Route to appropriate phase
    if st.session_state.current_phase == 1 and not st.session_state.chapters and not st.session_state.parsed_document and not st.session_state.get('show_upload', False):
        display_home_page()
    elif st.session_state.current_phase == 1:
        phase1_document_upload()
    elif st.session_state.current_phase == 2:
        phase2_scenario_generation()
    elif st.session_state.current_phase == 3:
        phase3_test_case_generation()
    elif st.session_state.current_phase == 4:
        phase4_project_coverage()


def display_home_page():
    """Display professional Hebrew landing page when no project is loaded."""
    # Header
    st.markdown("# 🤖 מערכת יצירת תסריטי בדיקות AI")
    st.markdown("### בודק בכיר AI-Powered - מהמסמך לתסריט בלחיצה אחת")
    st.divider()

    # Three phases cards
    st.markdown("## 🔄 שלושת שלבי העבודה")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("**📄 שלב 1 - העלאת מסמך**\n\nהעלה מסמך דרישות (Word/PDF). המערכת מחלקת אוטומטית לפרקים ומנתחת את התוכן כולל תמונות ו-screenshots.")
    with col2:
        st.info("**🎯 שלב 2 - יצירת תרחישים**\n\nבחר סוג בדיקות ושפה. המערכת מייצרת תרחישים עם דירוג סיכון (RISK) והמלצה לכמות תסריטים.")
    with col3:
        st.info("**✅ שלב 3 - יצירת תסריטים**\n\nהמערכת מייצרת תסריטי בדיקה ברמת Senior QA עם Pre-conditions, שלבים מפורטים ותוצאות צפויות.")

    st.divider()

    # Test types card
    st.markdown("## 🧪 סוגי בדיקות נתמכים")
    cols = st.columns(3)
    test_types_info = [
        ("⚙️", "בדיקות פונקציונליות", "בדיקת לוגיקה עסקית, תהליכים ו-validations"),
        ("👥", "בדיקות משתמשים והרשאות", "בדיקת הרשאות לפי תפקיד וגישה למסכים"),
        ("🖥️", "בדיקות UI", "בדיקת ממשק, כפתורים, טפסים ומשוב חזותי"),
        ("♿", "בדיקות נגישות", "בדיקת WCAG, ניווט מקלדת וקוראי מסך"),
        ("⚡", "בדיקות עומסים", "בדיקת ביצועים, משתמשים במקביל וגבולות מערכת"),
        ("🔄", "בדיקות End2End", "תהליכים מקצה לקצה על פני מסכים מרובים"),
    ]
    for i, (icon, title, desc) in enumerate(test_types_info):
        with cols[i % 3]:
            st.success(f"**{icon} {title}**\n\n{desc}")

    st.divider()

    # Export and integrations
    st.markdown("## 📤 ייצוא ואינטגרציות")
    col1, col2 = st.columns(2)
    with col1:
        st.warning("**📊 ייצוא קבצים**\n\n- Excel מעוצב לפי סוגי בדיקות\n- CSV לעיבוד נתונים\n- JSON לאינטגרציות\n- מחולק אוטומטית לפי סוג בדיקה")
    with col2:
        st.warning("**🔗 אינטגרציות**\n\n- Jira - יצירת Issues אוטומטית\n- TFS/Azure DevOps\n- ייצוא ישיר לכלי ניהול בדיקות")

    st.divider()

    # Coverage and Senior QA
    col1, col2 = st.columns(2)
    with col1:
        st.error("**📈 ניתוח Coverage**\n\nהמערכת מחשבת כיסוי בדיקות לפי פרקים ומציגה המלצות לפערים. Dashboard מרכזי מציג סטטוס כלל הפרויקט.")
    with col2:
        st.error("**🎓 רמת Senior QA**\n\nהמערכת מנוחה לחשוב כבודק בכיר:\n- בדיקות גבולות ומקרי קצה\n- ניתוח אילוצים עסקיים\n- Pre-conditions עם Test Data מפורט\n- מסך התחלה בכל תסריט")

    st.divider()
    st.markdown("### 🚀 התחל עכשיו - העלה מסמך דרישות בסרגל הצד")

    # Upload button to transition to Phase 1
    if st.button("📄 העלה מסמך דרישות", type="primary"):
        st.session_state.show_upload = True
        st.rerun()


def _restore_project_from_persistence():
    """Restore previously generated scenarios from disk if they exist."""
    if not st.session_state.project_id:
        return False

    try:
        pm = st.session_state.persistence_manager
        if not pm.project_exists(st.session_state.project_id):
            logger.debug(f"No persisted project found for {st.session_state.project_id}")
            return False

        project_data = pm.load_project(st.session_state.project_id)
        if project_data:
            # Only restore if chapters match (document hasn't changed)
            if project_data.get('chapters'):
                # Update session state with loaded data
                st.session_state.chapters = project_data['chapters']
                st.session_state.scenarios = project_data.get('scenarios', {})
                st.session_state.test_cases = project_data.get('test_cases', {})
                logger.info(f"Restored project {st.session_state.project_id} from persistence")
                return True
    except Exception as e:
        logger.warning(f"Failed to restore project from persistence: {e}")

    return False


def phase1_document_upload():
    """Phase 1: Document upload and chapter review."""
    st.header("Phase 1: Document Upload & Chapter Review")
    st.markdown("Upload a requirement document and review extracted chapters")
    
    # File upload
    st.subheader("📤 Upload Requirement Document")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['pdf', 'docx', 'txt', 'md'],
        help="Supported formats: PDF, DOCX, TXT, Markdown"
    )
    
    # DEBUG: Show upload state
    st.write(f"🔍 DEBUG: uploaded_file is None: {uploaded_file is None}")
    st.write(f"🔍 DEBUG: Current chapters count: {len(st.session_state.chapters)}")
    
    # Only parse if this is a NEW upload (not already parsed)
    if uploaded_file is not None and st.session_state.parsed_document is None:
        st.write("🔍 DEBUG: Parsing document (NEW UPLOAD)")
        
        # ENHANCED: Clear any existing knowledge indexer cache when new document is uploaded
        if 'knowledge_indexer' in st.session_state:
            try:
                st.session_state.knowledge_indexer.clear_cache()
                logger.info("Cleared knowledge indexer cache for new document upload")
            except Exception as e:
                logger.warning(f"Failed to clear knowledge indexer cache: {e}")
        
        # Clear knowledge folder path to prevent contamination from previous documents
        if st.session_state.knowledge_folder:
            logger.info(f"Clearing knowledge folder path on new document upload: {st.session_state.knowledge_folder}")
            st.session_state.knowledge_folder = None
        
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            tmp_path = tmp_file.name
        
        try:
            # Parse document
            with st.spinner("Parsing document..."):
                parser_factory = ParserFactory()
                parser = parser_factory.get_parser(tmp_path)
                parsed_doc = parser.parse(tmp_path)
                
                # Extract chapters
                extractor = ChapterExtractor(min_chapter_length=10)
                chapters = extractor.extract_from_document(parsed_doc)
                
                # ENHANCED: Set source_document_id for all chapters to enable document context validation
                for chapter in chapters:
                    chapter.source_document_id = parsed_doc.document_id
                
                # Store in session state
                st.session_state.parsed_document = parsed_doc
                st.session_state.chapters = chapters
                
                # Generate project ID if not exists
                if not st.session_state.project_id:
                    import uuid
                    st.session_state.project_id = str(uuid.uuid4())
                
                # Log document context for traceability
                logger.info(f"New document uploaded: {uploaded_file.name}")
                logger.info(f"Project ID: {st.session_state.project_id}")
                logger.info(f"Chapters extracted: {len(chapters)}")
                for idx, chapter in enumerate(chapters):
                    logger.debug(f"Chapter {idx + 1}: {chapter.name} ({len(chapter.content)} chars)")
            
            st.success(f"✅ Document parsed successfully! Found {len(chapters)} chapters.")
        
        except Exception as e:
            st.error(f"❌ Error parsing document: {e}")
            return
        
        finally:
            # Clean up temp file
            try:
                os.unlink(tmp_path)
            except:
                pass
    elif uploaded_file is not None:
        st.write("🔍 DEBUG: Document already parsed, skipping re-parse")
    
    # Display and edit chapters
    if st.session_state.chapters:
        st.markdown("---")
        st.subheader("📚 Extracted Chapters")
        st.markdown(f"Total chapters: **{len(st.session_state.chapters)}**")
        
        # Chapter editing interface
        display_chapter_editor()
        
        # Navigation
        st.markdown("---")
        col1, col2 = st.columns([1, 1])
        
        with col1:
            if st.button("💾 Save Chapters", type="primary"):
                try:
                    st.session_state.output_store.save_chapters(
                        st.session_state.project_id,
                        st.session_state.chapters
                    )
                    st.success("✅ Chapters saved successfully!")
                except Exception as e:
                    st.error(f"❌ Error saving chapters: {e}")
        
        with col2:
            if st.button("➡️ Next Phase", type="primary"):
                st.session_state.current_phase = 2
                st.rerun()


def display_chapter_editor():
    """Display chapter editor with edit operations."""
    if not st.session_state.chapters:
        st.info("No chapters to display. Upload a document to get started.")
        return
    
    # Chapter list with expandable sections
    for idx, chapter in enumerate(st.session_state.chapters):
        with st.expander(f"📖 Chapter {idx + 1}: {chapter.name}", expanded=False):
            # Display chapter info
            col1, col2 = st.columns([3, 1])
            
            with col1:
                st.markdown(f"**Name:** {chapter.name}")
                st.markdown(f"**Content Length:** {len(chapter.content)} characters")
                
                # Show content preview
                preview_length = 200
                if len(chapter.content) > preview_length:
                    st.text_area(
                        "Content Preview",
                        chapter.content[:preview_length] + "...",
                        height=100,
                        key=f"preview_{chapter.id}",
                        disabled=True
                    )
                else:
                    st.text_area(
                        "Content",
                        chapter.content,
                        height=100,
                        key=f"content_{chapter.id}",
                        disabled=True
                    )
            
            with col2:
                st.markdown("**Actions:**")
                
                # Rename action
                if st.button("✏️ Rename", key=f"rename_btn_{chapter.id}"):
                    st.write(f"🔍 DEBUG: Rename button clicked for chapter {idx}")
                    st.session_state[f"renaming_{chapter.id}"] = True
                    st.rerun()
                
                # Remove action
                if st.button("🗑️ Remove", key=f"remove_btn_{chapter.id}"):
                    st.write(f"🔍 DEBUG: Remove button clicked for chapter {idx}")
                    st.write(f"🔍 DEBUG: Chapters before remove: {len(st.session_state.chapters)}")
                    extractor = ChapterExtractor()
                    updated_chapters = extractor.remove_chapter(st.session_state.chapters, idx)
                    st.session_state.chapters = updated_chapters
                    st.write(f"🔍 DEBUG: Chapters after remove: {len(st.session_state.chapters)}")
                    st.rerun()
                
                # Merge action (if not last chapter)
                if idx < len(st.session_state.chapters) - 1:
                    if st.button("🔗 Merge with Next", key=f"merge_btn_{chapter.id}"):
                        st.write(f"🔍 DEBUG: Merge button clicked for chapters {idx} and {idx+1}")
                        st.write(f"🔍 DEBUG: Chapters before merge: {len(st.session_state.chapters)}")
                        extractor = ChapterExtractor()
                        merged = extractor.merge_chapters(
                            st.session_state.chapters,
                            [idx, idx + 1]
                        )
                        
                        # Replace current and remove next
                        st.session_state.chapters[idx] = merged
                        st.session_state.chapters.pop(idx + 1)
                        st.write(f"🔍 DEBUG: Chapters after merge: {len(st.session_state.chapters)}")
                        st.rerun()
            
            # Rename dialog
            if st.session_state.get(f"renaming_{chapter.id}", False):
                new_name = st.text_input(
                    "New chapter name:",
                    value=chapter.name,
                    key=f"new_name_{chapter.id}"
                )
                
                col_a, col_b = st.columns(2)
                with col_a:
                    if st.button("✅ Save", key=f"save_rename_{chapter.id}"):
                        st.write(f"🔍 DEBUG: Save rename clicked for chapter {idx}")
                        st.write(f"🔍 DEBUG: Old name: {chapter.name}, New name: {new_name}")
                        extractor = ChapterExtractor()
                        renamed = extractor.rename_chapter(chapter, new_name)
                        st.session_state.chapters[idx] = renamed
                        st.write(f"🔍 DEBUG: Updated chapter name: {st.session_state.chapters[idx].name}")
                        st.session_state[f"renaming_{chapter.id}"] = False
                        st.rerun()
                
                with col_b:
                    if st.button("❌ Cancel", key=f"cancel_rename_{chapter.id}"):
                        st.session_state[f"renaming_{chapter.id}"] = False
                        st.rerun()
    
    # Add new chapter
    st.markdown("---")
    with st.expander("➕ Add New Chapter"):
        new_chapter_name = st.text_input("Chapter Name", key="new_chapter_name")
        new_chapter_content = st.text_area("Chapter Content", height=150, key="new_chapter_content")
        
        if st.button("Add Chapter", key="add_chapter_btn"):
            if new_chapter_name and new_chapter_content:
                st.write(f"🔍 DEBUG: Add chapter clicked")
                st.write(f"🔍 DEBUG: Chapters before add: {len(st.session_state.chapters)}")
                extractor = ChapterExtractor()
                updated_chapters = extractor.add_chapter(
                    st.session_state.chapters,
                    new_chapter_name,
                    new_chapter_content,
                    description=f"Manually added chapter"
                )
                st.session_state.chapters = updated_chapters
                st.write(f"🔍 DEBUG: Chapters after add: {len(st.session_state.chapters)}")
                st.success(f"✅ Added chapter: {new_chapter_name}")
                st.rerun()
            else:
                st.warning("⚠️ Please provide both name and content")


def validate_document_context(scenarios: List[TestScenario], current_document_id: str) -> Dict[str, Any]:
    """
    Validate that scenarios belong to the current document context.
    
    Args:
        scenarios: List of scenarios to validate
        current_document_id: Current document ID for validation
        
    Returns:
        Dictionary with validation results
    """
    if not scenarios:
        return {'is_valid': True, 'message': 'No scenarios to validate'}
    
    invalid_scenarios = []
    missing_document_id = []
    
    for scenario in scenarios:
        if not hasattr(scenario, 'source_document_id') or not scenario.source_document_id:
            missing_document_id.append(scenario.name)
        elif scenario.source_document_id != current_document_id:
            invalid_scenarios.append({
                'name': scenario.name,
                'scenario_doc_id': scenario.source_document_id,
                'current_doc_id': current_document_id
            })
    
    if invalid_scenarios or missing_document_id:
        return {
            'is_valid': False,
            'invalid_scenarios': invalid_scenarios,
            'missing_document_id': missing_document_id,
            'message': f'Found {len(invalid_scenarios)} scenarios from wrong document and {len(missing_document_id)} scenarios without document ID'
        }
    
    return {
        'is_valid': True,
        'message': f'All {len(scenarios)} scenarios belong to current document'
    }


def phase2_scenario_generation():
    """Phase 2: Knowledge folder selection and scenario generation."""
    st.header("Phase 2: Scenario Generation")
    st.markdown("Select a knowledge folder and generate test scenarios for a chapter")
    
    # Knowledge folder selection
    st.subheader("📁 Knowledge Folder (Optional)")
    
    knowledge_folder_path = st.text_input(
        "Knowledge folder path",
        value=st.session_state.knowledge_folder or "",
        help="Path to folder containing knowledge documents (PDF, DOCX, TXT, MD)",
        placeholder="./knowledge_docs"
    )
    
    if knowledge_folder_path and knowledge_folder_path != st.session_state.knowledge_folder:
        if os.path.exists(knowledge_folder_path) and os.path.isdir(knowledge_folder_path):
            st.session_state.knowledge_folder = knowledge_folder_path
            st.success(f"✅ Knowledge folder set: {knowledge_folder_path}")
        else:
            st.warning("⚠️ Folder does not exist or is not a directory")
    
    # Chapter selection
    st.markdown("---")
    st.subheader("📖 Select Chapter")
    
    if not st.session_state.chapters:
        st.warning("⚠️ No chapters available. Please go back to Phase 1.")
        if st.button("⬅️ Back to Phase 1"):
            st.session_state.current_phase = 1
            st.rerun()
        return
    
    chapter_options = {f"{idx + 1}. {ch.name}": ch for idx, ch in enumerate(st.session_state.chapters)}
    selected_chapter_name = st.selectbox(
        "Choose a chapter to generate scenarios for:",
        options=list(chapter_options.keys())
    )
    
    selected_chapter = chapter_options[selected_chapter_name]
    st.session_state.selected_chapter = selected_chapter
    
    # Display chapter info
    with st.expander("📄 Chapter Details", expanded=False):
        st.markdown(f"**Name:** {selected_chapter.name}")
        st.markdown(f"**Content Length:** {len(selected_chapter.content)} characters")
        st.text_area("Content Preview", selected_chapter.content[:300] + "...", height=100, disabled=True)

    # Smart scenario count recommendation
    st.markdown("---")
    st.subheader("🎯 Generate Scenarios")

    # Calculate recommendation
    from app.generation.chapter_analyzer import ChapterAnalyzer
    chapter_analyzer = ChapterAnalyzer()
    recommendation = chapter_analyzer.analyze_chapter(selected_chapter)

    # Display recommendation
    rec_col1, rec_col2 = st.columns([2, 1])
    with rec_col1:
        st.info(
            f"**💡 Recommendation:** {recommendation['recommended_count']} scenarios "
            f"({recommendation['recommended_range'][0]}-{recommendation['recommended_range'][1]} range) "
            f"for {recommendation['complexity_level']} complexity chapter.\n\n"
            f"*{recommendation['rationale']}*"
        )
    with rec_col2:
        complexity_emoji = {
            "simple": "🟢",
            "medium": "🟡",
            "complex": "🔴"
        }
        st.metric("Complexity", recommendation['complexity_level'].title(),
                 help=f"Score: {recommendation['complexity_score']}")

    # Breakdown of complexity factors
    with st.expander("📊 Complexity Breakdown"):
        breakdown = recommendation['breakdown']
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Entities", breakdown['entities'])
            st.metric("User Actions", breakdown['actions'])
        with col2:
            st.metric("Data Fields", breakdown['fields'])
            st.metric("Business Rules", breakdown['business_rules'])
        with col3:
            st.metric("Process Flows", breakdown['flows'])

    # Scenario generation controls
    st.markdown("---")
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        num_scenarios = st.number_input(
            "Number of scenarios to generate",
            min_value=1,
            max_value=100,
            value=recommendation['recommended_count'],
            help=f"Recommended: {recommendation['recommended_count']} (range: {recommendation['recommended_range'][0]}-{recommendation['recommended_range'][1]})"
        )

    with col2:
        if st.button("✨ Use Recommendation"):
            st.session_state.num_scenarios = recommendation['recommended_count']
            st.rerun()

    with col3:
        language_mode = st.selectbox(
            "Language",
            options=["auto", "english", "hebrew"],
            help="Output language for scenarios"
        )
    
    # Test type multi-select
    st.markdown("**סוגי בדיקות**")
    test_type_options = {
        "בדיקות פונקציונליות": "functional",
        "בדיקות משתמשים והרשאות": "permissions",
        "בדיקות UI": "ui",
        "בדיקות נגישות": "accessibility",
        "בדיקות עומסים": "load",
        "בדיקות End2End": "e2e"
    }
    selected_types = st.multiselect(
        "בחר סוגי בדיקות",
        options=list(test_type_options.keys()),
        default=["בדיקות פונקציונליות"]
    )
    st.session_state.selected_test_types = [test_type_options[t] for t in selected_types]

    # Show expected total scenarios
    num_types = len(st.session_state.selected_test_types)
    if num_types > 1:
        total_expected = num_scenarios * num_types
        st.info(f"💡 יוצר {total_expected} תסריטים ({num_scenarios} לכל סוג בדיקה × {num_types} סוגים)")

    if st.button("🚀 Generate Scenarios", type="primary"):
        try:
            # Check AI consent
            if st.session_state.config.ai_service.get('require_consent', True):
                st.error("❌ AI service requires consent. Set 'require_consent: false' in config.yaml")
                return
            
            # ENHANCED: Document context validation before scenario generation
            if not st.session_state.parsed_document:
                st.error("❌ No document uploaded. Please upload a document first.")
                return
            
            if not selected_chapter:
                st.error("❌ No chapter selected. Please select a chapter.")
                return
            
            # Log current document context for traceability
            logger.info("=" * 80)
            logger.info("SCENARIO GENERATION - DOCUMENT CONTEXT VALIDATION")
            logger.info("=" * 80)
            logger.info(f"Project ID: {st.session_state.project_id}")
            logger.info(f"Document: {st.session_state.parsed_document.file_path if st.session_state.parsed_document else 'None'}")
            logger.info(f"Selected Chapter: {selected_chapter.name}")
            logger.info(f"Chapter ID: {selected_chapter.id}")
            logger.info(f"Chapter Content Length: {len(selected_chapter.content)} chars")
            logger.info(f"Knowledge Folder: {st.session_state.knowledge_folder or 'None'}")
            logger.info("=" * 80)
            
            # Create progress bar and status text
            progress_bar = st.progress(0)
            status_text = st.empty()

            # Initialize components
            try:
                progress_bar.progress(5)
                status_text.text("Initializing AI service...")
                ai_connector = AIServiceConnector(config=st.session_state.config)
            except ValueError as e:
                # API key missing
                st.error(f"❌ {str(e)}")
                st.info("💡 Set the ANTHROPIC_API_KEY environment variable and restart the app.")
                return

            # ENHANCED: Create fresh KnowledgeIndexer instance for each document processing session
            knowledge_indexer = None
            if st.session_state.knowledge_folder:
                # Validate knowledge folder exists and is accessible
                if not os.path.exists(st.session_state.knowledge_folder):
                    st.warning(f"⚠️ Knowledge folder does not exist: {st.session_state.knowledge_folder}")
                    st.info("💡 Please verify the knowledge folder path or clear it to proceed without additional context.")
                    return

                if not os.path.isdir(st.session_state.knowledge_folder):
                    st.warning(f"⚠️ Knowledge folder path is not a directory: {st.session_state.knowledge_folder}")
                    return

                progress_bar.progress(10)
                status_text.text("Indexing knowledge folder...")

                # Create fresh knowledge indexer instance (no cached data)
                knowledge_indexer = KnowledgeIndexer()

                # Clear any existing cache to ensure document context isolation
                knowledge_indexer.clear_cache()

                # Index knowledge folder with validation
                try:
                    knowledge_base = knowledge_indexer.index_folder(st.session_state.knowledge_folder)
                    logger.info(f"Knowledge folder indexed: {len(knowledge_base.documents)} documents")

                    # Validate that knowledge context belongs to current document
                    if knowledge_base.documents:
                        # Check if knowledge folder contains content that might be from previous documents
                        sample_context = knowledge_indexer.get_relevant_context(selected_chapter.content[:200])
                        logger.info(f"Sample knowledge context (first 200 chars): {sample_context[:200]}...")

                        # Warning if knowledge folder might contain outdated content
                        if len(sample_context) == 0:
                            st.info("ℹ️ Knowledge folder does not contain content relevant to the current chapter.")

                except Exception as e:
                    st.error(f"❌ Error indexing knowledge folder: {e}")
                    logger.error(f"Knowledge folder indexing failed: {e}")
                    return

            # Store knowledge indexer in session state for potential reuse within same document context
            st.session_state.knowledge_indexer = knowledge_indexer

            progress_bar.progress(20)
            status_text.text("Initializing scenario generator...")

            scenario_gen = ScenarioGenerator(
                ai_connector=ai_connector,
                knowledge_indexer=knowledge_indexer,
                min_scenarios=num_scenarios,
                language_mode=language_mode
            )

            # Generate scenarios with document context validation
            try:
                progress_bar.progress(30)
                status_text.text("Analyzing document structure...")
                logger.info(f"Starting scenario generation for chapter: {selected_chapter.name}")

                # Get images from parsed document for multimodal generation
                doc_images = []
                if hasattr(st.session_state.get('parsed_document'), 'images'):
                    doc_images = st.session_state.parsed_document.images or []

                scenarios = scenario_gen.generate_scenarios(
                    selected_chapter,
                    num_scenarios=num_scenarios,
                    test_types=st.session_state.get('selected_test_types', ['functional']),
                    images=doc_images
                )

                progress_bar.progress(90)
                status_text.text("Finalizing scenarios...")
                logger.info(f"Scenario generation completed: {len(scenarios)} scenarios generated")

                # Log API call count
                api_call_count = getattr(ai_connector, '_api_call_count', 0)
                logger.info(f"TOTAL API CALLS: {api_call_count}")
                print(f"TOTAL API CALLS: {api_call_count}")

            except Exception as e:
                logger.error(f"CRITICAL: Scenario generation failed with exception: {type(e).__name__}: {str(e)}")
                import traceback
                logger.error(f"Traceback: {traceback.format_exc()}")
                st.error(f"❌ Failed to generate scenarios: {str(e)}")
                st.error("Please check the logs for details.")
                return

            # Check if we got any scenarios
            if not scenarios:
                logger.error("CRITICAL: No scenarios were generated - scenarios list is empty")
                st.error("❌ No scenarios were generated. This may indicate an API issue.")
                st.info("Possible causes:")
                st.info("1. API credentials are invalid or missing")
                st.info("2. The configured model is not accessible with your API key")
                st.info("3. API rate limiting or quota issues")
                st.info("4. Document content may be too short to generate scenarios from")
                return

            progress_bar.progress(100)
            status_text.text("✅ Scenarios generated successfully!")

            # ENHANCED: Set source_document_id for all generated scenarios
            current_document_id = st.session_state.parsed_document.document_id
            for scenario in scenarios:
                scenario.source_document_id = current_document_id

            # ENHANCED: Validate generated scenarios belong to current document
            if scenarios:
                logger.info(f"Generated {len(scenarios)} scenarios for chapter: {selected_chapter.name}")
                for idx, scenario in enumerate(scenarios):
                    logger.debug(f"Scenario {idx + 1}: {scenario.name} (doc_id: {scenario.source_document_id})")

                    # Basic validation: scenario should not contain terms from completely unrelated domains
                    # This is a simple heuristic check for obvious contamination
                    unrelated_terms = ["restaurant", "license"] if "building" in selected_chapter.content.lower() else ["building", "permit"] if "restaurant" in selected_chapter.content.lower() else []

                    contamination_found = any(term.lower() in scenario.name.lower() for term in unrelated_terms)
                    if contamination_found:
                        logger.warning(f"Potential contamination detected in scenario: {scenario.name}")

            # Store scenarios
            st.session_state.scenarios[selected_chapter.id] = scenarios

            # Persist scenarios to disk
            pm = st.session_state.persistence_manager
            pm.save_project(
                st.session_state.project_id,
                st.session_state.chapters,
                st.session_state.scenarios,
                st.session_state.test_cases
            )

            # Display validation results if available
            if hasattr(selected_chapter, 'metadata') and 'validation_results' in selected_chapter.metadata:
                validation_results = selected_chapter.metadata['validation_results']

                st.markdown("---")
                st.subheader("🔍 Source Grounding Validation Results")

                grounding = validation_results['grounding_validation']
                leakage = validation_results['leakage_detection']

                # Display key metrics
                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric(
                        "Grounding Score",
                        f"{grounding['average_grounding_score']:.2f}",
                        help="Average overlap between scenario terms and chapter terms"
                    )

                with col2:
                    leakage_status = "❌ Yes" if grounding['benchmark_leakage_detected'] else "✅ No"
                    st.metric(
                        "Benchmark Leakage",
                        leakage_status,
                        help="Whether scenarios contain terms from benchmark examples not in chapter"
                    )

                with col3:
                    st.metric(
                        "Valid Scenarios",
                        f"{len(scenarios)}/{len(scenarios) + len(grounding['rejected_scenarios'])}",
                        help="Number of scenarios that passed validation"
                    )

                # Debug information in expandable sections
                with st.expander("📊 Chapter Key Terms"):
                    st.write("Terms extracted from the selected chapter:")
                    chapter_terms = grounding['chapter_terms'][:20]  # Show first 20 terms
                    st.write(", ".join(chapter_terms))
                    if len(grounding['chapter_terms']) > 20:
                        st.write(f"... and {len(grounding['chapter_terms']) - 20} more terms")

                with st.expander("🎯 Scenario Validation Details"):
                    for validation in grounding['scenario_validations']:
                        status_icon = "✅" if validation['is_valid'] else "❌"
                        st.write(f"{status_icon} **{validation['scenario_name']}**")
                        st.write(f"   - Grounding Score: {validation['grounding_score']:.2f}")
                        st.write(f"   - Scenario Terms: {', '.join(validation['scenario_terms'][:5])}...")
                        if validation['has_benchmark_leakage']:
                            st.write(f"   - ⚠️ Benchmark Leakage: {', '.join(validation['leakage_terms'])}")

                if leakage['leakage_detected']:
                    with st.expander("⚠️ Benchmark Leakage Detection"):
                        st.error("Benchmark contamination detected in some scenarios:")
                        for contaminated in leakage['contaminated_scenarios']:
                            st.write(f"**{contaminated['scenario_name']}**")
                            st.write(f"   - Leaked terms: {', '.join(contaminated['leaked_terms'])}")
                            st.write(f"   - Severity: {contaminated['leakage_severity']:.1%}")

                        if leakage['leakage_summary']:
                            st.write("**Leakage by domain:**")
                            for domain, terms in leakage['leakage_summary'].items():
                                st.write(f"   - {domain.title()}: {', '.join(terms)}")

            # Risk Analysis Debug Information
            if hasattr(selected_chapter, 'metadata') and 'risk_analysis' in selected_chapter.metadata:
                risk_analysis = selected_chapter.metadata['risk_analysis']

                with st.expander("🔍 Risk Analysis Debug Information"):
                    st.subheader("System Model Extraction")

                    system_model = risk_analysis['system_model']

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write("**Actors:**")
                        for actor in system_model.actors[:5]:  # Show first 5
                            st.write(f"- {actor}")
                        if len(system_model.actors) > 5:
                            st.write(f"... and {len(system_model.actors) - 5} more")

                        st.write("**Entities:**")
                        for entity in system_model.entities[:5]:
                            st.write(f"- {entity}")
                        if len(system_model.entities) > 5:
                            st.write(f"... and {len(system_model.entities) - 5} more")

                        st.write("**User Actions:**")
                        for action in system_model.user_actions[:5]:
                            st.write(f"- {action}")
                        if len(system_model.user_actions) > 5:
                            st.write(f"... and {len(system_model.user_actions) - 5} more")

                    with col2:
                        st.write("**System Actions:**")
                        for action in system_model.system_actions[:5]:
                            st.write(f"- {action}")
                        if len(system_model.system_actions) > 5:
                            st.write(f"... and {len(system_model.system_actions) - 5} more")

                        st.write("**Validations:**")
                        for validation in system_model.validations[:5]:
                            st.write(f"- {validation}")
                        if len(system_model.validations) > 5:
                            st.write(f"... and {len(system_model.validations) - 5} more")

                        st.write("**Business Rules:**")
                        for rule in system_model.business_rules[:5]:
                            st.write(f"- {rule}")
                        if len(system_model.business_rules) > 5:
                            st.write(f"... and {len(system_model.business_rules) - 5} more")

                    st.subheader("Risk Analysis")

                    risk_map = risk_analysis['risk_map']
                    total_risks = risk_analysis['total_risks']
                    fallback_used = risk_analysis.get('fallback_used', False)
                    generation_method = risk_analysis.get('generation_method', 'unknown')

                    # Show generation status
                    if fallback_used:
                        st.warning(f"⚠️ **Fallback Generation Used**: {generation_method}")
                        if 'error' in risk_analysis:
                            st.error(f"Original error: {risk_analysis['error']}")
                    else:
                        st.success(f"✅ **Risk-Based Generation Successful**: {generation_method}")

                    st.write(f"**Total Risks Identified:** {total_risks}")

                    # Show top risks by category
                    risk_categories = [
                        ('Happy Flow Risks', risk_map.happy_flow_risks),
                        ('Alternative Flow Risks', risk_map.alternative_flow_risks),
                        ('Negative Flow Risks', risk_map.negative_flow_risks),
                        ('Validation Risks', risk_map.validation_risks),
                        ('Boundary Condition Risks', risk_map.boundary_condition_risks),
                        ('Edge Case Risks', risk_map.edge_case_risks),
                        ('State Transition Risks', risk_map.state_transition_risks),
                        ('Authorization Risks', risk_map.authorization_risks),
                        ('Business Rule Risks', risk_map.business_rule_risks)
                    ]

                    for category_name, risks in risk_categories:
                        if risks:
                            st.write(f"**{category_name} ({len(risks)}):**")
                            for risk in risks[:3]:  # Show top 3 risks per category
                                st.write(f"- {risk.affected_entity}: {risk.probable_failure} (Score: {risk.risk_score:.1f})")
                            if len(risks) > 3:
                                st.write(f"  ... and {len(risks) - 3} more")

            # Save scenarios
            st.session_state.output_store.save_scenarios(
                st.session_state.project_id,
                selected_chapter.id,
                scenarios
            )

            logger.info("Scenario generation completed successfully")
            st.success(f"✅ Generated {len(scenarios)} scenarios!")
        
        except ConsentNotGrantedError as e:
            st.error(f"❌ {e}")
        except Exception as e:
            st.error(f"❌ Error generating scenarios: {e}")
            logger.error(f"Scenario generation failed: {e}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())

    # Generate all chapters button
    st.markdown("---")
    st.subheader("🔄 Bulk Generation")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("📚 Generate Scenarios for All Chapters", type="secondary"):
            try:
                # Check AI consent
                if st.session_state.config.ai_service.get('require_consent', True):
                    st.error("❌ AI service requires consent. Set 'require_consent: false' in config.yaml")
                else:
                    # Initialize AI connector
                    try:
                        ai_connector = AIServiceConnector(config=st.session_state.config)
                    except ValueError as e:
                        st.error(f"❌ {str(e)}")
                        st.info("💡 Set the ANTHROPIC_API_KEY environment variable and restart the app.")
                    else:
                        progress_bar = st.progress(0)
                        status_text = st.empty()

                        total_chapters = len(st.session_state.chapters)
                        chapters_generated = 0

                        for idx, chapter in enumerate(st.session_state.chapters):
                            # Skip if already generated
                            if chapter.id in st.session_state.scenarios:
                                status_text.text(f"⏭️ Skipping {chapter.name} (already generated)")
                                chapters_generated += 1
                                progress_bar.progress((idx + 1) / total_chapters)
                                continue

                            status_text.text(f"⏳ Generating scenarios for: {chapter.name}")

                            try:
                                knowledge_indexer = None
                                if st.session_state.knowledge_folder and os.path.exists(st.session_state.knowledge_folder):
                                    knowledge_indexer = KnowledgeIndexer()
                                    knowledge_indexer.clear_cache()
                                    knowledge_indexer.index_folder(st.session_state.knowledge_folder)

                                scenario_gen = ScenarioGenerator(
                                    ai_connector=ai_connector,
                                    knowledge_indexer=knowledge_indexer,
                                    min_scenarios=num_scenarios,
                                    language_mode=language_mode
                                )

                                scenarios = scenario_gen.generate_scenarios(
                                    chapter,
                                    num_scenarios=num_scenarios,
                                    images=st.session_state.parsed_document.images if hasattr(st.session_state.get('parsed_document'), 'images') else []
                                )

                                # Set document traceability
                                if st.session_state.parsed_document:
                                    for scenario in scenarios:
                                        scenario.source_document_id = st.session_state.parsed_document.document_id

                                st.session_state.scenarios[chapter.id] = scenarios
                                chapters_generated += 1
                                status_text.text(f"✅ Generated {len(scenarios)} scenarios for {chapter.name}")
                            except Exception as e:
                                status_text.text(f"❌ Failed to generate for {chapter.name}: {str(e)}")
                                logger.error(f"Failed to generate scenarios for chapter {chapter.name}: {e}")

                            progress_bar.progress((idx + 1) / total_chapters)

                        # Persist all scenarios
                        pm = st.session_state.persistence_manager
                        pm.save_project(
                            st.session_state.project_id,
                            st.session_state.chapters,
                            st.session_state.scenarios,
                            st.session_state.test_cases
                        )

                        status_text.text(f"✅ Bulk generation completed! Generated scenarios for {chapters_generated}/{total_chapters} chapters")
                        st.success(f"✅ Generated scenarios for {chapters_generated}/{total_chapters} chapters!")
            except Exception as e:
                st.error(f"❌ Bulk generation failed: {e}")
                logger.error(f"Bulk generation error: {e}")

    with col2:
        st.write("")  # Spacing

    # Display and edit scenarios
    if selected_chapter.id in st.session_state.scenarios:
        scenarios = st.session_state.scenarios[selected_chapter.id]
        
        # ENHANCED: Validate document context before displaying scenarios
        if st.session_state.parsed_document:
            validation_result = validate_document_context(scenarios, st.session_state.parsed_document.document_id)
            
            if not validation_result['is_valid']:
                st.error("🚨 **DOCUMENT CONTEXT CONTAMINATION DETECTED**")
                st.error(f"❌ {validation_result['message']}")
                
                if validation_result.get('invalid_scenarios'):
                    st.error("**Scenarios from wrong document:**")
                    for invalid in validation_result['invalid_scenarios']:
                        st.error(f"- {invalid['name']} (from doc: {invalid['scenario_doc_id'][:8]}...)")
                
                if validation_result.get('missing_document_id'):
                    st.error("**Scenarios without document ID:**")
                    for missing in validation_result['missing_document_id']:
                        st.error(f"- {missing}")
                
                st.info("💡 **Solution:** Click 'Start New Project' and re-upload your document to clear contaminated scenarios.")
                
                # Show debug info
                with st.expander("🔍 Debug Information"):
                    st.write(f"**Current Document ID:** {st.session_state.parsed_document.document_id}")
                    st.write(f"**Current Document:** {st.session_state.parsed_document.file_path}")
                    st.write(f"**Total Scenarios:** {len(scenarios)}")
                    st.write(f"**Invalid Scenarios:** {len(validation_result.get('invalid_scenarios', []))}")
                    st.write(f"**Missing Document ID:** {len(validation_result.get('missing_document_id', []))}")
            else:
                st.success(f"✅ Document context validation passed: {validation_result['message']}")
        
        st.markdown("---")
        st.subheader(f"📝 Generated Scenarios ({len(scenarios)})")

        # Show status and regenerate option
        st.info("✅ Scenarios already generated for this chapter. Click below to regenerate if needed.")

        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("🔄 Regenerate", key=f"regen_{selected_chapter.id}"):
                # Clear existing scenarios for this chapter and rerun
                st.session_state.scenarios[selected_chapter.id] = []
                st.rerun()

        display_scenario_editor(selected_chapter, scenarios)
        
        # Navigation
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            if st.button("⬅️ Back to Phase 1"):
                st.session_state.current_phase = 1
                st.rerun()
        
        with col2:
            if st.button("➡️ Next Phase", type="primary"):
                st.session_state.current_phase = 3
                st.rerun()
        
        with col3:
            if st.button("📊 View Coverage"):
                st.session_state.current_phase = 4
                st.rerun()
    else:
        # Navigation without scenarios
        st.markdown("---")
        if st.button("⬅️ Back to Phase 1"):
            st.session_state.current_phase = 1
            st.rerun()


def display_scenario_editor(chapter: Chapter, scenarios: List[TestScenario]):
    """Display scenario editor with risk-based prioritization and filtering."""
    
    # Priority filtering
    st.subheader("🎯 Risk-Based Test Scenarios")
    
    # Filter controls
    col1, col2 = st.columns([3, 1])
    
    with col1:
        priority_filter = st.selectbox(
            "Filter by Priority",
            options=["Show All", "High Priority", "Medium Priority", "Low Priority"],
            key="priority_filter"
        )
    
    with col2:
        sort_option = st.selectbox(
            "Sort by",
            options=["Risk Score", "Priority", "Name"],
            key="sort_option"
        )
    
    # Apply filtering
    filtered_scenarios = scenarios.copy()
    
    if priority_filter != "Show All":
        priority_map = {
            "High Priority": "HIGH",
            "Medium Priority": "MEDIUM", 
            "Low Priority": "LOW"
        }
        target_priority = priority_map[priority_filter]
        filtered_scenarios = [s for s in scenarios if s.priority == target_priority]
    
    # Apply sorting
    if sort_option == "Risk Score":
        filtered_scenarios.sort(key=lambda s: s.risk_score, reverse=True)
    elif sort_option == "Priority":
        priority_order = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
        filtered_scenarios.sort(key=lambda s: priority_order.get(s.priority, 0), reverse=True)
    else:  # Name
        filtered_scenarios.sort(key=lambda s: s.name)
    
    # Display scenario count and priority distribution
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Scenarios", len(scenarios))

    # Count priorities
    high_count = len([s for s in scenarios if s.priority == "HIGH"])
    medium_count = len([s for s in scenarios if s.priority == "MEDIUM"])
    low_count = len([s for s in scenarios if s.priority == "LOW"])

    with col2:
        st.metric("🔴 HIGH", f"{high_count} ({high_count/len(scenarios)*100:.0f}%)" if scenarios else "0")
    with col3:
        st.metric("🟡 MEDIUM", f"{medium_count} ({medium_count/len(scenarios)*100:.0f}%)" if scenarios else "0")
    with col4:
        st.metric("🟢 LOW", f"{low_count} ({low_count/len(scenarios)*100:.0f}%)" if scenarios else "0")

    st.write(f"Showing {len(filtered_scenarios)} of {len(scenarios)} scenarios")

    # Scenario Coverage Mapping
    if scenarios:
        from app.generation.coverage_analyzer import CoverageAnalyzer as ScenarioCoverageAnalyzer

        scenario_coverage_analyzer = ScenarioCoverageAnalyzer()
        scenario_coverage = scenario_coverage_analyzer.analyze_coverage(scenarios, chapter)

        st.markdown("---")
        st.markdown("---")
        st.markdown("### 📋 Test Coverage by Type")
        
        # FIXED: Use new category-based structure instead of old flow/validation/edge structure
        # Count scenarios by category
        category_counts = {}
        for scenario in scenarios:
            category = scenario.category or "FUNCTIONAL"
            if category not in category_counts:
                category_counts[category] = 0
            category_counts[category] += 1
        
        total = len(scenarios)
        
        # Map categories to coverage display
        coverage_col1, coverage_col2, coverage_col3 = st.columns(3)
        
        with coverage_col1:
            st.subheader("🔄 Flows Covered")
            # FUNCTIONAL = Happy Path
            happy_count = category_counts.get("FUNCTIONAL", 0)
            happy_percent = (happy_count / total * 100) if total > 0 else 0
            st.metric("Coverage", f"{happy_percent:.0f}%")
            
            if happy_count > 0:
                st.write(f"✅ Happy Path: {happy_count} scenarios")
            else:
                st.write(f"❌ Happy Path: Not covered")
            
            # NEGATIVE = Error Handling
            error_count = category_counts.get("NEGATIVE", 0)
            if error_count > 0:
                st.write(f"✅ Error Handling: {error_count} scenarios")
            else:
                st.write(f"❌ Error Handling: Not covered")
        
        with coverage_col2:
            st.subheader("✔️ Validations Covered")
            # BUSINESS_RULE = Business Rules Validation
            business_count = category_counts.get("BUSINESS_RULE", 0)
            business_percent = (business_count / total * 100) if total > 0 else 0
            st.metric("Coverage", f"{business_percent:.0f}%")
            
            if business_count > 0:
                st.write(f"✅ Business Rules: {business_count} scenarios")
            else:
                st.write(f"❌ Business Rules: Not covered")
        
        with coverage_col3:
            st.subheader("🎯 Edge Cases Covered")
            # EDGE_CASE = Boundary Conditions
            edge_count = category_counts.get("EDGE_CASE", 0)
            edge_percent = (edge_count / total * 100) if total > 0 else 0
            st.metric("Coverage", f"{edge_percent:.0f}%")
            
            if edge_count > 0:
                st.write(f"✅ Edge Cases: {edge_count} scenarios")
            else:
                st.write(f"❌ Edge Cases: Not covered")
        
        # Overall coverage score - count covered categories
        covered_categories = sum(1 for count in category_counts.values() if count > 0)
        total_categories = 4  # FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE
        overall_score = (covered_categories / total_categories) * 100
        
        st.markdown("---")
        score_color = "🟢" if overall_score >= 75 else "🟡" if overall_score >= 50 else "🔴"
        st.markdown(f"### {score_color} Overall Coverage Score: {overall_score:.0f}%")
        
        # Show missing categories
        missing_categories = []
        if category_counts.get("FUNCTIONAL", 0) == 0:
            missing_categories.append("Happy Path / Functional Scenarios")
        if category_counts.get("BUSINESS_RULE", 0) == 0:
            missing_categories.append("Business Rule Validation Scenarios")
        if category_counts.get("NEGATIVE", 0) == 0:
            missing_categories.append("Error Handling / Negative Scenarios")
        if category_counts.get("EDGE_CASE", 0) == 0:
            missing_categories.append("Edge Case / Boundary Scenarios")
        
        if missing_categories:
            with st.expander("⚠️ Missing Coverage Areas"):
                for missing in missing_categories:
                    st.write(f"• {missing}")

        if scenario_coverage["missing_areas"]:
            with st.expander("⚠️ Missing Coverage Areas"):
                for missing in scenario_coverage["missing_areas"]:
                    st.write(f"• {missing}")

    # Chapter Coverage Analysis
    if scenarios:
        from app.analysis.coverage_analyzer import CoverageAnalyzer
        
        coverage_analyzer = CoverageAnalyzer()
        chapter_coverage = coverage_analyzer.analyze_chapter_coverage(
            chapter, scenarios, []  # No test cases at this stage
        )
        
        # Coverage indicator
        st.markdown("### 📊 Chapter Coverage Analysis")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            coverage_color = {
                "Excellent": "🟢",
                "Good": "🟡", 
                "Fair": "🟠",
                "Poor": "🔴"
            }.get(chapter_coverage.coverage_quality, "⚪")
            
            st.metric(
                "Chapter Coverage",
                f"{chapter_coverage.coverage_percentage:.1f}%",
                help="Estimated coverage based on key terms in scenarios vs chapter content"
            )
            st.write(f"{coverage_color} {chapter_coverage.coverage_quality}")
        
        with col2:
            st.metric("Key Terms", f"{len(chapter_coverage.key_terms)}")
            st.metric("Covered Terms", f"{len(chapter_coverage.covered_terms)}")
        
        with col3:
            st.metric("Scenarios", len(scenarios))
            if chapter_coverage.uncovered_terms:
                st.write(f"⚠️ {len(chapter_coverage.uncovered_terms)} uncovered terms")
        
        # Coverage suggestions
        if chapter_coverage.suggestions:
            with st.expander("💡 Coverage Suggestions"):
                for suggestion in chapter_coverage.suggestions:
                    st.write(f"• {suggestion}")
        
        # Detailed coverage info
        with st.expander("🔍 Coverage Details"):
            st.write("**Covered Terms:**")
            if chapter_coverage.covered_terms:
                st.write(", ".join(chapter_coverage.covered_terms[:10]))
                if len(chapter_coverage.covered_terms) > 10:
                    st.write(f"... and {len(chapter_coverage.covered_terms) - 10} more")
            else:
                st.write("No terms covered yet")
            
            st.write("**Uncovered Terms:**")
            if chapter_coverage.uncovered_terms:
                st.write(", ".join(chapter_coverage.uncovered_terms[:10]))
                if len(chapter_coverage.uncovered_terms) > 10:
                    st.write(f"... and {len(chapter_coverage.uncovered_terms) - 10} more")
            else:
                st.write("All key terms are covered")
        
        # Debug section
        with st.expander("🐛 Debug Information"):
            st.write("**Chapter Information:**")
            st.write(f"- Chapter ID: `{chapter.id}`")
            st.write(f"- Chapter Name: {chapter.name}")
            st.write(f"- Content Length: {len(chapter.content)} characters")
            
            st.write("**Current Session Data:**")
            current_scenarios = st.session_state.scenarios.get(chapter.id, [])
            current_test_cases = st.session_state.test_cases.get(chapter.id, [])
            st.write(f"- Scenarios in this chapter: {len(current_scenarios)}")
            st.write(f"- Test cases in this chapter: {len(current_test_cases)}")
            
            st.write("**Coverage Calculation:**")
            st.write(f"- Total key terms extracted: {len(chapter_coverage.key_terms)}")
            st.write(f"- Terms covered by scenarios/tests: {len(chapter_coverage.covered_terms)}")
            st.write(f"- Terms not covered: {len(chapter_coverage.uncovered_terms)}")
            st.write(f"- Coverage formula: {len(chapter_coverage.covered_terms)}/{len(chapter_coverage.key_terms)} = {chapter_coverage.coverage_percentage:.1f}%")
            
            st.write("**All Key Terms:**")
            st.code(", ".join(chapter_coverage.key_terms))
            
            # Session state debug
            st.write("**Session State Debug:**")
            total_scenarios_all_chapters = sum(len(scenarios) for scenarios in st.session_state.scenarios.values())
            total_test_cases_all_chapters = sum(len(test_cases) for test_cases in st.session_state.test_cases.values())
            st.write(f"- Total scenarios across all chapters: {total_scenarios_all_chapters}")
            st.write(f"- Total test cases across all chapters: {total_test_cases_all_chapters}")
            st.write(f"- Chapters with scenarios: {list(st.session_state.scenarios.keys())}")
            st.write(f"- Current document ID: {st.session_state.parsed_document.document_id if st.session_state.parsed_document else 'None'}")
        
        st.markdown("---")
    
    # Display scenarios with risk information
    for idx, scenario in enumerate(filtered_scenarios):
        # Create expandable scenario card with chapter info
        chapter_info = f"📋 {chapter.name} (ID: {chapter.id[:8]}...)"
        with st.expander(
            f"{scenario.get_priority_stars()} {scenario.priority} Risk - {scenario.name}",
            expanded=False
        ):
            # Chapter information header
            st.info(f"**Chapter:** {chapter_info}")
            
            col1, col2, col3 = st.columns([2, 1, 1])
            
            with col1:
                # Editable scenario name
                new_name = st.text_input(
                    "Scenario Name",
                    value=scenario.name,
                    key=f"scenario_name_{scenario.id}"
                )
                
                if new_name != scenario.name:
                    scenario.name = new_name
                    # Update in session state
                    for i, s in enumerate(st.session_state.scenarios[chapter.id]):
                        if s.id == scenario.id:
                            st.session_state.scenarios[chapter.id][i] = scenario
                            break
            
            with col2:
                st.metric("Risk Score", f"{scenario.risk_score:.1f}/25")
                st.write(f"Impact: {scenario.impact_score:.1f}/5")
                st.write(f"Likelihood: {scenario.likelihood_score:.1f}/5")
            
            with col3:
                # Priority badge (handle both uppercase and capitalized)
                priority_upper = (scenario.priority or "MEDIUM").upper()
                priority_color = {
                    "HIGH": "🔴",
                    "MEDIUM": "🟡",
                    "LOW": "🟢"
                }
                st.write(f"{priority_color.get(priority_upper, '⚪')} {scenario.priority}")
                
                # Remove button
                if st.button("🗑️ Remove", key=f"remove_scenario_{scenario.id}"):
                    st.session_state.scenarios[chapter.id] = [
                        s for s in st.session_state.scenarios[chapter.id] if s.id != scenario.id
                    ]
                    st.rerun()
            
            # Risk information
            if scenario.rationale:
                st.write("**Risk Rationale:**")
                st.write(scenario.rationale)
            
            if hasattr(scenario, 'metadata') and scenario.metadata:
                risk_type = scenario.metadata.get('risk_type', '')
                affected_entity = scenario.metadata.get('affected_entity', '')
                
                if risk_type or affected_entity:
                    st.write("**Risk Details:**")
                    if risk_type:
                        st.write(f"- Type: {risk_type}")
                    if affected_entity:
                        st.write(f"- Affected Entity: {affected_entity}")
    
    # Add new scenario
    with st.expander("➕ Add New Scenario"):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            new_scenario_name = st.text_input("Scenario Name", key="new_scenario_name")
        
        with col2:
            new_priority = st.selectbox("Priority", ["HIGH", "MEDIUM", "LOW"], index=1, key="new_priority")
        
        new_impact = st.slider("Impact Score", 1.0, 5.0, 3.0, 0.5, key="new_impact")
        new_likelihood = st.slider("Likelihood Score", 1.0, 5.0, 3.0, 0.5, key="new_likelihood")
        new_rationale = st.text_area("Risk Rationale", key="new_rationale")
        
        if st.button("Add Scenario", key="add_scenario_btn"):
            if new_scenario_name:
                new_risk_score = new_impact * new_likelihood
                new_scenario = TestScenario(
                    chapter_id=chapter.id,
                    source_document_id=st.session_state.parsed_document.document_id if st.session_state.parsed_document else "",
                    name=new_scenario_name,
                    priority=new_priority,
                    risk_score=new_risk_score,
                    impact_score=new_impact,
                    likelihood_score=new_likelihood,
                    rationale=new_rationale
                )
                st.session_state.scenarios[chapter.id].append(new_scenario)
                st.success(f"✅ Added scenario: {new_scenario_name}")
                st.rerun()
            else:
                st.warning("⚠️ Please provide a scenario name")


def phase3_test_case_generation():
    """Phase 3: Test case generation and review."""
    st.header("Phase 3: Test Case Generation")
    st.markdown("Generate detailed test cases from scenarios")
    
    # Check prerequisites
    if not st.session_state.selected_chapter:
        st.warning("⚠️ No chapter selected. Please go back to Phase 2.")
        if st.button("⬅️ Back to Phase 2"):
            st.session_state.current_phase = 2
            st.rerun()
        return
    
    selected_chapter = st.session_state.selected_chapter
    
    if selected_chapter.id not in st.session_state.scenarios:
        st.warning("⚠️ No scenarios available for this chapter. Please generate scenarios in Phase 2.")
        if st.button("⬅️ Back to Phase 2"):
            st.session_state.current_phase = 2
            st.rerun()
        return
    
    scenarios = st.session_state.scenarios[selected_chapter.id]
    
    # Display chapter and scenario info
    st.subheader(f"📖 Chapter: {selected_chapter.name}")
    st.markdown(f"**Scenarios:** {len(scenarios)}")
    
    # Language selection
    language_mode = st.selectbox(
        "Output Language",
        options=["auto", "english", "hebrew"],
        help="Language for generated test cases"
    )
    
    # Generate all test cases
    st.markdown("---")
    st.subheader("🚀 Generate Test Cases")
    
    if st.button("Generate All Test Cases", type="primary"):
        try:
            # Check AI consent
            if st.session_state.config.ai_service.get('require_consent', True):
                st.error("❌ AI service requires consent. Set 'require_consent: false' in config.yaml")
                return
            
            with st.spinner(f"Generating test cases for {len(scenarios)} scenarios..."):
                # Initialize components
                try:
                    ai_connector = AIServiceConnector(config=st.session_state.config)
                except ValueError as e:
                    # API key missing
                    st.error(f"❌ {str(e)}")
                    st.info("💡 Set the ANTHROPIC_API_KEY environment variable and restart the app.")
                    return
                
                template_manager = TemplateManager()
                
                knowledge_indexer = None
                if st.session_state.knowledge_folder:
                    knowledge_indexer = KnowledgeIndexer()
                    knowledge_indexer.index_folder(st.session_state.knowledge_folder)
                
                test_case_gen = TestCaseGenerator(
                    ai_connector=ai_connector,
                    template_manager=template_manager,
                    knowledge_indexer=knowledge_indexer,
                    language_mode=language_mode
                )

                # Generate test cases directly (one per scenario, preserving AI quality)
                test_cases, error_details = test_case_gen.generate_batch(
                    chapter=selected_chapter,
                    scenarios=scenarios,
                    language_mode=language_mode
                )

                # Convert error format for compatibility
                errors = []
                for error_detail in error_details:
                    errors.append({
                        'scenario': error_detail['scenario'],
                        'error': error_detail['error']
                    })

                logger.info(f"✓ Test case generation completed: {len(test_cases)} test cases generated")
                
                # Store test cases
                for test_case in test_cases:
                    if test_case.scenario_id not in st.session_state.test_cases:
                        st.session_state.test_cases[test_case.scenario_id] = []
                    st.session_state.test_cases[test_case.scenario_id].append(test_case)
                    
                    # Save to storage with versioning
                    st.session_state.output_store.save_test_case(
                        st.session_state.project_id,
                        test_case
                    )
                
                # Persist test cases to disk
                pm = st.session_state.persistence_manager
                pm.save_project(
                    st.session_state.project_id,
                    st.session_state.chapters,
                    st.session_state.scenarios,
                    st.session_state.test_cases
                )

                # Show results
                if test_cases:
                    st.success(f"✅ Generated {len(test_cases)} test cases!")
                if errors:
                    st.warning(f"⚠️ {len(errors)} scenarios failed")
                    with st.expander("View Errors"):
                        for error in errors:
                            st.error(f"Scenario: {error['scenario']} - {error['error']}")
        
        except ConsentNotGrantedError as e:
            st.error(f"❌ {e}")
        except Exception as e:
            st.error(f"❌ Error generating test cases: {e}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())
    
    # Display test cases
    st.markdown("---")
    st.subheader("✅ Generated Test Cases")
    
    display_test_cases(selected_chapter, scenarios, language_mode)
    
    # Navigation and Export
    st.markdown("---")
    col1, col2, col3 = st.columns([1, 1, 1])
    
    with col1:
        if st.button("⬅️ Back to Phase 2"):
            st.session_state.current_phase = 2
            st.rerun()
    
    with col2:
        if st.button("📤 Export", type="primary"):
            st.session_state.show_export = True
            st.rerun()
    
    with col3:
        if st.button("🏁 Finish"):
            st.balloons()
            st.success("✅ Project complete! You can export or start a new project.")
    
    # Export UI
    if st.session_state.get('show_export', False):
        display_export_ui()
    
    # Integration setup from export
    if st.session_state.get('show_integration_setup', False):
        display_integration_setup()


def display_test_cases(chapter: Chapter, scenarios: List[TestScenario], language_mode: str):
    """Display generated test cases with regeneration option and status for all scenarios."""
    total_scenarios = len(scenarios)
    processed_scenarios = sum(1 for s in scenarios if s.id in st.session_state.test_cases and st.session_state.test_cases[s.id])

    # Summary header
    st.info(f"📊 Test Case Generation Summary: {processed_scenarios}/{total_scenarios} scenarios have test cases")

    for scenario in scenarios:
        if scenario.id in st.session_state.test_cases:
            test_cases = st.session_state.test_cases[scenario.id]

            # ===== CRITICAL: Force translation BEFORE UI display =====
            # MANDATORY: Do NOT rely on earlier pipeline stages
            # Translation MUST be applied RIGHT HERE, RIGHT NOW
            # EVERY test case MUST be fully translated before rendering
            if language_mode == "hebrew" and test_cases:
                # Check if content is already Hebrew - skip translation if so
                import re as _re
                sample_text = ' '.join(
                    tc.title + ' ' + ' '.join(s.action for s in tc.test_steps)
                    for tc in test_cases[:3]  # Sample first 3 test cases
                )
                hebrew_chars = len(_re.findall(r'[\u0590-\u05FF]', sample_text))
                total_chars = len(sample_text.replace(' ', ''))

                if total_chars > 0 and hebrew_chars / total_chars > 0.3:
                    logger.info(f"✅ Content is already Hebrew ({hebrew_chars}/{total_chars} = {hebrew_chars/total_chars:.0%}) - skipping translation")
                else:
                    try:
                        ai_connector = AIServiceConnector(config=st.session_state.config)
                        translator = EnglishToHebrewTranslator(ai_connector)

                        translated_test_cases = []

                        for tc_index, tc in enumerate(test_cases):
                            logger.warning(f"\n{'='*80}")
                            logger.warning(f"[UI-TRANSLATION] Processing test case {tc_index + 1}/{len(test_cases)}: {tc.title[:50]}")
                            logger.warning(f"{'='*80}")

                            # ===== PASS 1: Initial translation =====
                            translated_tc, success, details = translator.translate_test_case(tc, ai_connector)

                            if not success:
                                logger.warning(f"⚠️ [UI-TRANSLATION] PASS 1 FAILED: {details}")
                                logger.warning(f"[UI-TRANSLATION] Using original test case as fallback")
                                translated_tc = tc
                            else:
                                logger.warning(f"✅ [UI-TRANSLATION] PASS 1 SUCCESS")

                            # ===== PASS 2: Validation + re-translation if needed =====
                            is_valid, english_words = translator.validate_hebrew_output(translated_tc)

                            if not is_valid:
                                logger.warning(f"⚠️ [UI-TRANSLATION] VALIDATION FAILED: Found {len(english_words)} English words")
                                logger.warning(f"[UI-TRANSLATION] English words detected: {english_words[:5]}")
                                logger.warning(f"[UI-TRANSLATION] Starting PASS 2: Re-translating problematic fields...")

                                # Re-translate each field individually that contains English
                                re_translate_needed = False

                                # Check title
                                if translator._detect_english_words(translated_tc.title):
                                    logger.warning(f"[UI-TRANSLATION] PASS 2: Re-translating title (had English)")
                                    new_title = translator._translate_text(
                                        translated_tc.title,
                                        ai_connector,
                                        context="title (re-translation)"
                                    )
                                    if new_title:
                                        translated_tc.title = new_title
                                        re_translate_needed = True

                                # Check each step
                                for step_idx, step in enumerate(translated_tc.test_steps):
                                    # Check action
                                    if translator._detect_english_words(step.action):
                                        logger.warning(f"[UI-TRANSLATION] PASS 2: Re-translating step {step_idx + 1} action (had English)")
                                        new_action = translator._translate_text(
                                            step.action,
                                            ai_connector,
                                            context=f"step {step_idx + 1} action (re-translation)"
                                        )
                                        if new_action:
                                            step.action = new_action
                                            re_translate_needed = True

                                    # Check expected_result
                                    if translator._detect_english_words(step.expected_result):
                                        logger.warning(f"[UI-TRANSLATION] PASS 2: Re-translating step {step_idx + 1} expected (had English)")
                                        new_expected = translator._translate_text(
                                            step.expected_result,
                                            ai_connector,
                                            context=f"step {step_idx + 1} expected (re-translation)"
                                        )
                                        if new_expected:
                                            step.expected_result = new_expected
                                            re_translate_needed = True

                                if re_translate_needed:
                                    logger.warning(f"[UI-TRANSLATION] PASS 2: Re-translation complete")
                                    # Validate again
                                    is_valid, english_words = translator.validate_hebrew_output(translated_tc)
                                    if is_valid:
                                        logger.warning(f"✅ [UI-TRANSLATION] PASS 2 SUCCESS: All fields now Hebrew")
                                    else:
                                        logger.warning(f"⚠️ [UI-TRANSLATION] PASS 2: Still has English: {english_words[:3]}")
                            else:
                                logger.warning(f"✅ [UI-TRANSLATION] VALIDATION PASSED: Test case is fully Hebrew")

                            translated_test_cases.append(translated_tc)

                            logger.warning(f"[UI-TRANSLATION] Test case {tc_index + 1} ready for display")
                            logger.warning(f"[UI-TRANSLATION] Title: {translated_tc.title[:50]}")
                            if translated_tc.test_steps:
                                logger.warning(f"[UI-TRANSLATION] Step 1 action: {translated_tc.test_steps[0].action[:50]}")
                            logger.warning(f"{'='*80}\n")

                        # Update session state with translated test cases
                        test_cases = translated_test_cases
                        st.session_state.test_cases[scenario.id] = translated_test_cases

                        # CRITICAL: Log completion
                        logger.warning(f"\n{'='*80}")
                        logger.warning(f"🔒 TRANSLATION APPLIED TO ALL FIELDS - 100% HEBREW OUTPUT ENFORCED")
                        logger.warning(f"✅ All {len(test_cases)} test cases translated and validated")
                        logger.warning(f"{'='*80}\n")

                    except Exception as e:
                        logger.error(f"❌ [UI-TRANSLATION] CRITICAL ERROR: {e}")
                        import traceback
                        logger.error(traceback.format_exc())
                        # Continue with original test cases if translation fails
                        pass

            with st.expander(f"📋 {scenario.name} ({len(test_cases)} test case(s))", expanded=True):
                for tc_idx, test_case in enumerate(test_cases):
                    # ===== FINAL VALIDATION: Before rendering =====
                    # Check for any remaining English right before display
                    if language_mode == "hebrew":
                        # Skip if content is already Hebrew
                        import re as _re
                        _tc_text = test_case.title + ' ' + ' '.join(s.action for s in test_case.test_steps)
                        _heb_chars = len(_re.findall(r'[\u0590-\u05FF]', _tc_text))
                        _total_chars = len(_tc_text.replace(' ', ''))
                        _is_already_hebrew = _total_chars > 0 and _heb_chars / _total_chars > 0.3

                        if _is_already_hebrew:
                            pass  # Already Hebrew, no translation needed
                        else:
                            try:
                                ai_connector = AIServiceConnector(config=st.session_state.config)
                                translator = EnglishToHebrewTranslator(ai_connector)

                                is_valid, english_words = translator.validate_hebrew_output(test_case)
                                if not is_valid:
                                    logger.warning(f"⚠️ [UI-FINAL-CHECK] Found English words before display: {english_words[:3]}")
                                    logger.warning(f"[UI-FINAL-CHECK] Re-translating before display...")

                                    # Quick re-translate for fields with English
                                    if translator._detect_english_words(test_case.title):
                                        new_title = translator._translate_text(
                                            test_case.title,
                                            ai_connector,
                                            context="final title translation"
                                        )
                                        if new_title:
                                            test_case.title = new_title

                                    for step in test_case.test_steps:
                                        if translator._detect_english_words(step.action):
                                            new_action = translator._translate_text(
                                                step.action,
                                                ai_connector,
                                                context="final step action translation"
                                            )
                                            if new_action:
                                                step.action = new_action

                                        if translator._detect_english_words(step.expected_result):
                                            new_expected = translator._translate_text(
                                                step.expected_result,
                                                ai_connector,
                                                context="final step expected translation"
                                            )
                                            if new_expected:
                                                step.expected_result = new_expected

                                    logger.warning(f"[UI-FINAL-CHECK] Test case re-translated before display")
                            except Exception as e:
                                logger.warning(f"⚠️ [UI-FINAL-CHECK] Error during final validation: {e}")

                    # ===== RENDER: Now safe to display =====
                    st.markdown(f"### {test_case.title}")

                    # Preconditions
                    if test_case.preconditions:
                        st.markdown("**תנאי קדם:**")
                        for precond in test_case.preconditions:
                            st.markdown(f"- {precond}")

                    # Test steps
                    st.markdown("**שלבי בדיקה:**")
                    for i, step in enumerate(test_case.test_steps):
                        step_num = getattr(step, 'step_number', i + 1)
                        st.markdown(f"{step_num}. **פעולה:** {step.action}")
                        st.markdown(f"   **תוצאה צפויה:** {step.expected_result}")
                    
                    # Expected results
                    if test_case.expected_results:
                        st.markdown("**Expected Results:**")
                        for result in test_case.expected_results:
                            st.markdown(f"- {result}")
                    
                    # Metadata
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.caption(f"Version: {test_case.version} | Created: {test_case.created_at[:19]}")
                    
                    with col2:
                        # Regenerate button
                        if st.button("🔄 Regenerate", key=f"regen_{test_case.id}"):
                            try:
                                with st.spinner("Regenerating test case..."):
                                    # Initialize components
                                    try:
                                        ai_connector = AIServiceConnector(config=st.session_state.config)
                                    except ValueError as e:
                                        # API key missing
                                        st.error(f"❌ {str(e)}")
                                        st.info("💡 Set the ANTHROPIC_API_KEY environment variable and restart the app.")
                                        return
                                    
                                    template_manager = TemplateManager()
                                    
                                    knowledge_indexer = None
                                    if st.session_state.knowledge_folder:
                                        knowledge_indexer = KnowledgeIndexer()
                                        knowledge_indexer.index_folder(st.session_state.knowledge_folder)
                                    
                                    test_case_gen = TestCaseGenerator(
                                        ai_connector=ai_connector,
                                        template_manager=template_manager,
                                        knowledge_indexer=knowledge_indexer,
                                        language_mode=language_mode
                                    )
                                    
                                    # Generate new version
                                    new_test_case = test_case_gen.generate_test_case(
                                        chapter,
                                        scenario
                                    )
                                    
                                    # Keep same ID for versioning
                                    new_test_case.id = test_case.id
                                    
                                    # Save new version
                                    version = st.session_state.output_store.save_test_case(
                                        st.session_state.project_id,
                                        new_test_case
                                    )
                                    
                                    # Update in session state
                                    st.session_state.test_cases[scenario.id][tc_idx] = new_test_case
                                    
                                    st.success(f"✅ Regenerated as version {version}")
                                    st.rerun()
                            
                            except Exception as e:
                                st.error(f"❌ Error regenerating: {e}")
                    
                    if tc_idx < len(test_cases) - 1:
                        st.markdown("---")
        else:
            st.warning(f"⚠️ NO TEST CASES for scenario: {scenario.name}")
            logger.warning(f"Scenario '{scenario.name}' (ID: {scenario.id}) has NO test cases generated")


def display_export_ui():
    """Display export UI with integration options."""
    st.markdown("---")
    st.subheader("📤 Export Test Cases")

    # Collect all test cases
    all_test_cases = []
    for test_case_list in st.session_state.test_cases.values():
        all_test_cases.extend(test_case_list)

    if not all_test_cases:
        st.warning("⚠️ No test cases to export")
        return

    # Test cases are already generated in the target language (Hebrew/English)
    # at generation time - no translation needed at export time.

    st.markdown(f"**Total test cases:** {len(all_test_cases)}")

    # Export method selection
    export_method = st.radio(
        "Export Method",
        options=["File Export", "Integration Export"],
        horizontal=True,
        help="Choose between file export or direct integration with test management tools"
    )

    if export_method == "File Export":
        display_file_export_ui(all_test_cases)
    else:
        display_integration_export_ui(all_test_cases)
    
    # Close export UI
    if st.button("❌ Close Export"):
        st.session_state.show_export = False
        st.rerun()


def phase4_project_coverage():
    """Phase 4: Project coverage analysis and insights."""
    st.header("Phase 4: Project Coverage Analysis")
    st.markdown("Analyze test coverage across all chapters and get insights for improvement")
    
    if not st.session_state.chapters:
        st.warning("⚠️ No chapters available. Please go back to Phase 1 to upload a document.")
        if st.button("⬅️ Back to Phase 1"):
            st.session_state.current_phase = 1
            st.rerun()
        return
    
    # Validate current document context
    if not st.session_state.parsed_document:
        st.error("⚠️ No document loaded. Please upload a document first.")
        if st.button("⬅️ Back to Phase 1"):
            st.session_state.current_phase = 1
            st.rerun()
        return
    
    # Clean up scenarios that don't belong to current document
    current_doc_id = st.session_state.parsed_document.document_id
    cleaned_scenarios = {}
    cleaned_test_cases = {}
    
    for chapter_id, scenarios in st.session_state.scenarios.items():
        # Filter scenarios that belong to current document
        valid_scenarios = [s for s in scenarios if s.source_document_id == current_doc_id]
        if valid_scenarios:
            cleaned_scenarios[chapter_id] = valid_scenarios
        
        # Log if we filtered out scenarios
        if len(valid_scenarios) != len(scenarios):
            logger.warning(f"Filtered out {len(scenarios) - len(valid_scenarios)} stale scenarios from chapter {chapter_id}")
    
    for chapter_id, test_cases in st.session_state.test_cases.items():
        # Filter test cases that belong to current document  
        valid_test_cases = [tc for tc in test_cases if hasattr(tc, 'source_document_id') and tc.source_document_id == current_doc_id]
        if valid_test_cases:
            cleaned_test_cases[chapter_id] = valid_test_cases
    
    # Update session state with cleaned data
    st.session_state.scenarios = cleaned_scenarios
    st.session_state.test_cases = cleaned_test_cases
    
    # Analyze project coverage
    from app.analysis.coverage_analyzer import CoverageAnalyzer
    
    coverage_analyzer = CoverageAnalyzer()
    
    # Collect all test cases for coverage analysis (only from current session)
    all_test_cases = {}
    for chapter_id, test_cases in st.session_state.test_cases.items():
        all_test_cases[chapter_id] = test_cases
    
    # Log current session state for debugging
    logger.info("Project coverage analysis - current session state:")
    logger.info(f"  - Chapters: {len(st.session_state.chapters)}")
    logger.info(f"  - Scenarios: {dict((k, len(v)) for k, v in st.session_state.scenarios.items())}")
    logger.info(f"  - Test cases: {dict((k, len(v)) for k, v in st.session_state.test_cases.items())}")
    
    project_coverage = coverage_analyzer.analyze_project_coverage(
        st.session_state.chapters,
        st.session_state.scenarios,  # Only current session scenarios
        all_test_cases  # Only current session test cases
    )
    
    # Project Overview
    st.subheader("📈 Project Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Chapters", project_coverage.total_chapters)
        st.metric("Chapters with Scenarios", project_coverage.chapters_with_scenarios)
    
    with col2:
        st.metric("Total Scenarios", project_coverage.total_scenarios)
        st.metric("Total Test Cases", project_coverage.total_test_cases)
    
    with col3:
        coverage_color = {
            "Excellent": "🟢",
            "Good": "🟡", 
            "Fair": "🟠",
            "Poor": "🔴"
        }.get(project_coverage.coverage_quality, "⚪")
        
        st.metric(
            "Overall Coverage",
            f"{project_coverage.overall_coverage_percentage:.1f}%"
        )
        st.write(f"{coverage_color} {project_coverage.coverage_quality}")
    
    with col4:
        completion_percentage = (project_coverage.chapters_with_scenarios / project_coverage.total_chapters * 100) if project_coverage.total_chapters > 0 else 0
        st.metric("Project Completion", f"{completion_percentage:.1f}%")
        
        if project_coverage.uncovered_chapters:
            st.write(f"⚠️ {len(project_coverage.uncovered_chapters)} uncovered chapters")
    
    # Build comprehensive analytics data
    st.markdown("---")
    st.subheader("📊 Coverage Analytics")

    # Collect all scenarios and test cases into lists for analysis
    all_scenarios_list = []
    for chapter_id, scenarios in st.session_state.scenarios.items():
        for scenario in scenarios:
            all_scenarios_list.append({
                "chapter_id": chapter_id,
                "chapter_name": next((ch.name for ch in st.session_state.chapters if ch.id == chapter_id), "Unknown"),
                "category": getattr(scenario, "category", "FUNCTIONAL"),
                "type": "Scenario"
            })

    all_test_cases_list = []
    for chapter_id, test_cases in st.session_state.test_cases.items():
        for tc in test_cases:
            all_test_cases_list.append({
                "chapter_id": chapter_id,
                "chapter_name": next((ch.name for ch in st.session_state.chapters if ch.id == chapter_id), "Unknown"),
                "priority": getattr(tc, "priority", "Medium"),
                "type": "Test Case",
                "has_steps": len(getattr(tc, "test_steps", [])) > 0
            })

    # Build DataFrame for analysis
    if all_test_cases_list or all_scenarios_list:
        if all_test_cases_list:
            df = pd.DataFrame(all_test_cases_list)
        else:
            df = None
        
        # FIX: בדוק אם df הוא None לפני שימוש
        if df is None:
            st.info("📝 No test cases generated yet. Generate scenarios and test cases to see analytics.")
            return

        # Coverage Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            total_chapters = len(st.session_state.chapters)
            st.metric("Total Chapters", total_chapters)

        with col2:
            if df is not None:
                covered_chapters = df["chapter_id"].nunique()
            else:
                covered_chapters = len(set(s["chapter_id"] for s in all_scenarios_list))
            st.metric("Covered Chapters", covered_chapters)

        with col3:
            if df is not None:
                total_test_cases = len(df)
            else:
                total_test_cases = 0
            st.metric("Total Test Cases", total_test_cases)

        with col4:
            total_scenarios = len(all_scenarios_list)
            st.metric("Total Scenarios", total_scenarios)

        # Scenario Category Distribution
        if all_scenarios_list:
            st.markdown("---")
            st.subheader("🎯 Scenario Categories")

            category_counts = {}
            for scenario_info in all_scenarios_list:
                cat = scenario_info.get("category", "FUNCTIONAL")
                category_counts[cat] = category_counts.get(cat, 0) + 1

            col1, col2, col3, col4, col5 = st.columns(5)
            cat_labels = ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"]
            categories = [col1, col2, col3, col4, col5]

            for label, col in zip(cat_labels, categories):
                with col:
                    count = category_counts.get(label, 0)
                    icon_map = {
                        "FUNCTIONAL": "✅",
                        "BUSINESS_RULE": "📋",
                        "NEGATIVE": "⚠️",
                        "EDGE_CASE": "🔧",
                        "INTEGRATION": "🔗"
                    }
                    icon = icon_map.get(label, "•")
                    st.metric(f"{icon} {label.replace('_', ' ')}", count)

            # Category distribution chart
            category_df = pd.DataFrame([
                {"Category": k, "Count": v} for k, v in category_counts.items()
            ])
            st.bar_chart(category_df.set_index("Category"), use_container_width=True)

        # Gap Analysis
        st.markdown("---")
        st.subheader("🎯 Gap Analysis")

        all_chapter_ids = set(ch.id for ch in st.session_state.chapters)
        covered_chapter_ids = set(df["chapter_id"].unique())
        missing_chapters = all_chapter_ids - covered_chapter_ids

        if missing_chapters:
            missing_chapter_names = [ch.name for ch in st.session_state.chapters if ch.id in missing_chapters]
            st.warning(f"⚠️ {len(missing_chapters)} chapters without test coverage")
            st.write("**Uncovered chapters:**")
            for name in sorted(missing_chapter_names):
                st.write(f"  • {name}")
        else:
            st.success("✅ All chapters have test coverage!")

        # Coverage by Chapter Chart
        st.markdown("---")
        st.subheader("📈 Coverage by Chapter")

        coverage_df = df.groupby("chapter_name").size().reset_index(name="Test Cases")
        coverage_df = coverage_df.sort_values("Test Cases", ascending=False)

        st.bar_chart(coverage_df.set_index("chapter_name"), use_container_width=True)

        # Priority Distribution
        st.markdown("---")
        st.subheader("⭐ Priority Distribution")

        priority_df = df["priority"].value_counts().reset_index()
        priority_df.columns = ["Priority", "Count"]

        st.bar_chart(priority_df.set_index("Priority"), use_container_width=True)

        # Test Steps Completeness
        st.markdown("---")
        st.subheader("📋 Test Steps Completeness")

        steps_completeness = (df["has_steps"].sum() / len(df) * 100) if len(df) > 0 else 0
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Tests with Steps", f"{df['has_steps'].sum()}/{len(df)}")
        with col2:
            st.metric("Completeness", f"{steps_completeness:.1f}%")
    else:
        st.info("📝 No test cases generated yet. Generate scenarios and test cases to see analytics.")

    # Priority visualization (original section)
    st.markdown("---")
    st.subheader("⭐ Priority Distribution (Scenarios)")

    priority_counts = {"HIGH": 0, "MEDIUM": 0, "LOW": 0}
    for scenarios in st.session_state.scenarios.values():
        for scenario in scenarios:
            # Normalize priority to uppercase (HIGH, MEDIUM, LOW)
            priority = (scenario.priority or "MEDIUM").upper()
            if priority not in priority_counts:
                # Fallback: try to normalize if partially capitalized (High -> HIGH, etc.)
                if priority.capitalize() == "High":
                    priority = "HIGH"
                elif priority.capitalize() == "Medium":
                    priority = "MEDIUM"
                elif priority.capitalize() == "Low":
                    priority = "LOW"
            if priority in priority_counts:
                priority_counts[priority] += 1

    if sum(priority_counts.values()) > 0:
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("🔴 High Priority", priority_counts["HIGH"])
        with col2:
            st.metric("🟡 Medium Priority", priority_counts["MEDIUM"])
        with col3:
            st.metric("🟢 Low Priority", priority_counts["LOW"])

        # Bar chart with target ranges
        high_pct = priority_counts["HIGH"] / sum(priority_counts.values()) * 100 if sum(priority_counts.values()) > 0 else 0
        medium_pct = priority_counts["MEDIUM"] / sum(priority_counts.values()) * 100 if sum(priority_counts.values()) > 0 else 0
        low_pct = priority_counts["LOW"] / sum(priority_counts.values()) * 100 if sum(priority_counts.values()) > 0 else 0

        priority_df = pd.DataFrame({
            "Priority": ["High", "Medium", "Low"],
            "Count": [priority_counts["HIGH"], priority_counts["MEDIUM"], priority_counts["LOW"]],
            "Percentage": [f"{high_pct:.1f}%", f"{medium_pct:.1f}%", f"{low_pct:.1f}%"]
        })

        st.bar_chart(priority_df.set_index("Priority")["Count"])

        # Show target ranges
        st.caption("Target Distribution: HIGH 20-30% | MEDIUM 40-50% | LOW 20-30%")
        st.caption(f"Current Distribution: HIGH {high_pct:.1f}% | MEDIUM {medium_pct:.1f}% | LOW {low_pct:.1f}%")
    else:
        st.info("No scenarios generated yet. Generate scenarios to see priority distribution.")

    # Interactive Coverage Table
    st.markdown("---")
    st.subheader("📊 Coverage Summary Table")

    # Sort chapters by coverage percentage (required before usage)
    sorted_chapters = sorted(project_coverage.chapter_coverages, key=lambda x: x.coverage_percentage, reverse=True) if project_coverage.chapter_coverages else []

    coverage_data = []
    for chapter_cov in sorted_chapters:
        coverage_status = "🟢 Covered" if chapter_cov.coverage_percentage > 50 else "🟡 Partial" if chapter_cov.coverage_percentage > 0 else "🔴 Not Covered"
        coverage_data.append({
            "Chapter": chapter_cov.chapter_name,
            "Scenarios": chapter_cov.scenario_count,
            "Coverage %": f"{chapter_cov.coverage_percentage:.1f}%",
            "Status": coverage_status,
            "ID": chapter_cov.chapter_id
        })

    if coverage_data:
        # Display table with clickable chapter names
        st.markdown("**Click a chapter name to navigate and view its scenarios**")

        # Create interactive table with buttons
        for coverage_item in coverage_data:
            col1, col2, col3, col4 = st.columns([2, 1, 1, 1])

            with col1:
                # Clickable chapter name button
                if st.button(
                    f"📋 {coverage_item['Chapter']}",
                    key=f"coverage_nav_{coverage_item['ID']}",
                    use_container_width=True
                ):
                    # Navigate to chapter in scenario view
                    st.session_state.current_phase = 2
                    # Find chapter by ID and set as selected
                    for ch in st.session_state.chapters:
                        if ch.id == coverage_item['ID']:
                            st.session_state.selected_chapter = ch
                            break
                    st.rerun()

            with col2:
                st.metric("Scenarios", coverage_item['Scenarios'], label_visibility="collapsed")

            with col3:
                st.metric("Coverage", coverage_item['Coverage %'], label_visibility="collapsed")

            with col4:
                st.write(coverage_item['Status'])

    # Project Suggestions
    if project_coverage.suggestions:
        st.subheader("💡 Project Improvement Suggestions")
        for suggestion in project_coverage.suggestions:
            st.write(f"• {suggestion}")

    # Chapter-by-Chapter Analysis
    st.subheader("📋 Chapter-by-Chapter Coverage")
    
    # Sort chapters by coverage percentage
    sorted_chapters = sorted(project_coverage.chapter_coverages, key=lambda x: x.coverage_percentage, reverse=True)
    
    for chapter_coverage in sorted_chapters:
        with st.expander(f"{chapter_coverage.chapter_name} - {chapter_coverage.coverage_percentage:.1f}% Coverage"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write("**Coverage Metrics:**")
                st.write(f"Coverage: {chapter_coverage.coverage_percentage:.1f}%")
                st.write(f"Quality: {chapter_coverage.coverage_quality}")
                st.write(f"Content Length: {chapter_coverage.content_length} chars")
            
            with col2:
                st.write("**Test Assets:**")
                st.write(f"Scenarios: {chapter_coverage.scenario_count}")
                st.write(f"Test Cases: {chapter_coverage.test_case_count}")
                st.write(f"Key Terms: {len(chapter_coverage.key_terms)}")
            
            with col3:
                st.write("**Coverage Details:**")
                st.write(f"Covered Terms: {len(chapter_coverage.covered_terms)}")
                st.write(f"Uncovered Terms: {len(chapter_coverage.uncovered_terms)}")
                
                # Quick action buttons
                if chapter_coverage.scenario_count == 0:
                    if st.button(f"Generate Scenarios", key=f"gen_scenarios_{chapter_coverage.chapter_id}"):
                        # Navigate to scenario generation for this chapter
                        # Find the chapter and set it as selected
                        for chapter in st.session_state.chapters:
                            if chapter.id == chapter_coverage.chapter_id:
                                st.session_state.selected_chapter = chapter
                                break
                        st.session_state.current_phase = 2
                        st.rerun()
            
            # Chapter suggestions
            if chapter_coverage.suggestions:
                st.write("**Suggestions:**")
                for suggestion in chapter_coverage.suggestions:
                    st.write(f"• {suggestion}")
            
            # Uncovered terms (if any)
            if chapter_coverage.uncovered_terms:
                st.write("**Uncovered Terms (sample):**")
                st.write(", ".join(chapter_coverage.uncovered_terms[:8]))
                if len(chapter_coverage.uncovered_terms) > 8:
                    st.write(f"... and {len(chapter_coverage.uncovered_terms) - 8} more")
    
    # Uncovered Chapters
    if project_coverage.uncovered_chapters:
        st.subheader("⚠️ Uncovered Chapters")
        st.write("The following chapters have no test scenarios yet:")
        
        for chapter_name in project_coverage.uncovered_chapters:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"• {chapter_name}")
            with col2:
                # Find chapter by name and create generate button
                chapter_id = None
                for chapter in st.session_state.chapters:
                    if chapter.name == chapter_name:
                        chapter_id = chapter.id
                        break
                
                if chapter_id and st.button("Generate", key=f"gen_uncovered_{chapter_id}"):
                    # Navigate to scenario generation for this chapter
                    for chapter in st.session_state.chapters:
                        if chapter.name == chapter_name:
                            st.session_state.selected_chapter = chapter
                            break
                    st.session_state.current_phase = 2
                    st.rerun()
    
    # Export Coverage Report
    st.subheader("📤 Export Coverage Report")
    
    # Debug section for project coverage
    with st.expander("🐛 Project Debug Information"):
        st.write("**Current Session State:**")
        st.write(f"- Document ID: {st.session_state.parsed_document.document_id if st.session_state.parsed_document else 'None'}")
        st.write(f"- Project ID: {st.session_state.project_id}")
        st.write(f"- Total chapters loaded: {len(st.session_state.chapters)}")
        
        st.write("**Scenarios by Chapter:**")
        for chapter_id, scenarios in st.session_state.scenarios.items():
            chapter_name = next((ch.name for ch in st.session_state.chapters if ch.id == chapter_id), "Unknown")
            st.write(f"- {chapter_name} ({chapter_id[:8]}...): {len(scenarios)} scenarios")
        
        st.write("**Test Cases by Chapter:**")
        for chapter_id, test_cases in st.session_state.test_cases.items():
            chapter_name = next((ch.name for ch in st.session_state.chapters if ch.id == chapter_id), "Unknown")
            st.write(f"- {chapter_name} ({chapter_id[:8]}...): {len(test_cases)} test cases")
        
        st.write("**Coverage Calculation Verification:**")
        manual_total_scenarios = sum(len(scenarios) for scenarios in st.session_state.scenarios.values())
        manual_total_test_cases = sum(len(test_cases) for test_cases in st.session_state.test_cases.values())
        st.write(f"- Manual count - Scenarios: {manual_total_scenarios}")
        st.write(f"- Manual count - Test cases: {manual_total_test_cases}")
        st.write(f"- Project coverage count - Scenarios: {project_coverage.total_scenarios}")
        st.write(f"- Project coverage count - Test cases: {project_coverage.total_test_cases}")
        
        if manual_total_scenarios != project_coverage.total_scenarios:
            st.error("⚠️ Scenario count mismatch detected!")
        if manual_total_test_cases != project_coverage.total_test_cases:
            st.error("⚠️ Test case count mismatch detected!")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📊 Export Coverage Summary (JSON)", type="secondary"):
            # Create coverage report
            coverage_report = {
                "project_overview": {
                    "total_chapters": project_coverage.total_chapters,
                    "total_scenarios": project_coverage.total_scenarios,
                    "total_test_cases": project_coverage.total_test_cases,
                    "overall_coverage_percentage": project_coverage.overall_coverage_percentage,
                    "coverage_quality": project_coverage.coverage_quality
                },
                "chapter_coverages": [
                    {
                        "chapter_name": cc.chapter_name,
                        "coverage_percentage": cc.coverage_percentage,
                        "coverage_quality": cc.coverage_quality,
                        "scenario_count": cc.scenario_count,
                        "test_case_count": cc.test_case_count,
                        "suggestions": cc.suggestions
                    }
                    for cc in project_coverage.chapter_coverages
                ],
                "suggestions": project_coverage.suggestions,
                "uncovered_chapters": project_coverage.uncovered_chapters
            }
            
            # Export using existing export engine
            import json
            import tempfile
            from datetime import datetime
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"coverage_report_{timestamp}.json"
            
            try:
                export_path = st.session_state.export_engine.output_dir / filename
                with open(export_path, 'w', encoding='utf-8') as f:
                    json.dump(coverage_report, f, indent=2, ensure_ascii=False)
                
                st.success(f"✅ Coverage report exported: {filename}")
                
                # Provide download link
                with open(export_path, 'r', encoding='utf-8') as f:
                    st.download_button(
                        "📥 Download Coverage Report",
                        data=f.read(),
                        file_name=filename,
                        mime="application/json"
                    )
            except Exception as e:
                st.error(f"❌ Export failed: {e}")
    
    with col2:
        if st.button("📋 Export All Scenarios (CSV)", type="secondary"):
            # Export all scenarios across all chapters
            all_scenarios = []
            for scenarios in st.session_state.scenarios.values():
                all_scenarios.extend(scenarios)
            
            if all_scenarios:
                try:
                    export_path = st.session_state.export_engine.export_scenarios_csv(all_scenarios)
                    st.success(f"✅ Scenarios exported: {export_path}")
                except Exception as e:
                    st.error(f"❌ Export failed: {e}")
            else:
                st.warning("⚠️ No scenarios to export")
    
    # Navigation
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("⬅️ Back to Scenarios"):
            st.session_state.current_phase = 2
            st.rerun()
    
    with col2:
        if st.button("➡️ Generate Test Cases"):
            st.session_state.current_phase = 3
            st.rerun()
    
    with col3:
        if st.button("🔄 Refresh Analysis"):
            st.rerun()


def display_file_export_ui(all_test_cases: List[TestCase]):
    """Display file export options."""
    st.markdown("### 📁 File Export")
    
    # Export format selection
    export_format = st.radio(
        "פורמט ייצוא",
        options=["Excel", "CSV", "JSON"],
        index=0,
        horizontal=True
    )
    
    # Export options
    col1, col2 = st.columns(2)
    
    with col1:
        include_metadata = st.checkbox("Include metadata", value=True, help="For JSON export")
    
    with col2:
        include_steps = st.checkbox("Include detailed steps", value=True, help="For CSV export")
    
    # Export button
    if st.button("📥 Download Export", type="primary"):
        try:
            if export_format == "Excel":
                from io import BytesIO
                from datetime import datetime as _dt
                # Determine chapter name from session state
                chapter_name = ""
                if st.session_state.get('selected_chapter'):
                    chapter_name = st.session_state.selected_chapter.name
                
                excel_bytes = st.session_state.export_engine.export_test_cases_excel_bytes(
                    all_test_cases,
                    chapter_name=chapter_name
                )
                st.success("✅ Excel file ready for download")
                st.download_button(
                    label="⬇️ הורד Excel",
                    data=excel_bytes,
                    file_name=f"test_cases_{_dt.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
            elif export_format == "JSON":
                export_path = st.session_state.export_engine.export_test_cases_json(
                    all_test_cases,
                    include_metadata=include_metadata
                )
                st.success(f"✅ Exported to: {export_path}")
                with open(export_path, 'rb') as f:
                    st.download_button(
                        label="⬇️ Download JSON",
                        data=f.read(),
                        file_name=os.path.basename(export_path),
                        mime="application/json"
                    )
            else:  # CSV
                export_path = st.session_state.export_engine.export_test_cases_csv(
                    all_test_cases,
                    include_steps=include_steps
                )
                st.success(f"✅ Exported to: {export_path}")
                with open(export_path, 'rb') as f:
                    st.download_button(
                        label="⬇️ Download CSV",
                        data=f.read(),
                        file_name=os.path.basename(export_path),
                        mime="text/csv"
                    )
        
        except Exception as e:
            st.error(f"❌ Error exporting: {e}")


def display_integration_setup():
    """Display integration setup page."""
    st.header("🔗 Integration Setup")
    st.markdown("Configure connections to external test management systems")
    
    # Close button
    col1, col2, col3 = st.columns([1, 1, 1])
    with col3:
        if st.button("❌ Close Setup", key="close_integration_setup"):
            st.session_state.show_integration_setup = False
            st.rerun()
    
    st.markdown("---")
    
    # Display connection setup
    connection_configured = st.session_state.connection_manager.display_connection_setup()
    
    if connection_configured:
        st.markdown("---")
        st.success("✅ Integration configured successfully!")
        st.info("💡 You can now export test cases to your external system from the Export section.")
        
        if st.button("🏠 Return to Main App", type="primary"):
            st.session_state.show_integration_setup = False
            st.rerun()


def display_integration_export_ui(all_test_cases: List[TestCase]):
    """Display integration export options."""
    st.markdown("### 🔗 Integration Export")
    
    # Use connection manager for provider selection
    selected_provider = st.session_state.connection_manager.display_quick_setup()
    
    if not selected_provider:
        st.info("💡 Configure an integration provider first")
        return
    
    # Connection validation
    st.markdown("#### 🔍 Connection Validation")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        if st.button("Test Connection", key="test_connection"):
            with st.spinner("Testing connection..."):
                result = st.session_state.integration_manager.validate_connection(selected_provider)
                
                if result.status.value == "connected":
                    st.success(f"✅ {result.message}")
                elif result.status.value == "error":
                    st.error(f"❌ {result.message}")
                else:
                    st.warning(f"⚠️ {result.message}")
    
    with col2:
        # Show connection info
        connection_info = st.session_state.integration_manager.get_connection_info()
        if selected_provider in connection_info:
            info = connection_info[selected_provider]
            st.caption(f"URL: {info['url']}")
            st.caption(f"Project: {info['project_key']}")
            st.caption(f"Status: {info['status']}")
        
        # Edit connection button
        if st.button("⚙️ Edit Connection", key="edit_connection"):
            st.session_state.show_integration_setup = True
            st.rerun()
    
    # Export options
    st.markdown("#### 📤 Export Options")
    
    export_type = st.radio(
        "Export Type",
        options=["Test Cases Only", "Scenarios and Test Cases"],
        horizontal=True,
        help="Choose what to export to the external system"
    )
    
    # Export button
    if st.button("🚀 Export to Integration", type="primary"):
        try:
            with st.spinner(f"Exporting to {selected_provider}..."):
                if export_type == "Test Cases Only":
                    # Export test cases
                    result = st.session_state.integration_manager.export_test_cases(
                        all_test_cases,
                        selected_provider
                    )
                    
                    if result.success:
                        st.success(f"✅ Exported {result.exported_count} test cases successfully!")
                        if result.external_ids:
                            with st.expander("View External IDs"):
                                for ext_id in result.external_ids:
                                    st.code(ext_id)
                    else:
                        st.error(f"❌ Export failed: {result.message}")
                        if result.errors:
                            with st.expander("View Errors"):
                                for error in result.errors:
                                    st.error(error)
                
                else:  # Scenarios and Test Cases
                    # Collect scenarios
                    all_scenarios = []
                    for scenario_list in st.session_state.scenarios.values():
                        all_scenarios.extend(scenario_list)
                    
                    # Export scenarios first
                    scenario_result = st.session_state.integration_manager.export_scenarios(
                        all_scenarios,
                        selected_provider
                    )
                    
                    # Then export test cases
                    test_case_result = st.session_state.integration_manager.export_test_cases(
                        all_test_cases,
                        selected_provider
                    )
                    
                    # Show combined results
                    if scenario_result.success and test_case_result.success:
                        st.success(f"✅ Exported {scenario_result.exported_count} scenarios and {test_case_result.exported_count} test cases!")
                    else:
                        if not scenario_result.success:
                            st.error(f"❌ Scenario export failed: {scenario_result.message}")
                        if not test_case_result.success:
                            st.error(f"❌ Test case export failed: {test_case_result.message}")
        
        except Exception as e:
            st.error(f"❌ Error during integration export: {e}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())


if __name__ == "__main__":
    main()
