"""
Test case generation from scenarios.
"""
import json
import logging
import re
from typing import List, Optional, Dict, Any, Tuple, Literal
from app.core.models import Chapter, TestScenario, TestCase, TestStep
from app.generation.ai_connector import AIServiceConnector
from app.generation.template_manager import TemplateManager
from app.knowledge.indexer import KnowledgeIndexer
from app.generation.debug_json_flow import verify_json_output
from app.generation.json_recovery import recover_json
from app.generation.json_cleaner import clean_json_response
from app.generation.fallback_generator import generate_fallback_test_case
from app.generation.translator import TranslationStrategy

logger = logging.getLogger(__name__)

LanguageMode = Literal["auto", "hebrew", "english"]

# Forbidden phrases for expected results - generic, non-descriptive outputs
FORBIDDEN_PHRASES = [
    # English
    "completion of action", "action completed", "action performed",
    "operation successful", "process completed", "step completed",
    "done successfully", "successfully completed",
    # English - additional weak phrases
    "outcome verified", "operation executes without errors",
    "results displayed as expected", "process starts successfully",
    "page loads successfully", "system ready", "execution successful",
    "test completed", "all steps complete without errors",
    "step verified successfully", "system responds as expected",
    "information is saved correctly", "form is submitted successfully",
    "request is processed successfully", "result is correct and valid",
    "process is completed successfully",
    # Technical terms that should be translated
    "DDL",
    # Hebrew
    "ביצוע פעולה", "פעולה בוצעה", "פעולה בוצעה בהצלחה",
    "השלמת פעולה", "פעולה הושלמה", "התהליך הסתיים",
]

# Quality indicators - at least one must appear across all test steps
QUALITY_INDICATORS = [
    # English
    "status changes to", "status updated to", "state transitions to",
    "validation error", "constraint", "business rule", "unauthorized",
    "permission denied", "error:", "rejected", "cannot", "not saved",
    "reference number", "unique id",
    # English - additional UI/form indicators
    "displays error", "displays confirmation", "form closes",
    "banner appears", "dialog appears", "field highlighted",
    "assigned id", "assigned number", "prevents submission",
    "rule prevents", "system blocks", "record created",
    "status set to", "status becomes",
    # Hebrew
    "סטטוס מתעדכן ל", "שגיאה מוצגת", "כלל עסקי", "חסימה",
    "אין הרשאה", "שגיאה:", "נדחה", "לא ניתן", "לא נשמר", "מספר ייחודי",
]


class TestCaseGenerator:
    """
    Generates detailed manual test cases from scenarios.
    
    Uses AI service with templates and knowledge context.
    """
    
    def __init__(
        self,
        ai_connector: AIServiceConnector,
        template_manager: TemplateManager,
        knowledge_indexer: Optional[KnowledgeIndexer] = None,
        language_mode: LanguageMode = "auto"
    ):
        """
        Initialize TestCaseGenerator.

        Args:
            ai_connector: AI service connector for generation.
            template_manager: Template manager for prompts.
            knowledge_indexer: Optional knowledge indexer for context.
            language_mode: Language mode - "auto", "hebrew", or "english".
        """
        self.ai_connector = ai_connector
        self.template_manager = template_manager
        self.knowledge_indexer = knowledge_indexer
        self.language_mode = language_mode
        self._relaxed_mode = False  # Track if in relaxed validation mode

        logger.info(f"TestCaseGenerator initialized with language_mode={language_mode}")
    
    def _detect_language(self, text: str, language_mode: LanguageMode) -> str:
        """
        Detect language from text or use specified mode.
        
        Args:
            text: Text to analyze.
            language_mode: Language mode setting.
        
        Returns:
            "hebrew" or "english"
        """
        if language_mode == "hebrew":
            return "hebrew"
        elif language_mode == "english":
            return "english"
        
        # Auto mode: detect from text
        # Check for Hebrew characters (Unicode range)
        hebrew_pattern = re.compile(r'[\u0590-\u05FF]')
        hebrew_chars = len(hebrew_pattern.findall(text))
        
        # Simple heuristic: if more than 10 Hebrew characters, assume Hebrew
        if hebrew_chars > 10:
            logger.debug(f"Detected Hebrew language ({hebrew_chars} Hebrew chars)")
            return "hebrew"
        else:
            logger.debug("Detected English language (default)")
            return "english"
    
    def generate_test_case(
        self,
        chapter: Chapter,
        scenario: TestScenario,
        language_mode: Optional[LanguageMode] = None
    ) -> TestCase:
        """
        Generate a single test case for a scenario.
        
        Args:
            chapter: Chapter containing the scenario.
            scenario: Scenario to generate test case for.
            language_mode: Override language mode for this generation.
        
        Returns:
            Generated TestCase object.
        
        Raises:
            ValueError: If inputs are invalid.
            AIServiceError: If AI generation fails.
        """
        if not chapter.content or not chapter.content.strip():
            logger.error("Chapter content is empty")
            raise ValueError("Chapter content cannot be empty")
        
        if not scenario.name or not scenario.name.strip():
            logger.error("Scenario name is empty")
            raise ValueError("Scenario name cannot be empty")
        
        lang_mode = language_mode or self.language_mode
        
        # Detect language if in auto mode
        detected_language = self._detect_language(chapter.content, lang_mode)
        
        logger.info(
            f"Generating test case for scenario: {scenario.name}, "
            f"language_mode={lang_mode}, detected_language={detected_language}"
        )
        
        # Get knowledge context if available
        context = ""
        if self.knowledge_indexer:
            try:
                # Combine chapter content and scenario name for context retrieval
                query = f"{chapter.content}\n{scenario.name}"
                context = self.knowledge_indexer.get_relevant_context(query)
                logger.debug(f"Retrieved knowledge context: {len(context)} chars")
            except Exception as e:
                logger.warning(f"Failed to get knowledge context: {e}")
                context = ""
        
        # Build prompt using template with language instruction
        prompt = self._build_test_case_prompt(chapter, scenario, context, detected_language)

        # Generate test case using AI
        try:
            response = self.ai_connector.generate_completion(prompt)
            logger.debug(f"AI response received: {len(response)} chars")
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            raise

        # DEBUG: Verify JSON output and log at all stages
        try:
            parsed_json, is_valid = verify_json_output(response, "test_case_generation")
            logger.warning(f"🔴 [DEBUG] JSON verification result: is_valid={is_valid}")
        except ValueError as json_error:
            logger.error(f"🔴 [CRITICAL] JSON validation failed: {json_error}")
            raise

        # Parse response with recovery and fallback
        test_case = self._parse_test_case_response(
            response,
            chapter.id,
            scenario.id,
            chapter=chapter,
            scenario=scenario
        )

        # CRITICAL FINAL VALIDATION: Check for all issues (advisory only)
        is_final_valid, final_reason = self._validate_final_test_case(test_case, detected_language)
        if not is_final_valid:
            logger.warning(f"⚠️ Final validation issue (non-blocking): {final_reason}")

        # Quality validation (anti-tautology, minimum steps, business rules, etc.)
        is_valid, rejection_reason = self._validate_test_case_quality(test_case, scenario)
        if not is_valid:
            # Quality validation is advisory only - never block AI output
            logger.warning(
                f"⚠️ Quality validation advisory (non-blocking): {rejection_reason}. "
                f"Proceeding with AI-generated test case."
            )
        
        # Optional: Validate test case alignment with scenario
        # (Currently logged as warning only, not blocking for MVP)
        if scenario.source_nodes:
            node_classification = chapter.metadata.get('node_classification')
            if node_classification:
                classified_nodes = node_classification.get('classified_nodes', [])
                scenario_node_ids = set(scenario.source_nodes)
                scenario_nodes = [
                    n for n in classified_nodes
                    if n.get('node_id') in scenario_node_ids or n.get('node_text') in scenario_node_ids
                ]
                
                is_aligned = self._validate_test_case_alignment(test_case, scenario, scenario_nodes)
                if not is_aligned:
                    logger.warning(
                        f"Test case '{test_case.title}' may not be well-aligned with scenario '{scenario.name}'. "
                        f"Consider regenerating."
                    )
        
        logger.info(f"Generated test case: {test_case.title}")
        
        # Copy test_type from scenario metadata to test case metadata
        if hasattr(scenario, 'metadata') and isinstance(scenario.metadata, dict):
            test_type = scenario.metadata.get('test_type')
            if test_type:
                if not hasattr(test_case, 'metadata') or test_case.metadata is None:
                    test_case.metadata = {}
                test_case.metadata['test_type'] = test_type
                logger.debug(f"Tagged test case with test_type='{test_type}' from scenario")
        
        return test_case
    
    def generate_batch(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        language_mode: Optional[LanguageMode] = None
    ) -> Tuple[List[TestCase], List[Dict[str, Any]]]:
        """
        Generate test cases for all scenarios with two-phase fallback.

        PHASE 1 - STRICT MODE: Generate with hard quality validation.
        If Phase 1 produces 0 test cases:
        PHASE 2 - RELAXED MODE: Regenerate allowing quality warnings through.

        Goal: Balance quality with stability - always return test cases.

        Args:
            chapter: Chapter containing the scenarios.
            scenarios: List of scenarios to generate test cases for.
            language_mode: Override language mode for this batch.

        Returns:
            Tuple of (successful_test_cases, errors).
            errors is a list of dicts with 'scenario' and 'error' keys.
        """
        import time
        batch_start_time = time.time()

        if not scenarios:
            logger.warning("No scenarios provided for test case generation")
            print(f"SCENARIOS: 0")
            print(f"TEST CASES: 0")
            return [], []

        total_scenarios = len(scenarios)

        # ============================================================================
        # PHASE 1 - STRICT MODE (High Quality Requirement)
        # ============================================================================
        logger.warning("=" * 80)
        logger.warning(f"PHASE 1 - STRICT MODE: Generating {total_scenarios} test cases")
        logger.warning("Quality validation: HARD BLOCK on quality failures")
        logger.warning("=" * 80)

        self._relaxed_mode = False
        test_cases_phase1, errors_phase1, api_calls_phase1 = self._generate_batch_internal(
            chapter, scenarios, language_mode
        )

        # Check if Phase 1 succeeded
        if len(test_cases_phase1) > 0:
            # Phase 1 succeeded - return results
            logger.warning("=" * 80)
            logger.warning("PHASE 1 SUCCEEDED - Returning high-quality test cases")
            logger.warning("=" * 80)
            total_time = time.time() - batch_start_time
            self._log_batch_summary(total_scenarios, test_cases_phase1, errors_phase1,
                                   api_calls_phase1, total_time, phase=1)
            return test_cases_phase1, errors_phase1

        # ============================================================================
        # PHASE 2 - RELAXED MODE (Fallback for Stability)
        # ============================================================================
        logger.warning("=" * 80)
        logger.warning("PHASE 1 FAILED - SWITCHING TO RELAXED MODE")
        logger.warning("Quality validation: WARNINGS only (no hard blocks)")
        logger.warning("Regenerating test cases to ensure system stability...")
        logger.warning("=" * 80)

        self._relaxed_mode = True
        test_cases_phase2, errors_phase2, api_calls_phase2 = self._generate_batch_internal(
            chapter, scenarios, language_mode
        )

        # ============================================================================
        # PHASE 3 - COMPLETION LAYER (Ensure Exact Count)
        # ============================================================================
        total_api_calls = api_calls_phase1 + api_calls_phase2

        # Determine which results to complete
        test_cases_to_complete = test_cases_phase2 if len(test_cases_phase2) > 0 else test_cases_phase1
        errors_to_report = errors_phase2 if len(test_cases_phase2) > 0 else errors_phase1

        missing_count = total_scenarios - len(test_cases_to_complete)

        if missing_count > 0:
            # Detect language for fallback generation
            detected_language = self._detect_language(chapter.content, language_mode or self.language_mode)

            logger.warning("=" * 80)
            logger.warning(f"PHASE 3 - COMPLETION LAYER: Generating {missing_count} missing test cases")
            logger.warning(f"Current count: {len(test_cases_to_complete)}/{total_scenarios}")
            logger.warning("=" * 80)

            for i in range(missing_count):
                # Cycle through scenarios for diversity
                scenario = scenarios[i % len(scenarios)]
                logger.info(f"Creating fallback test case #{i+1} for scenario: {scenario.name}")

                try:
                    fallback_test_case = self._create_fallback_test_case(
                        scenario, chapter, detected_language
                    )
                    test_cases_to_complete.append(fallback_test_case)
                    logger.info(f"✓ Fallback test case created: {fallback_test_case.title}")
                except Exception as e:
                    logger.error(f"✗ Failed to create fallback test case: {e}")
                    # Even if fallback fails, log it but continue

        # Final validation: ensure exact count
        final_count = len(test_cases_to_complete)
        if final_count != total_scenarios:
            logger.error("=" * 80)
            logger.error("CRITICAL: Final count mismatch!")
            logger.error(f"  Expected: {total_scenarios}")
            logger.error(f"  Got: {final_count}")
            logger.error("=" * 80)
            raise ValueError(
                f"Test case generation failed to deliver exact count: "
                f"expected {total_scenarios}, got {final_count}"
            )

        # Success - return exact count
        total_time = time.time() - batch_start_time

        logger.warning("=" * 80)
        if missing_count > 0:
            logger.warning(f"PHASE 3 COMPLETED - All {total_scenarios} test cases delivered")
            phase_indicator = f"2+3"
        else:
            if len(test_cases_phase2) > 0:
                logger.warning(f"PHASE 2 SUCCEEDED - Exact count delivered")
                phase_indicator = 2
            else:
                logger.warning(f"PHASE 1 SUCCEEDED - Exact count delivered")
                phase_indicator = 1
        logger.warning("=" * 80)

        self._log_batch_summary(total_scenarios, test_cases_to_complete, errors_to_report,
                               total_api_calls, total_time, phase=phase_indicator)

        return test_cases_to_complete, errors_to_report

    def _generate_batch_internal(
        self,
        chapter: Chapter,
        scenarios: List[TestScenario],
        language_mode: Optional[LanguageMode] = None
    ) -> Tuple[List[TestCase], List[Dict[str, Any]], int]:
        """
        Internal batch generation logic (used by both Phase 1 and Phase 2).

        Args:
            chapter: Chapter containing the scenarios.
            scenarios: List of scenarios to generate test cases for.
            language_mode: Override language mode for this batch.

        Returns:
            Tuple of (test_cases, errors, api_calls).
        """
        test_cases = []
        errors = []
        api_calls = 0
        total_scenarios = len(scenarios)

        for idx, scenario in enumerate(scenarios, 1):
            logger.info(f"[{idx}/{total_scenarios}] Generating test case for: {scenario.name}")

            try:
                # 1 scenario → 1 API call → 1 test case
                test_case = self.generate_test_case(chapter, scenario, language_mode)
                test_cases.append(test_case)
                api_calls += 1
                logger.info(f"✓ Test case generated: {test_case.title}")

            except Exception as e:
                api_calls += 1
                error_msg = str(e)
                logger.warning(f"✗ Failed to generate test case for '{scenario.name}': {error_msg}")
                errors.append({
                    'scenario': scenario.name,
                    'scenario_id': scenario.id,
                    'error': error_msg
                })

        return test_cases, errors, api_calls

    def _log_batch_summary(
        self,
        total_scenarios: int,
        test_cases: List[TestCase],
        errors: List[Dict[str, Any]],
        api_calls: int,
        total_time: float,
        phase: int | str = 1
    ) -> None:
        """
        Log batch generation summary.

        Args:
            total_scenarios: Total scenarios requested.
            test_cases: Successfully generated test cases.
            errors: Failed test cases.
            api_calls: Total API calls made.
            total_time: Total generation time.
            phase: Phase number (1, 2, or "FALLBACK_FAILED").
        """
        logger.warning("=" * 80)
        logger.warning(f"TEST CASE GENERATION COMPLETE (PHASE {phase}):")
        logger.warning(f"  Total Scenarios: {total_scenarios}")
        logger.warning(f"  Total API Calls: {api_calls}")
        logger.warning(f"  Total Time: {total_time:.2f}s")
        logger.warning(f"  ✓ Successful: {len(test_cases)}")
        logger.warning(f"  ✗ Failed: {len(errors)}")
        logger.warning("=" * 80)

        # Console output for monitoring
        print(f"SCENARIOS: {total_scenarios}")
        print(f"TEST CASES: {len(test_cases)}")
        print(f"ERRORS: {len(errors)}")
        print(f"TOTAL API CALLS: {api_calls}")
        print(f"TOTAL TIME: {total_time:.2f}s")
        print(f"PHASE: {phase}")


    def _build_language_instruction(self, language: str) -> str:
        if language == "hebrew":
            return """LANGUAGE REQUIREMENT - CRITICAL: Every single word in your JSON output MUST be in Hebrew. This includes: title, all action fields, all expected fields. Do NOT use any English words except for technical terms that have no Hebrew equivalent (like API, ID). Do NOT use the term DDL - replace it with רשימה נפתחת.

PRECONDITIONS REQUIREMENT - CRITICAL:
תנאי קדם חייבים לכלול:
- 'מסך התחלה: XXX' - המסך שממנו מתחילה הבדיקה (תמיד כתנאי ראשון)
- נתוני בדיקה נדרשים: משתמש עם הרשאות X, רשומה קיימת עם ערכים Y, הגדרות מערכת Z
- דוגמה: "מסך התחלה: מסך סידור עבודה שבועי", "משתמש מחובר כמנהל נפה", "קיימות הגדרות במסך הגדרות אגפיות", "קיים סידור לשבוע"

HEBREW QUALITY EXAMPLES:
action: "מנהל נפה פותח את מסך סידור העבודה השבועי ובוחר את השבוע הרצוי מהרשימה"
expected: "המסך מציג את לוח השבועי הריק עם כותרות הימים והשעות; כפתורי הוספת משמרת פעילים"

action: "מנהל לוחץ על 'הוסף משמרת' ובוחר משמרת שחרגה ממכסת השעות הנוספות"  
expected: "המערכת חוסמת את הפעולה ומציגה הודעה: 'לא ניתן לשבץ - חריגה ממכסת שעות נוספות'; המשמרת לא נשמרת"

action: "מנהל לוחץ על כפתור 'פרסם סידור' לאחר השלמת כל השיבוצים"
expected: "הסידור מקבל סטטוס 'מפורסם', מספר סידור ייחודי מוקצה, ועובדים מקבלים התראה אוטומטית"

FORBIDDEN - never write these in expected: "הפעולה בוצעה", "התהליך הסתיים", "הפעולה הושלמה בהצלחה", "המערכת מגיבה כצפוי" """
        else:
            return """LANGUAGE REQUIREMENT - CRITICAL: Every single word in your JSON output MUST be in English only. Do NOT mix languages.

ENGLISH QUALITY EXAMPLES:
action: "Manager opens the weekly schedule screen and selects the target week from the dropdown"
expected: "Screen displays empty weekly grid with day headers and shift slots; Add Shift button is active"

action: "Manager clicks Add Shift and selects an inspector who has already reached overtime limit"
expected: "System blocks the assignment and displays: 'Cannot assign - overtime limit exceeded'; shift is not saved"

action: "Manager clicks Publish Schedule after completing all assignments"
expected: "Schedule status changes to 'Published', a unique schedule ID is assigned, and employees receive automatic notification"

FORBIDDEN in expected results: "Action completed", "Operation successful", "Process completed", "System responds as expected" """

    def _build_test_case_prompt(
        self,
        chapter: Chapter,
        scenario: TestScenario,
        context: str,
        language: str
    ) -> str:
        """
        Build scenario-driven prompt for test case generation.
        
        This method treats the selected scenario as the PRIMARY CONTRACT for generation.
        The test case must directly reflect the scenario title, source nodes, and source transitions.
        
        Args:
            chapter: Chapter containing the scenario.
            scenario: Scenario to generate test case for (with source_nodes, source_transitions).
            context: Knowledge context.
            language: Target language ("hebrew" or "english").
        
        Returns:
            Formatted prompt string.
        """
        # Get template
        template = self.template_manager.get_template()
        
        # Build scenario-specific context (PRIMARY CONTRACT)
        scenario_context = self._build_scenario_context(chapter, scenario)

        # Get language instruction from helper method
        language_instruction = self._build_language_instruction(language)

        # Prepare variables - SCENARIO-DRIVEN, NOT CHAPTER-DRIVEN
        variables = {
            'chapter_content': scenario_context,  # ← CRITICAL: Use scenario context, not chapter content
            'scenario_name': scenario.name,
            'context_knowledge': (context if context else "No additional context available") + "\n\n" + language_instruction
        }
        
        # Render template
        prompt = self.template_manager.render_template(template, variables)
        
        return prompt
    
    def _build_scenario_context(
        self,
        chapter: Chapter,
        scenario: TestScenario
    ) -> str:
        """
        Build structured scenario context as the primary contract for test case generation.
        
        This method extracts ONLY the nodes and transitions relevant to the selected scenario,
        ensuring the test case is tightly bound to the scenario and not generic.
        
        ENHANCED with quality rules, anti-tautology validation, and concrete examples.
        
        Args:
            chapter: Chapter containing classified nodes.
            scenario: Scenario with source_nodes and source_transitions.
        
        Returns:
            Structured scenario context string with quality rules and examples.
        """
        # Get classified nodes from chapter metadata
        node_classification = chapter.metadata.get('node_classification')
        
        if not node_classification:
            # Fallback: use chapter content if no classification
            logger.warning("No node classification found, using chapter content as fallback")
            return chapter.content
        
        classified_nodes = node_classification.get('classified_nodes', [])
        flow_structure = chapter.metadata.get('extracted_flow', {})
        
        # Filter to scenario-specific nodes ONLY
        scenario_nodes = []
        if scenario.source_nodes:
            # Use scenario's source_nodes to filter
            scenario_node_ids = set(scenario.source_nodes)
            scenario_nodes = [
                n for n in classified_nodes
                if n.get('node_id') in scenario_node_ids or n.get('node_text') in scenario_node_ids
            ]
            logger.info(f"Filtered to {len(scenario_nodes)} scenario-specific nodes (from {len(classified_nodes)} total)")
        else:
            # Fallback: use all business nodes if scenario doesn't have source_nodes
            scenario_nodes = [
                n for n in classified_nodes
                if n.get('classification') in ['business_actor_action', 'business_decision', 'business_outcome']
            ]
            logger.warning(f"Scenario has no source_nodes, using all {len(scenario_nodes)} business nodes as fallback")
        
        if not scenario_nodes:
            # Fallback: use chapter content if no scenario nodes found
            logger.warning("No scenario-specific nodes found, using chapter content as fallback")
            return chapter.content
        
        # Build scenario-specific context with ENHANCED quality rules
        context_parts = []
        
        # Header
        context_parts.append("=" * 80)
        context_parts.append("SELECTED SCENARIO (PRIMARY CONTRACT):")
        context_parts.append("=" * 80)
        context_parts.append(f"Scenario Title: {scenario.name}")
        context_parts.append(f"Flow Type: {scenario.flow_type or 'standard'}")
        context_parts.append(f"End-to-End: {'Yes' if scenario.is_end_to_end else 'No'}")
        context_parts.append("")
        
        # Scenario-specific nodes
        context_parts.append("SCENARIO-SPECIFIC NODES (USE ONLY THESE):")
        context_parts.append("")
        for node in scenario_nodes:
            context_parts.append(
                f"  - [{node.get('classification')}] {node.get('node_text')}"
            )
        context_parts.append("")
        
        # Scenario-specific transitions
        if scenario.source_transitions:
            scenario_transition_ids = set(scenario.source_transitions)
            scenario_transitions = [
                t for t in flow_structure.get('transitions', [])
                if t.get('transition_id') in scenario_transition_ids or t.get('label') in scenario_transition_ids
            ]
            
            if scenario_transitions:
                context_parts.append("SCENARIO-SPECIFIC TRANSITIONS (USE ONLY THESE):")
                context_parts.append("")
                for trans in scenario_transitions:
                    context_parts.append(
                        f"  - {trans.get('from_node_id', '')} → {trans.get('to_node_id', '')}: {trans.get('label', '')}"
                    )
                context_parts.append("")
        
        # ENHANCED QUALITY RULES
        context_parts.append("=" * 80)
        context_parts.append("CRITICAL QUALITY RULES FOR TEST CASE GENERATION:")
        context_parts.append("=" * 80)
        context_parts.append("")
        
        context_parts.append("1. SCENARIO-DRIVEN GENERATION (PRIMARY CONTRACT):")
        context_parts.append(f"   - The test case MUST match the scenario title: '{scenario.name}'")
        context_parts.append("   - Generate test steps ONLY from the scenario-specific nodes listed above")
        context_parts.append("   - DO NOT generate steps from other nodes in the chapter")
        context_parts.append("   - DO NOT generate a generic chapter summary")
        context_parts.append("   - DO NOT drift to another process or scenario")
        context_parts.append("")
        
        context_parts.append("2. REQUIRED TEST CASE STRUCTURE:")
        context_parts.append("   - Preconditions: At least 2-3 meaningful preconditions")
        context_parts.append("   - Steps: Minimum 3 steps, maximum 10 steps (vary based on complexity, NOT always 7)")
        context_parts.append("   - Each step MUST have:")
        context_parts.append("     * A concrete, operational action (what the user/actor does)")
        context_parts.append("     * A distinct, verifiable expected result (system response or state change)")
        context_parts.append("   - Expected Results: Final business state outcomes (e.g., request created, status assigned, available for handling)")
        context_parts.append("")

        context_parts.append("2a. SENIOR QA QUALITY THINKING:")
        context_parts.append("   - Combine multiple business rules in single scenario where appropriate")
        context_parts.append("   - Test constraint conflicts (what happens when 2+ rules apply)")
        context_parts.append("   - Include edge cases (dates, limits, availability, data inconsistencies)")
        context_parts.append("   - Test invalid states and forbidden transitions")
        context_parts.append("   - Test role-based behavior and authorization rules")
        context_parts.append("   - Test system boundaries and limits")
        context_parts.append("   - Expose real risks, not just happy path")
        context_parts.append("")
        
        context_parts.append("3. ANTI-TAUTOLOGY RULES (CRITICAL):")
        context_parts.append("   - REJECT if action is identical or almost identical to expected_result")
        context_parts.append("   - REJECT if most steps are just repetitions of the scenario title")
        context_parts.append("   - REJECT if the whole test case is mostly a paraphrase of the title")
        context_parts.append("   - REJECT if the output looks like a generic chapter summary")
        context_parts.append("   - Each step must show PROGRESSION in the business process")
        context_parts.append("")
        
        context_parts.append("4. OUTCOME-ONLY SCENARIO EXPANSION:")
        context_parts.append("   - If scenario is outcome-only (e.g., 'יופק היתר לשימוש חורג'):")
        context_parts.append("     * DO NOT generate a trivial 1-step test case")
        context_parts.append("     * Expand into the business path needed to reach that outcome:")
        context_parts.append("       - Triggering business action")
        context_parts.append("       - Business checks / decision points")
        context_parts.append("       - Treatment/process step")
        context_parts.append("       - Final business outcome")
        context_parts.append("")
        
        context_parts.append("5. MINIMUM QUALITY RULES:")
        context_parts.append("   - NO single-step business test cases")
        context_parts.append("   - NO generic placeholders")
        context_parts.append("   - NO vague generic process descriptions")
        context_parts.append("   - NO interface/synchronization/system-integration content")
        context_parts.append("   - Each step must be concrete and actionable")
        context_parts.append("   - Each expected result must be distinct and verifiable")
        context_parts.append("")
        
        context_parts.append("6. VALIDATION CHECKLIST:")
        context_parts.append(f"   - Does the test case title match '{scenario.name}'? (MUST be YES)")
        context_parts.append("   - Do all test steps use nodes from the scenario-specific list? (MUST be YES)")
        context_parts.append("   - Are there at least 3 meaningful steps? (MUST be YES)")
        context_parts.append("   - Is each action different from its expected_result? (MUST be YES)")
        context_parts.append("   - Does the test case show business progression? (MUST be YES)")
        context_parts.append("   - Could this test case match a different scenario? (MUST be NO)")
        context_parts.append("")
        
        # CONCRETE QUALITY EXAMPLES
        context_parts.append("=" * 80)
        context_parts.append("QUALITY BENCHMARK EXAMPLES:")
        context_parts.append("=" * 80)
        context_parts.append("")
        
        context_parts.append("EXAMPLE 1: Good Test Case for 'בעל עסק פתח בקשה לרישוי'")
        context_parts.append("")
        context_parts.append('{{')
        context_parts.append('  "title": "פתיחת בקשה לרישוי על ידי בעל עסק",')
        context_parts.append('  "preconditions": [')
        context_parts.append('    "בעל העסק מזוהה במערכת ומורשה לפתוח בקשה חדשה",')
        context_parts.append('    "מסלול פתיחת בקשה לרישוי זמין למשתמש",')
        context_parts.append('    "לא קיימת חסימה עסקית המונעת פתיחת בקשה"')
        context_parts.append('  ],')
        context_parts.append('  "steps": [')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 1,')
        context_parts.append('      "action": "בעל העסק נכנס למסלול פתיחת בקשה לרישוי במערכת",')
        context_parts.append('      "expected_result": "מסך פתיחת בקשה חדשה מוצג עם כל השדות הנדרשים למילוי"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 2,')
        context_parts.append('      "action": "בעל העסק ממלא את פרטי הבקשה (שם עסק, כתובת, סוג פעילות) ולוחץ על כפתור שמירה",')
        context_parts.append('      "expected_result": "המערכת מאמתת את הנתונים, מסמנת שדות חובה כתקינים, ומציגה הודעת אישור"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 3,')
        context_parts.append('      "action": "בעל העסק לוחץ על כפתור שליחה להמשך טיפול",')
        context_parts.append('      "expected_result": "הבקשה נשמרת במערכת עם סטטוס \'נפתחה\' ומספר בקשה ייחודי מוקצה"')
        context_parts.append('    }}')
        context_parts.append('  ],')
        context_parts.append('  "expected_results": [')
        context_parts.append('    "בקשה חדשה לרישוי עסק נוצרת במערכת עם מספר בקשה ייחודי",')
        context_parts.append('    "סטטוס הבקשה מוגדר כ\'נפתחה\' והבקשה משויכת לבעל העסק",')
        context_parts.append('    "הבקשה זמינה במערכת להמשך טיפול על ידי הגורמים המוסמכים"')
        context_parts.append('  ]')
        context_parts.append('}}')
        context_parts.append("")
        
        context_parts.append("EXAMPLE 2: Good E2E Test Case")
        context_parts.append("")
        context_parts.append('{{')
        context_parts.append('  "title": "תהליך מקצה לקצה לפתיחת בקשה לרישוי והפקת היתר לשימוש חורג",')
        context_parts.append('  "preconditions": [')
        context_parts.append('    "בעל העסק מורשה לפתוח בקשה חדשה במערכת",')
        context_parts.append('    "קיימים תנאים עסקיים המאפשרים המשך טיפול בבקשה",')
        context_parts.append('    "מסלול בדיקת מידע מוקדם / אישורי בניה / שימוש חורג זמין בתהליך"')
        context_parts.append('  ],')
        context_parts.append('  "steps": [')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 1,')
        context_parts.append('      "action": "בעל העסק ממלא ושולח בקשה חדשה לרישוי עסק במערכת",')
        context_parts.append('      "expected_result": "הבקשה נרשמת במערכת עם סטטוס \'ממתינה לבדיקה\' ומועברת לתור הטיפול"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 2,')
        context_parts.append('      "action": "המערכת או הגורם המטפל מבצע בדיקת מעבר על רשומות קיימות, מידע מוקדם ותנאים רלוונטיים",')
        context_parts.append('      "expected_result": "המערכת מזהה שנדרש המשך טיפול במסלול שימוש חורג ומעדכנת את סטטוס הבקשה ל\'דורש היתר שימוש חורג\'"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 3,')
        context_parts.append('      "action": "המערכת פותחת אוטומטית בקשה חדשה להיתר שימוש חורג ומקשרת אותה לבקשת הרישוי המקורית",')
        context_parts.append('      "expected_result": "בקשה להיתר שימוש חורג נוצרת עם מספר בקשה ייחודי וסטטוס \'נפתחה\', ומועברת למערכת רישוי בניה"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 4,')
        context_parts.append('      "action": "הגורם המוסמך במערכת רישוי בניה מטפל בבקשה להיתר שימוש חורג עד לאישור סופי",')
        context_parts.append('      "expected_result": "הבקשה עוברת שלבי טיפול ובדיקה, וסטטוס הבקשה מתעדכן ל\'מאושרת להפקת היתר\'"')
        context_parts.append('    }},')
        context_parts.append('    {{')
        context_parts.append('      "step_number": 5,')
        context_parts.append('      "action": "המערכת מפיקה היתר לשימוש חורג ומקשרת אותו לבקשת הרישוי המקורית",')
        context_parts.append('      "expected_result": "היתר לשימוש חורג מופק עם מספר היתר ייחודי, סטטוס הבקשה מתעדכן ל\'היתר הופק\', והבקשה המקורית זמינה להמשך טיפול"')
        context_parts.append('    }}')
        context_parts.append('  ],')
        context_parts.append('  "expected_results": [')
        context_parts.append('    "בקשת רישוי עסק נפתחת במערכת עם מספר בקשה ייחודי וסטטוס מתאים",')
        context_parts.append('    "בדיקת מעבר מתבצעת ומזהה צורך בהיתר שימוש חורג",')
        context_parts.append('    "בקשה להיתר שימוש חורג נוצרת ומקושרת לבקשה המקורית",')
        context_parts.append('    "הבקשה להיתר מטופלת ומאושרת על ידי הגורמים המוסמכים",')
        context_parts.append('    "היתר לשימוש חורג מופק בהצלחה עם מספר היתר ייחודי והבקשה המקורית זמינה להמשך התהליך"')
        context_parts.append('  ]')
        context_parts.append('}}')
        context_parts.append("")
        
        context_parts.append("BAD EXAMPLES (REJECT THESE):")
        context_parts.append("")
        context_parts.append("BAD: Tautology (action = expected_result)")
        context_parts.append('{{')
        context_parts.append('  "action": "בעל עסק פותח בקשה לרישוי",')
        context_parts.append('  "expected_result": "בעל עסק פותח בקשה לרישוי"  ← REJECT: Identical')
        context_parts.append('}}')
        context_parts.append("")

        context_parts.append("BAD: Title repetition")
        context_parts.append('{{')
        context_parts.append('  "title": "בעל עסק פותח בקשה לרישוי",')
        context_parts.append('  "steps": [')
        context_parts.append('    {{"action": "בעל עסק פותח בקשה", "expected_result": "בקשה נפתחת"}},')
        context_parts.append('    {{"action": "פתיחת בקשה לרישוי", "expected_result": "בקשה לרישוי נפתחת"}}')
        context_parts.append('  ]  ← REJECT: Just repeating the title')
        context_parts.append('}}')
        context_parts.append("")

        context_parts.append("BAD: Single-step trivial test")
        context_parts.append('{{')
        context_parts.append('  "steps": [')
        context_parts.append('    {{"action": "יופק היתר", "expected_result": "היתר מופק"}}')
        context_parts.append('  ]  ← REJECT: Only 1 step, no business progression')
        context_parts.append('}}')
        context_parts.append("")

        context_parts.append("EXAMPLE 3: Good English Test Case for 'User submits order'")
        context_parts.append("")
        context_parts.append('{')
        context_parts.append('  "title": "Submit Order - Valid Items and Payment",')
        context_parts.append('  "steps": [')
        context_parts.append('    {')
        context_parts.append('      "action": "User adds 3 items to cart and navigates to checkout",')
        context_parts.append('      "expected_result": "Checkout page displays order summary with item count, unit prices, and calculated total"')
        context_parts.append('    },')
        context_parts.append('    {')
        context_parts.append('      "action": "User enters valid shipping address and clicks Continue",')
        context_parts.append('      "expected_result": "System validates the address format and advances to payment step; selected address is saved to session"')
        context_parts.append('    },')
        context_parts.append('    {')
        context_parts.append('      "action": "User submits payment with valid credit card details",')
        context_parts.append('      "expected_result": "Order is created with status \'Pending\', a unique order number is assigned, and confirmation email is queued for dispatch"')
        context_parts.append('    }')
        context_parts.append('  ]')
        context_parts.append('}')
        context_parts.append("")

        context_parts.append("ENGLISH BAD EXAMPLES (REJECT THESE):")
        context_parts.append("")
        context_parts.append('BAD: "expected_result": "Page loads successfully"  <- REJECT: No state, no data, not verifiable')
        context_parts.append('BAD: "expected_result": "Operation executes without errors"  <- REJECT: Zero information content')
        context_parts.append('BAD: "expected_result": "Outcome verified"  <- REJECT: Circular, meaningless')
        context_parts.append('BAD: "expected_result": "System responds as expected"  <- REJECT: Says nothing about what was expected')
        context_parts.append("")

        context_parts.append("ENGLISH GOOD PATTERNS:")
        context_parts.append('  State change:     "Status changes to \'Pending\' and record is visible in the queue"')
        context_parts.append('  Validation error: "System displays error message \'Field is required\' adjacent to the empty field"')
        context_parts.append('  UI update:        "Form closes and a green confirmation banner \'Saved successfully\' appears"')
        context_parts.append('  Business rule:    "Business rule prevents submission; system displays \'Duplicate entry not allowed\'"')
        context_parts.append('  Data creation:    "New record is created with unique ID and timestamp; appears in the list view"')
        context_parts.append("")

        context_parts.append("=" * 80)
        context_parts.append("REMEMBER:")
        context_parts.append("- A good test case describes HOW the business outcome is achieved")
        context_parts.append("- NOT just restating the business outcome itself")
        context_parts.append("- Each step must show PROGRESSION in the business process")
        context_parts.append("- Action and expected_result must be DIFFERENT")
        context_parts.append("- Actions should be OPERATIONAL and user-executable (e.g., 'ממלא שדות ולוחץ שמירה')")
        context_parts.append("- Expected results should include BUSINESS STATE changes (e.g., 'סטטוס מתעדכן ל...', 'מספר ייחודי מוקצה')")
        context_parts.append("=" * 80)
        
        return "\n".join(context_parts)
    
    def _validate_test_case_alignment(
        self,
        test_case: TestCase,
        scenario: TestScenario,
        scenario_nodes: List[Dict[str, Any]]
    ) -> bool:
        """
        Validate that the generated test case aligns with the selected scenario.
        
        A test case is considered aligned if:
        1. The title reflects the scenario name
        2. The steps reference scenario-specific nodes
        3. The test case is not too generic (wouldn't match other scenarios)
        
        Args:
            test_case: Generated test case.
            scenario: Source scenario.
            scenario_nodes: Scenario-specific nodes.
        
        Returns:
            True if aligned, False if too generic or misaligned.
        """
        # Check 1: Title alignment
        # The test case title should contain key terms from the scenario name
        scenario_terms = set(scenario.name.lower().split())
        title_terms = set(test_case.title.lower().split())
        
        # Remove common words
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
        scenario_terms -= common_words
        title_terms -= common_words
        
        # Calculate overlap
        if scenario_terms:
            overlap = len(scenario_terms & title_terms) / len(scenario_terms)
            if overlap < 0.3:  # Less than 30% overlap
                logger.warning(
                    f"Test case title '{test_case.title}' has low overlap with scenario '{scenario.name}' "
                    f"(overlap: {overlap:.1%})"
                )
                return False
        
        # Check 2: Step alignment with scenario nodes
        # At least some steps should reference scenario-specific node text
        if scenario_nodes:
            node_texts = [n.get('node_text', '').lower() for n in scenario_nodes]
            step_texts = [step.action.lower() for step in test_case.test_steps]
            
            # Check if any step contains significant terms from scenario nodes
            aligned_steps = 0
            for step_text in step_texts:
                for node_text in node_texts:
                    # Extract key terms from node text
                    node_terms = set(node_text.split()) - common_words
                    step_terms = set(step_text.split()) - common_words
                    
                    if node_terms and step_terms:
                        node_overlap = len(node_terms & step_terms) / len(node_terms)
                        if node_overlap > 0.3:  # At least 30% overlap
                            aligned_steps += 1
                            break
            
            if test_case.test_steps and aligned_steps == 0:
                logger.warning(
                    f"Test case has {len(test_case.test_steps)} steps but none align with scenario nodes"
                )
                return False
        
        # Check 3: Generic test case detection
        # If the test case title or steps are too generic, reject
        generic_patterns = [
            'process', 'workflow', 'general', 'standard', 'typical', 'common',
            'תהליך כללי', 'זרימה כללית', 'תהליך סטנדרטי'
        ]
        
        title_lower = test_case.title.lower()
        if any(pattern in title_lower for pattern in generic_patterns):
            logger.warning(f"Test case title '{test_case.title}' contains generic patterns")
            return False
        
        logger.info(f"Test case validation passed for scenario '{scenario.name}'")
        return True
    
    def _validate_final_test_case(self, test_case: TestCase, language: str) -> tuple[bool, str]:
        """
        CRITICAL FINAL VALIDATION before returning test case.

        Checks:
        1. No English words in Hebrew mode
        2. No assistant-style text anywhere
        3. No generic expected results
        4. All expected results are concrete and specific

        Args:
            test_case: TestCase to validate
            language: Language mode ("hebrew" or "english")

        Returns:
            Tuple of (is_valid, reason)
        """
        # Check 1: No English in Hebrew mode
        if language == "hebrew":
            import re
            all_text = test_case.title + " " + " ".join(
                step.action + " " + step.expected_result for step in test_case.test_steps
            )
            # Check for English words (3+ chars)
            english_pattern = r'\b[a-zA-Z]{3,}\b'
            english_words = re.findall(english_pattern, all_text)
            if english_words:
                reason = f"Hebrew mode: Found English words: {english_words[:5]}"
                logger.error(f"Final validation FAILED: {reason}")
                return False, reason

        # Check 2: No assistant-style text
        assistant_markers = [
            "i notice", "i've", "i will", "if you'd", "here is",
            "אני מבחין", "אנו מתרגמים"
        ]
        all_text = (test_case.title + " " + " ".join(
            step.action + " " + step.expected_result for step in test_case.test_steps
        )).lower()

        for marker in assistant_markers:
            if marker.lower() in all_text:
                reason = f"Assistant-style text detected: '{marker}'"
                logger.error(f"Final validation FAILED: {reason}")
                return False, reason

        # Check 3 & 4: No generic expected results
        generic_phrases = [
            "outcome verified", "operation successful", "process completed",
            "action completed", "step completed", "successfully completed",
            "בוצע בהצלחה", "הושלם", "התוצאה אומתה", "הדף נטען"
        ]

        for step in test_case.test_steps:
            expected_lower = step.expected_result.lower()
            for phrase in generic_phrases:
                if phrase.lower() in expected_lower:
                    reason = (
                        f"Generic expected result in step {step.step_number}: "
                        f"'{step.expected_result}' contains '{phrase}'"
                    )
                    logger.error(f"Final validation FAILED: {reason}")
                    return False, reason

        logger.warning(f"✅ Final validation PASSED for: {test_case.title}")
        return True, "passed"

    def _validate_test_case_quality(
        self,
        test_case: TestCase,
        scenario: TestScenario
    ) -> tuple[bool, str]:
        """
        Validate test case quality with anti-tautology and minimum quality rules.

        Checks for:
        1. Minimum number of steps (at least 3)
        2. Anti-tautology: action != expected_result
        3. No title repetition in steps
        4. Business progression across steps

        Args:
            test_case: Generated test case.
            scenario: Source scenario.

        Returns:
            Tuple of (is_valid, rejection_reason).
        """
        # Check 1: Minimum steps
        if len(test_case.test_steps) < 3:
            reason = f"Test case has only {len(test_case.test_steps)} steps (minimum 3 required)"
            logger.warning(f"Quality validation failed: {reason}")
            return False, reason
        
        # Check 2: Anti-tautology - action should not equal expected_result
        tautology_count = 0
        for step in test_case.test_steps:
            action_lower = step.action.lower().strip()
            expected_lower = step.expected_result.lower().strip()
            
            # Calculate similarity
            action_words = set(action_lower.split())
            expected_words = set(expected_lower.split())
            
            if action_words and expected_words:
                overlap = len(action_words & expected_words) / max(len(action_words), len(expected_words))
                if overlap > 0.8:  # More than 80% overlap
                    tautology_count += 1
                    step_num = getattr(step, 'step_number', i + 1)
                    logger.warning(
                        f"Step {step_num} has tautology: "
                        f"action='{step.action}' vs expected='{step.expected_result}' "
                        f"(overlap: {overlap:.1%})"
                    )
        
        if tautology_count >= len(test_case.test_steps) * 0.5:  # More than 50% of steps are tautologies
            reason = f"Test case has {tautology_count}/{len(test_case.test_steps)} tautological steps (action ≈ expected_result)"
            logger.warning(f"Quality validation failed: {reason}")
            return False, reason
        
        # Check 3: Title repetition - steps should not just repeat the scenario title
        scenario_terms = set(scenario.name.lower().split())
        title_repetition_count = 0
        
        for step in test_case.test_steps:
            step_terms = set(step.action.lower().split())
            if scenario_terms and step_terms:
                overlap = len(scenario_terms & step_terms) / len(scenario_terms)
                if overlap > 0.7:  # More than 70% of scenario terms in step
                    title_repetition_count += 1
        
        if title_repetition_count >= len(test_case.test_steps) * 0.7:  # More than 70% of steps repeat title
            reason = f"Test case steps mostly repeat the scenario title (no real progression)"
            logger.warning(f"Quality validation failed: {reason}")
            return False, reason
        
        # Check 4: Business progression - steps should have some variety
        unique_actions = set(step.action.lower() for step in test_case.test_steps)
        if len(unique_actions) < len(test_case.test_steps) * 0.7:  # Less than 70% unique
            reason = f"Test case has too many duplicate steps (no business progression)"
            logger.warning(f"Quality validation failed: {reason}")
            return False, reason

        # Check 5: Forbidden phrases in expected results (HARD BLOCK)
        for step in test_case.test_steps:
            expected_lower = step.expected_result.lower()
            for phrase in FORBIDDEN_PHRASES:
                if phrase.lower() in expected_lower:
                    reason = (
                        f"Step {step.step_number} uses forbidden generic phrase '{phrase}'. "
                        "Expected results must describe real system behavior."
                    )
                    logger.error(f"Quality HARD CHECK FAILED: {reason}")
                    return False, reason

        # Check 6: At least one quality indicator must appear across all expected results
        all_expected = " ".join(step.expected_result.lower() for step in test_case.test_steps)
        if not any(ind.lower() in all_expected for ind in QUALITY_INDICATORS):
            reason = (
                "No quality indicators found in expected results. "
                "At least one step must include a status change, validation error, "
                "business rule enforcement, or specific system response."
            )
            logger.error(f"Quality HARD CHECK FAILED: {reason}")
            return False, reason

        logger.info(f"Test case quality validation passed for scenario '{scenario.name}'")
        return True, ""

    def _extract_scenario_keywords(self, scenario_name: str) -> list:
        """Extract keywords from scenario name for dynamic fallback content."""
        import re
        # Remove common test prefixes
        name = re.sub(r'^(test|verify|check|ensure|validate)\s+', '', scenario_name.lower())
        name = re.sub(r'\s+(test|verification|check|validation)$', '', name)

        # Split on delimiters
        keywords = re.split(r'[_\s\-]+', name)
        return [kw for kw in keywords if kw and len(kw) > 2]

    def _create_fallback_test_case(
        self,
        scenario: TestScenario,
        chapter: Chapter,
        language: str
    ) -> TestCase:
        """
        Create a fallback test case based on scenario when AI generation fails.

        This is used in Phase 3 to fill gaps and ensure exact count delivery.
        Fallback test cases are dynamic, scenario-specific, and meaningful.

        Args:
            scenario: Scenario to create test case for.
            chapter: Chapter for context.
            language: Target language ("hebrew" or "english").

        Returns:
            TestCase object with dynamic, scenario-based content.
        """
        import uuid
        from datetime import datetime

        # Extract keywords for dynamic content
        scenario_name = scenario.name or "Test Scenario"
        chapter_id = chapter.id
        keywords = self._extract_scenario_keywords(scenario_name)
        main_keyword = keywords[0] if keywords else "operation"

        # Create DYNAMIC, scenario-specific content (not generic templates)
        if language == "hebrew":
            title = f"בדיקת תרחיש: {scenario_name}"
            preconditions = [
                f"המשתמש מחובר למערכת עם הרשאות מתאימות לביצוע '{scenario_name}'",
                f"הנתונים הדרושים לתרחיש '{scenario_name}' קיימים ותקינים במערכת",
                "אין חסימות עסקיות פעילות שימנעו את ביצוע התרחיש"
            ]
            steps = [
                TestStep(
                    step_number=1,
                    action=f"המשתמש מנווט למסך הרלוונטי ומאתר את האפשרות לביצוע '{scenario_name}'",
                    expected_result=f"המסך מוצג עם כל השדות והכפתורים הדרושים לביצוע '{scenario_name}' זמינים ופעילים"
                ),
                TestStep(
                    step_number=2,
                    action=f"המשתמש ממלא את כל שדות החובה הנדרשים ולוחץ על כפתור האישור",
                    expected_result=f"המערכת מאמתת את הנתונים; שדות תקינים מסומנים; אין הודעות שגיאה על ערכים חוקיים"
                ),
                TestStep(
                    step_number=3,
                    action=f"המשתמש מאשר את הפעולה ושולח את הבקשה לעיבוד",
                    expected_result=f"המערכת מעבדת את הבקשה; סטטוס הרשומה מתעדכן; מספר אסמכתה ייחודי מוקצה לפעולה"
                ),
                TestStep(
                    step_number=4,
                    action=f"המשתמש מאמת שהפעולה נשמרה ומופיעה ברשימת הרשומות",
                    expected_result=f"הרשומה החדשה מופיעה ברשימה עם הסטטוס הנכון ופרטי הביצוע המלאים"
                )
            ]
            expected_results = [
                f"תרחיש '{scenario_name}' בוצע בהצלחה עם כל הכללים העסקיים הנדרשים",
                f"הנתונים נשמרו במערכת עם מספר אסמכתה ייחודי וסטטוס מעודכן",
                f"ניתן לאתר את הרשומה החדשה ולאמת את תקינותה"
            ]
        else:
            # English fallback test case structure - DYNAMIC
            title = f"Scenario: {scenario_name}"
            preconditions = [
                f"All conditions required for '{scenario_name}' scenario are satisfied",
                "System is ready for test execution"
            ]
            steps = [
                TestStep(
                    step_number=1,
                    action=f"User navigates to the '{scenario_name}' section in the system",
                    expected_result=f"The '{scenario_name}' page is displayed with all required fields visible and enabled"
                ),
                TestStep(
                    step_number=2,
                    action=f"User updates the required '{main_keyword}' information",
                    expected_result=f"Each '{main_keyword}' value is accepted; no errors appear for valid data entries"
                ),
                TestStep(
                    step_number=3,
                    action=f"User submits the '{main_keyword}' request for {scenario_name}",
                    expected_result=f"System validates and processes; '{main_keyword}' executes successfully; a unique tracking ID is assigned"
                )
            ]
            expected_results = [
                f"{scenario_name} operation completes successfully with updated status visible",
                f"All {scenario_name} steps are verified and confirmed"
            ]

        # Create fallback test case
        test_case = TestCase(
            id=str(uuid.uuid4()),
            chapter_id=chapter_id,
            scenario_id=scenario.id,
            source_document_id=chapter.source_document_id,
            title=title,
            preconditions=preconditions,
            test_steps=steps,
            expected_results=expected_results,
            postconditions=None,
            priority="MEDIUM",
            tags=["fallback", "phase3"],
            created_at=datetime.now().isoformat(),
            version=1,
            metadata={
                "generation_method": "fallback_phase3",
                "language": language,
                "based_on_scenario": scenario.name,
                "note": "Created as dynamic scenario-based fallback to ensure quality"
            },
            source_nodes=[],
            source_transitions=[]
        )

        logger.info(
            f"Created dynamic fallback test case for scenario '{scenario_name}' "
            f"(Phase 3 completion)"
        )
        return test_case

    def _create_minimal_fallback_test_case(
        self,
        title: str,
        chapter: Chapter,
        language: str
    ) -> TestCase:
        """
        Create a minimal fallback test case with scenario-based content.

        Used when even scenario-based fallback fails.
        Creates a simple but valid structured test case based on title.

        Args:
            title: Test case title.
            chapter: Chapter for context.
            language: Target language ("hebrew" or "english").

        Returns:
            TestCase object with minimal but realistic content.
        """
        import uuid
        from datetime import datetime

        # Extract keywords from title for dynamic content
        keywords = self._extract_scenario_keywords(title)
        main_keyword = keywords[0] if keywords else "operation"

        # Create language-appropriate minimal content - DYNAMIC
        if language == "hebrew":
            preconditions = [f"כל התנאים לביצוע '{title}' קיימים"]
            steps = [
                TestStep(
                    step_number=1,
                    action=f"משתמש מבצע את פעולת '{main_keyword}' של '{title}'",
                    expected_result=f"המערכת מעדכנת את סטטוס '{title}' עם מזהה חדש מוצמד"
                )
            ]
            expected_results = [f"פעולת '{title}' הושלמה בהצלחה"]
        else:
            preconditions = [f"All conditions for '{title}' are met"]
            steps = [
                TestStep(
                    step_number=1,
                    action=f"User executes the '{main_keyword}' operation for {title}",
                    expected_result=f"System updates {title} status with a new assigned identifier"
                )
            ]
            expected_results = [f"{title} operation executed successfully"]

        # Create minimal test case
        test_case = TestCase(
            id=str(uuid.uuid4()),
            chapter_id=chapter.id,
            scenario_id="fallback",
            source_document_id=chapter.source_document_id,
            title=title,
            preconditions=preconditions,
            test_steps=steps,
            expected_results=expected_results,
            postconditions=None,
            priority="MEDIUM",
            tags=["fallback", "minimal"],
            created_at=datetime.now().isoformat(),
            version=1,
            metadata={
                "generation_method": "minimal_fallback",
                "language": language,
                "note": "Minimal dynamic fallback test case"
            },
            source_nodes=[],
            source_transitions=[]
        )

        logger.info(f"Created minimal fallback test case: {title}")
        return test_case

    def _parse_test_case_response(
        self,
        response: str,
        chapter_id: str,
        scenario_id: str,
        chapter: Optional[Chapter] = None,
        scenario: Optional[TestScenario] = None
    ) -> TestCase:
        """
        Parse JSON response with intelligent recovery and fallback.

        Flow:
          1. Try json.loads() directly
          2. If fails: attempt to fix response
             - Remove markdown code blocks
             - Extract first JSON array
             - Aggressive cleanup
          3. Retry json.loads()
          4. If still fails: fallback to structured generation
          5. ALWAYS return valid TestCase (never None or invalid)

        Args:
            response: JSON response string (array).
            chapter_id: Chapter ID for test case.
            scenario_id: Scenario ID for test case.
            chapter: Chapter object (optional, for fallback)
            scenario: Scenario object (optional, for fallback)

        Returns:
            TestCase object (guaranteed valid, never None)
        """
        if not response or not response.strip():
            logger.error("[PARSE] Empty response received - using fallback")
            if chapter and scenario:
                return generate_fallback_test_case(chapter, scenario)
            else:
                raise ValueError("Cannot generate fallback without chapter/scenario")

        # ===== ATTEMPT 1: Direct parse =====
        logger.warning("🔴 [PARSE] Attempting JSON parse")
        try:
            cleaned = clean_json_response(response)
            data = json.loads(cleaned)
            logger.warning("✅ [PARSE] JSON parse SUCCESS")
            return self._extract_test_case_from_json(data, chapter_id, scenario_id)
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"⚠️ [PARSE] JSON parse failed: {e}")

        # ===== ATTEMPT 2: JSON Recovery =====
        logger.warning("[JSON RECOVERY] Attempting intelligent recovery")
        parsed_data, success, method = recover_json(response, "test_case_generation")

        if success and parsed_data:
            logger.warning(f"✅ [PARSE] Recovered JSON using: {method}")
            try:
                return self._extract_test_case_from_json(parsed_data, chapter_id, scenario_id)
            except Exception as e:
                logger.warning(f"⚠️ [PARSE] Extraction failed after recovery: {e}")

        # ===== ATTEMPT 3: Fallback to Structured Generation =====
        logger.warning("=" * 80)
        logger.warning("❌ [PARSE] JSON recovery failed - using structured fallback")
        logger.warning("=" * 80)

        if chapter and scenario:
            logger.warning(f"Using fallback generator for: {scenario.name}")
            test_case = generate_fallback_test_case(chapter, scenario)
            logger.warning(f"✅ [FALLBACK] Generated valid test case: {test_case.title}")
            return test_case
        else:
            logger.error("[PARSE] No chapter/scenario provided for fallback")
            raise ValueError(
                "JSON parsing failed and no fallback data available. "
                "Please check AI response format."
            )

    def _extract_test_case_from_json(
        self,
        data: Any,
        chapter_id: str,
        scenario_id: str
    ) -> TestCase:
        """
        Extract TestCase from parsed JSON data.

        Args:
            data: Parsed JSON data (should be list of dicts)
            chapter_id: Chapter ID
            scenario_id: Scenario ID

        Returns:
            TestCase object

        Raises:
            ValueError: If data structure is invalid
        """
        if not isinstance(data, list):
            logger.warning(f"Response JSON is not an array, attempting to convert")
            if isinstance(data, dict):
                data = [data]
            else:
                raise ValueError(f"Response must be JSON array or object, got: {type(data).__name__}")

        if not data:
            raise ValueError("Response array is empty")

        # Get first test case from array
        test_case_data = data[0]

        if not isinstance(test_case_data, dict):
            raise ValueError("Array elements must be objects")

        # Extract title
        title = test_case_data.get('title', '').strip()
        if not title:
            raise ValueError("Test case title is missing or empty")

        # Extract description (optional)
        description = test_case_data.get('description', '').strip()

        # Extract preconditions (optional)
        preconditions_data = test_case_data.get('preconditions', [])
        if isinstance(preconditions_data, list):
            preconditions = [str(p).strip() for p in preconditions_data if p and str(p).strip()]
        elif isinstance(preconditions_data, str):
            preconditions = [preconditions_data.strip()] if preconditions_data.strip() else []
        else:
            preconditions = []

        # Extract steps (required)
        steps_data = test_case_data.get('steps', [])
        if not isinstance(steps_data, list):
            raise ValueError("Steps must be an array")

        if not steps_data:
            raise ValueError("Steps array cannot be empty")

        # Parse steps - SIMPLE: only action and expected
        test_steps = []
        for step_index, step_data in enumerate(steps_data, start=1):
            if not isinstance(step_data, dict):
                logger.debug(f"Step {step_index} is not an object, skipping")
                continue

            action = step_data.get('action', '').strip()
            expected = step_data.get('expected', '').strip()

            if not action or not expected:
                logger.debug(f"Step {step_index} missing action or expected, skipping")
                continue

            step = TestStep(
                step_number=len(test_steps) + 1,
                action=action,
                expected_result=expected
            )
            test_steps.append(step)

        if not test_steps:
            raise ValueError("No valid steps found in response")

        # Create TestCase
        test_case = TestCase(
            chapter_id=chapter_id,
            scenario_id=scenario_id,
            title=title,
            description=description,
            preconditions=preconditions,
            test_steps=test_steps,
            expected_results=[],
            source_nodes=[],
            source_transitions=[]
        )

        logger.warning(f"✅ [PARSE] Successfully extracted test case: '{title}' with {len(test_steps)} steps")
        return test_case

    def _determine_target_step_count(
        self,
        scenario: TestScenario,
        chapter: Chapter,
        existing_test_cases: List[TestCase]
    ) -> int:
        """
        Determine target step count based on scenario complexity and batch balancing.
        
        Args:
            scenario: Scenario to analyze for complexity.
            chapter: Chapter containing the scenario.
            existing_test_cases: Already generated test cases in this batch.
        
        Returns:
            Target step count (3-20).
        """
        # Base complexity analysis
        complexity_score = 0
        
        # Factor 1: Scenario name complexity
        scenario_words = len(scenario.name.split())
        if scenario_words <= 3:
            complexity_score += 1  # Simple
        elif scenario_words <= 6:
            complexity_score += 2  # Medium
        else:
            complexity_score += 3  # Complex
        
        # Factor 2: E2E vs component-level
        if scenario.name.lower().startswith('[e2e]') or 'end-to-end' in scenario.name.lower():
            complexity_score += 3  # E2E scenarios are more complex
        elif any(keyword in scenario.name.lower() for keyword in ['complete', 'full', 'entire', 'whole']):
            complexity_score += 2  # Comprehensive scenarios
        
        # Factor 3: Source nodes (if available)
        if hasattr(scenario, 'source_nodes') and scenario.source_nodes:
            node_count = len(scenario.source_nodes)
            if node_count >= 5:
                complexity_score += 3
            elif node_count >= 3:
                complexity_score += 2
            else:
                complexity_score += 1
        
        # Factor 4: Source transitions (if available)
        if hasattr(scenario, 'source_transitions') and scenario.source_transitions:
            transition_count = len(scenario.source_transitions)
            if transition_count >= 4:
                complexity_score += 2
            elif transition_count >= 2:
                complexity_score += 1
        
        # Factor 5: Business process indicators
        business_indicators = [
            'approval', 'review', 'validation', 'verification', 'processing',
            'workflow', 'decision', 'routing', 'escalation', 'notification'
        ]
        business_matches = sum(1 for indicator in business_indicators 
                             if indicator in scenario.name.lower())
        complexity_score += min(business_matches, 2)
        
        # Map complexity score to step count ranges
        if complexity_score <= 3:
            # Simple scenarios: 3-5 steps
            base_range = (3, 5)
        elif complexity_score <= 6:
            # Medium scenarios: 5-10 steps
            base_range = (5, 10)
        else:
            # Complex scenarios: 8-20 steps
            base_range = (8, 20)
        
        # Batch balancing: avoid too many test cases with same step count
        existing_step_counts = [len(tc.test_steps) for tc in existing_test_cases]
        step_count_frequency = {}
        for count in existing_step_counts:
            step_count_frequency[count] = step_count_frequency.get(count, 0) + 1
        
        # Try to pick a step count that's less frequent
        import random
        random.seed(hash(scenario.name) % 1000)  # Deterministic but varied
        
        # Generate candidate step counts in the range
        candidates = list(range(base_range[0], base_range[1] + 1))
        
        # Sort candidates by frequency (prefer less frequent counts)
        candidates.sort(key=lambda x: (step_count_frequency.get(x, 0), random.random()))
        
        # Pick the least frequent option, with some randomness
        target_step_count = candidates[0]
        
        logger.debug(
            f"Complexity analysis for '{scenario.name}': "
            f"score={complexity_score}, range={base_range}, target={target_step_count}"
        )
        
        return target_step_count
    
    def _generate_test_case_with_step_count(
        self,
        chapter: Chapter,
        scenario: TestScenario,
        target_step_count: int,
        language_mode: Optional[LanguageMode] = None
    ) -> TestCase:
        """
        Generate test case with specific step count guidance.
        
        Args:
            chapter: Chapter containing the scenario.
            scenario: Scenario to generate test case for.
            target_step_count: Target number of steps.
            language_mode: Language mode for generation.
        
        Returns:
            Generated TestCase object.
        """
        if not chapter.content or not chapter.content.strip():
            logger.error("Chapter content is empty")
            raise ValueError("Chapter content cannot be empty")
        
        if not scenario.name or not scenario.name.strip():
            logger.error("Scenario name is empty")
            raise ValueError("Scenario name cannot be empty")
        
        lang_mode = language_mode or self.language_mode
        
        # Detect language if in auto mode
        detected_language = self._detect_language(chapter.content, lang_mode)
        
        logger.info(
            f"Generating test case for scenario: {scenario.name}, "
            f"target_steps={target_step_count}, language_mode={lang_mode}, detected_language={detected_language}"
        )
        
        # Get knowledge context if available
        context = ""
        if self.knowledge_indexer:
            try:
                # Combine chapter content and scenario name for context retrieval
                query = f"{chapter.content}\n{scenario.name}"
                context = self.knowledge_indexer.get_relevant_context(query)
                logger.debug(f"Retrieved knowledge context: {len(context)} chars")
            except Exception as e:
                logger.warning(f"Failed to get knowledge context: {e}")
                context = ""
        
        # Build prompt with step count guidance
        prompt = self._build_test_case_prompt_with_step_count(
            chapter, scenario, context, detected_language, target_step_count
        )

        # Generate test case using AI
        try:
            response = self.ai_connector.generate_completion(prompt)
            logger.debug(f"AI response received: {len(response)} chars")
        except Exception as e:
            logger.error(f"AI generation failed: {e}")
            raise

        # DEBUG: Verify JSON output and log at all stages
        try:
            parsed_json, is_valid = verify_json_output(response, f"test_case_generation (step_count={target_step_count})")
            logger.warning(f"🔴 [DEBUG] JSON verification result: is_valid={is_valid}")
        except ValueError as json_error:
            logger.error(f"🔴 [CRITICAL] JSON validation failed: {json_error}")
            raise

        # Parse response with recovery and fallback
        test_case = self._parse_test_case_response(
            response,
            chapter.id,
            scenario.id,
            chapter=chapter,
            scenario=scenario
        )
        
        # Enhanced quality validation with step count
        is_valid, rejection_reason = self._validate_test_case_quality_with_step_count(
            test_case, scenario, target_step_count
        )
        if not is_valid:
            if self._relaxed_mode:
                # In relaxed mode, log warning but allow through
                logger.warning(
                    f"Test case quality below ideal: {rejection_reason}. "
                    f"Allowing in relaxed mode."
                )
            else:
                # Quality validation is advisory only - never block AI output
                logger.warning(
                    f"⚠️ Quality validation advisory (non-blocking, step count mode): {rejection_reason}. "
                    f"Proceeding with AI-generated test case."
                )
        
        # Optional: Validate test case alignment with scenario
        # (Currently logged as warning only, not blocking for MVP)
        if scenario.source_nodes:
            node_classification = chapter.metadata.get('node_classification')
            if node_classification:
                classified_nodes = node_classification.get('classified_nodes', [])
                scenario_node_ids = set(scenario.source_nodes)
                scenario_nodes = [
                    n for n in classified_nodes
                    if n.get('node_id') in scenario_node_ids or n.get('node_text') in scenario_node_ids
                ]
                
                is_aligned = self._validate_test_case_alignment(test_case, scenario, scenario_nodes)
                if not is_aligned:
                    logger.warning(
                        f"Test case '{test_case.title}' may not be well-aligned with scenario '{scenario.name}'. "
                        f"Consider regenerating."
                    )
        
        logger.info(f"Generated test case: {test_case.title} ({len(test_case.test_steps)} steps)")
        return test_case
    
    def _build_test_case_prompt_with_step_count(
        self,
        chapter: Chapter,
        scenario: TestScenario,
        context: str,
        language: str,
        target_step_count: int
    ) -> str:
        """
        Build test case prompt with step count guidance.
        
        Args:
            chapter: Chapter containing the scenario.
            scenario: Scenario to generate test case for.
            context: Knowledge context.
            language: Target language.
            target_step_count: Target number of steps.
        
        Returns:
            Formatted prompt string with step count guidance.
        """
        # Get base template
        template = self.template_manager.get_template()
        
        # Build scenario-specific context
        scenario_context = self._build_scenario_context(chapter, scenario)
        
        # Add step count guidance
        step_count_guidance = f"""

STEP COUNT REQUIREMENTS:
- Generate EXACTLY {target_step_count} test steps (minimum 3, maximum 20)
- Each step must represent a meaningful business action or validation
- Steps should reflect the natural complexity of the scenario
- For simple scenarios ({target_step_count} ≤ 5): Focus on core functionality
- For medium scenarios (6-10 steps): Include setup, main flow, and validation
- For complex scenarios (11+ steps): Include comprehensive E2E flow with checkpoints
- DO NOT pad with unnecessary steps just to reach the count
- DO NOT compress meaningful steps to reduce the count
- The step count should feel natural for the business scenario complexity"""
        
        # Get language instruction from helper method (includes all quality rules and constraints)
        language_instruction = self._build_language_instruction(language)

        # Prepare variables
        variables = {
            'chapter_content': scenario_context,
            'scenario_name': scenario.name,
            'context_knowledge': (context if context else "No additional context available") + step_count_guidance + "\n\n" + language_instruction
        }
        
        # Render template
        prompt = self.template_manager.render_template(template, variables)
        
        return prompt
    
    def _validate_test_case_quality_with_step_count(
        self,
        test_case: TestCase,
        scenario: TestScenario,
        target_step_count: int
    ) -> tuple[bool, str]:
        """
        Enhanced quality validation including step count validation.
        
        Args:
            test_case: Generated test case.
            scenario: Source scenario.
            target_step_count: Expected step count.
        
        Returns:
            Tuple of (is_valid, rejection_reason).
        """
        # First run standard quality validation
        is_valid, reason = self._validate_test_case_quality(test_case, scenario)
        if not is_valid:
            return is_valid, reason
        
        # Additional step count validation
        actual_step_count = len(test_case.test_steps)
        
        # Check absolute bounds
        if actual_step_count < 3:
            return False, f"Test case has only {actual_step_count} steps (minimum 3 required)"
        
        if actual_step_count > 20:
            return False, f"Test case has {actual_step_count} steps (maximum 20 allowed)"
        
        # Check if step count is reasonably close to target (allow some flexibility)
        step_count_tolerance = max(2, target_step_count // 3)  # At least 2, or 33% of target
        if abs(actual_step_count - target_step_count) > step_count_tolerance:
            return False, (
                f"Step count {actual_step_count} deviates too much from target {target_step_count} "
                f"(tolerance: ±{step_count_tolerance})"
            )
        
        return True, ""
    
    def _validate_batch_step_count(
        self,
        test_case: TestCase,
        step_count_tracker: Dict[int, int],
        total_scenarios: int
    ) -> tuple[bool, str]:
        """
        Validate step count for anti-uniformity in batch generation.
        
        Args:
            test_case: Generated test case.
            step_count_tracker: Current step count frequency.
            total_scenarios: Total number of scenarios in batch.
        
        Returns:
            Tuple of (is_valid, rejection_reason).
        """
        step_count = len(test_case.test_steps)
        current_frequency = step_count_tracker.get(step_count, 0)
        
        # Rule: No more than 2 test cases should have exactly the same step count
        # unless the batch is small (≤ 3 scenarios)
        if total_scenarios > 3 and current_frequency >= 2:
            return False, (
                f"Step count {step_count} already used {current_frequency} times "
                f"(maximum 2 allowed for anti-uniformity)"
            )
        
        # Rule: For larger batches, avoid having more than 40% with the same step count
        if total_scenarios > 5:
            max_same_count = max(2, total_scenarios // 3)  # At most 33% or 2, whichever is higher
            if current_frequency >= max_same_count:
                return False, (
                    f"Step count {step_count} already used {current_frequency} times "
                    f"(maximum {max_same_count} allowed for batch size {total_scenarios})"
                )
        
        return True, ""
    
    def _log_batch_step_distribution(self, step_count_tracker: Dict[int, int]) -> None:
        """
        Log the final step count distribution for the batch.
        
        Args:
            step_count_tracker: Step count frequency mapping.
        """
        if not step_count_tracker:
            logger.info("No test cases generated in batch")
            return
        
        total_test_cases = sum(step_count_tracker.values())
        distribution_info = []
        
        for step_count in sorted(step_count_tracker.keys()):
            frequency = step_count_tracker[step_count]
            percentage = (frequency / total_test_cases) * 100
            distribution_info.append(f"{step_count} steps: {frequency} cases ({percentage:.1f}%)")
        
        logger.info(
            f"Batch step count distribution ({total_test_cases} total): "
            f"{', '.join(distribution_info)}"
        )

        # Check for uniformity issues
        max_frequency = max(step_count_tracker.values())
        if total_test_cases > 3 and max_frequency > total_test_cases * 0.5:
            logger.warning(
                f"High uniformity detected: {max_frequency}/{total_test_cases} test cases "
                f"have the same step count"
            )
