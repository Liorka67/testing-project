"""
Scenario generation for test cases.

Enhanced with senior QA level testing that goes beyond requirement mapping
to include complex business logic, rule combinations, negative scenarios, and edge cases.
"""
import json
import logging
import re
from typing import List, Optional, Literal, Dict, Any
from app.core.models import Chapter, TestScenario, SystemModel, Risk, RiskMap
from app.generation.ai_connector import AIServiceConnector
from app.knowledge.indexer import KnowledgeIndexer
from app.generation.priority_analyzer import PriorityAnalyzer
from app.generation.chapter_analyzer import ChapterAnalyzer
from app.generation.coverage_analyzer import CoverageAnalyzer
from app.generation.senior_qa_generator import SeniorQAGenerator
from app.generation.language_validator import (
    get_language_instruction,
    validate_hebrew_output,
    detect_english_words,
    log_language_validation,
    build_hebrew_scenario_prompt,
    build_english_scenario_prompt
)
from app.generation.language_healer import (
    heal_scenario_list,
    detect_english_words as detect_for_healing
)
from app.generation.debug_json_flow import verify_json_output
from app.generation.json_cleaner import clean_json_response

logger = logging.getLogger(__name__)

LanguageMode = Literal["auto", "hebrew", "english"]
GenerationMode = Literal["business_only", "integration_only", "mixed"]


class ScenarioGenerator:
    """
    Generates test scenario names from chapter content.
    
    Uses AI service with knowledge context to generate relevant scenario names.
    """
    
    def __init__(
        self,
        ai_connector: AIServiceConnector,
        knowledge_indexer: Optional[KnowledgeIndexer] = None,
        min_scenarios: int = 5,
        language_mode: LanguageMode = "auto",
        generation_mode: GenerationMode = "business_only"
    ):
        """
        Initialize ScenarioGenerator.

        Args:
            ai_connector: AI service connector for generation.
            knowledge_indexer: Optional knowledge indexer for context.
            min_scenarios: Minimum number of scenarios to generate.
            language_mode: Language mode - "auto", "hebrew", or "english".
            generation_mode: Generation mode - "business_only" (default), "integration_only", or "mixed".
        """
        self.ai_connector = ai_connector
        self.knowledge_indexer = knowledge_indexer
        self.min_scenarios = min_scenarios
        self.language_mode = language_mode
        self.generation_mode = generation_mode

        # Initialize intelligent analyzers
        self.priority_analyzer = PriorityAnalyzer()
        self.chapter_analyzer = ChapterAnalyzer()
        self.coverage_analyzer = CoverageAnalyzer()

        logger.info(
            f"ScenarioGenerator initialized with min_scenarios={min_scenarios}, "
            f"language_mode={language_mode}, generation_mode={generation_mode}"
        )
    
    def generate_scenarios(
        self,
        chapter: Chapter,
        num_scenarios: Optional[int] = None,
        language_mode: Optional[LanguageMode] = None,
        test_types: Optional[List[str]] = None,
        images: Optional[List[str]] = None
    ) -> List[TestScenario]:
        """
        Generate scenarios with one API call per test type.

        If multiple test types are selected, generates num_scenarios for EACH type
        separately, resulting in num_scenarios × len(test_types) total scenarios.

        Args:
            chapter: Chapter to generate scenarios for.
            num_scenarios: Number of scenarios per test type. If None, uses min_scenarios.
            language_mode: Override language mode for this generation.
            test_types: List of test type keys to generate (e.g. ['functional', 'permissions', 'ui']).
            images: Optional list of base64-encoded images from the document.

        Returns:
            List of TestScenario objects.

        Raises:
            ValueError: If chapter content is empty.
        """
        logger.warning("=" * 80)
        logger.warning("GENERATE_SCENARIOS CALLED")
        logger.warning("=" * 80)

        if not chapter.content or not chapter.content.strip():
            logger.error("Chapter content is empty")
            raise ValueError("Chapter content cannot be empty")

        count = num_scenarios or self.min_scenarios
        lang_mode = language_mode or self.language_mode

        # Detect language if in auto mode
        detected_language = self._detect_language(chapter.content, lang_mode)
        lang_code = "he" if detected_language == "hebrew" else "en"

        # Normalize test_types
        if not test_types:
            test_types = ['functional']

        total_expected = count * len(test_types)
        logger.warning(f"Generating {count} scenarios × {len(test_types)} types = {total_expected} total for chapter: {chapter.name}")
        if images:
            logger.info(f"📷 {len(images)} document images available for multimodal generation")

        # Prepare content once (shared across all type calls)
        content_to_send = self._prepare_content(chapter.content)
        logger.info(f"Content prepared: {len(content_to_send)} chars (original: {len(chapter.content)} chars)")

        # Generate scenarios for each test type separately
        all_scenarios = []

        for test_type in test_types:
            logger.warning(f"🔄 Generating {count} scenarios for type: {test_type}")

            type_scenarios = self._generate_for_single_type(
                chapter=chapter,
                count=count,
                content_to_send=content_to_send,
                lang_code=lang_code,
                detected_language=detected_language,
                test_type=test_type,
                images=images
            )

            # Tag each scenario with its test_type
            for scenario in type_scenarios:
                scenario.metadata['test_type'] = test_type

            all_scenarios.extend(type_scenarios)
            logger.warning(f"✅ Type '{test_type}': generated {len(type_scenarios)} scenarios")

        logger.warning("=" * 80)
        logger.warning(f"TOTAL GENERATED: {len(all_scenarios)} scenarios (expected {total_expected})")
        logger.warning("=" * 80)

        return all_scenarios

    def _generate_for_single_type(
        self,
        chapter: Chapter,
        count: int,
        content_to_send: str,
        lang_code: str,
        detected_language: str,
        test_type: str,
        images: Optional[List[str]] = None
    ) -> List[TestScenario]:
        """
        Generate scenarios for a single test type via one API call.

        Args:
            chapter: Chapter to generate scenarios for.
            count: Number of scenarios to generate.
            content_to_send: Prepared chapter content.
            lang_code: Language code ('he' or 'en').
            detected_language: Detected language string.
            test_type: Single test type key.
            images: Optional list of base64-encoded images from the document.

        Returns:
            List of TestScenario objects for this type.
        """
        # Calculate max_tokens for this batch
        base_tokens = 1500
        per_scenario_tokens = 300
        max_tokens = max(3000, base_tokens + (count * per_scenario_tokens))

        try:
            # Build prompt for this specific test type
            if lang_code == "he":
                system_prompt, prompt = build_hebrew_scenario_prompt(count, content_to_send, test_types=[test_type])
            else:
                system_prompt, prompt = build_english_scenario_prompt(count, content_to_send, test_types=[test_type])

            # Log the prompt
            logger.warning(f"📋 [TYPE: {test_type}] Prompt length: system={len(system_prompt)}, user={len(prompt)}")
            logger.warning(f"📋 [TYPE: {test_type}] max_tokens={max_tokens}")

            # API call (with images if available)
            response = self.ai_connector.generate_completion(
                prompt,
                system_prompt=system_prompt,
                max_tokens=max_tokens,
                images=images
            )
            logger.warning(f"API CALL COUNT: {self.ai_connector._api_call_count}")

            # Verify JSON
            try:
                parsed_json, is_valid = verify_json_output(response, f"scenario_generation_{test_type}")
                logger.warning(f"🔴 [DEBUG] JSON verification for {test_type}: is_valid={is_valid}")
            except ValueError as json_error:
                logger.error(f"🔴 [CRITICAL] JSON validation failed for {test_type}: {json_error}")
                raise

            # Parse scenarios
            scenarios = self._parse_and_create_scenarios(response, chapter, "optimized")

            # AUTO-FIX language for Hebrew mode
            if detected_language == "hebrew" and scenarios:
                scenarios, healing_summary = heal_scenario_list(scenarios, self.ai_connector, lang_code)
                if healing_summary['healed_count'] > 0:
                    logger.warning(f"🔧 [AUTO-FIX] Healed {healing_summary['healed_count']} scenarios for type {test_type}")

            # Ensure we have the requested count
            if not scenarios:
                logger.error(f"No scenarios generated for type {test_type}, using fallback")
                scenarios = self._create_fallback_scenarios(chapter, count, lang_code)
            elif len(scenarios) < count:
                missing = count - len(scenarios)
                logger.warning(f"⚠️ Type {test_type}: got {len(scenarios)}, need {missing} more")
                fallback = self._create_fallback_scenarios(chapter, missing, lang_code)
                scenarios.extend(fallback)

            return scenarios[:count]  # Trim to exact count

        except Exception as e:
            logger.error(f"Generation failed for type {test_type}: {e}")
            return self._create_fallback_scenarios(chapter, count, lang_code)
    
    def export_node_classification(
        self,
        chapter: Chapter,
        output_path: str = "node_classification_review.json"
    ) -> Optional[str]:
        """
        Export node classification for review before generation.
        
        This allows reviewing the extracted and classified nodes to verify
        that business nodes are correctly identified before generating scenarios.
        
        Args:
            chapter: Chapter with classified nodes in metadata.
            output_path: Path to save classification review file.
        
        Returns:
            Path to exported file, or None if no classification available.
        """
        if 'node_classification' not in chapter.metadata:
            logger.warning("No node classification found in chapter metadata")
            return None
        
        classification_data = chapter.metadata['node_classification']
        
        # Build review data
        review_data = {
            'chapter_id': chapter.id,
            'chapter_name': chapter.name,
            'classification_summary': classification_data.get('summary', {}),
            'classified_nodes': classification_data.get('classified_nodes', []),
            'review_instructions': {
                'business_nodes': 'These nodes WILL be used for scenario generation',
                'technical_nodes': 'These nodes will be EXCLUDED in business_only mode',
                'noise_nodes': 'These nodes will be EXCLUDED in business_only mode',
                'how_to_fix': 'If classification is incorrect, update the source document to be more explicit about business vs technical content'
            }
        }
        
        # Save to file
        try:
            import json
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(review_data, f, ensure_ascii=False, indent=2)
            logger.info(f"Node classification exported to: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to export node classification: {e}")
            return None
    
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
            logger.error("Detected English language (default)")
            return "english"

    def _prepare_content(self, content: str, max_chars: int = 6000) -> str:
        """
        Prepare chapter content for the AI prompt.

        Extracts the most meaningful parts of the document:
        - If content fits within max_chars, use it all.
        - If longer, extract three sections: beginning (intro/structure),
          middle (core requirements), and end (business rules/edge cases).

        Args:
            content: Full chapter content.
            max_chars: Maximum characters to send (default 6000).

        Returns:
            Prepared content string.
        """
        if len(content) <= max_chars:
            logger.info(f"📄 [CONTENT] Sending full content: {len(content)} chars")
            return content.strip()

        # Extract three meaningful sections: beginning + middle + end
        section_size = max_chars // 3  # ~2000 chars each

        # Beginning: document intro, structure, definitions
        beginning = content[:section_size]

        # Middle: core requirements and flows
        mid_start = (len(content) - section_size) // 2
        middle = content[mid_start:mid_start + section_size]

        # End: business rules, edge cases, constraints
        ending = content[-section_size:]

        prepared = (
            f"{beginning}\n"
            f"...[CONTENT SECTION BREAK - MIDDLE SECTION]...\n"
            f"{middle}\n"
            f"...[CONTENT SECTION BREAK - FINAL SECTION]...\n"
            f"{ending}"
        )

        final_length = len(prepared)
        logger.info(
            f"📄 [CONTENT] Document too long ({len(content)} chars). "
            f"Extracted 3 sections of ~{section_size} chars each. "
            f"Sending {final_length} chars to AI."
        )
        return prepared.strip()

    def _create_fallback_scenarios(self, chapter: Chapter, count: int, lang_code: str = "en") -> List[TestScenario]:
        """
        Create minimal fallback scenarios based on chapter name with proper categorization.

        Args:
            chapter: Chapter to generate scenarios for.
            count: Number of scenarios to generate.
            lang_code: Language code ("he" for Hebrew, "en" for English).

        Returns:
            List of fallback TestScenario objects with proper categories.
        """
        scenarios = []
        base_name = chapter.name.replace("Chapter ", "").replace("Chapter", "").strip()

        # Define base scenario templates with SENIOR QA CATEGORIES
        # Format: (description, category, priority, risk_score)
        if lang_code == "he":
            # Hebrew templates
            scenario_templates = [
                ("נתיב אופטימלי - פעולה תקינה", "FUNCTIONAL", "MEDIUM", 9.0),
                ("כלל עסקי - מספר אילוצים חלים", "BUSINESS_RULE", "HIGH", 18.0),
                ("מקרה שלילי - קלט לא תקין נדחה", "NEGATIVE", "HIGH", 20.0),
                ("מקרה קצה - תנאי גבולי", "EDGE_CASE", "MEDIUM", 12.0),
                ("אינטגרציה - זרימת עבודה רב-שלבית", "INTEGRATION", "MEDIUM", 14.0),
            ]
        else:
            # English templates
            scenario_templates = [
                ("Happy Path - Valid operation", "FUNCTIONAL", "MEDIUM", 9.0),
                ("Business Rule - Multiple constraints apply", "BUSINESS_RULE", "HIGH", 18.0),
                ("Negative Case - Invalid input rejected", "NEGATIVE", "HIGH", 20.0),
                ("Edge Case - Boundary condition", "EDGE_CASE", "MEDIUM", 12.0),
                ("Integration - Multi-step workflow", "INTEGRATION", "MEDIUM", 14.0),
            ]

        for i in range(count):
            if i < len(scenario_templates):
                suffix, category, priority, risk_score = scenario_templates[i]
            else:
                # Cycle through categories for additional scenarios
                idx = i % len(scenario_templates)
                suffix, category, priority, risk_score = scenario_templates[idx]
                suffix = f"{suffix} (variation {i // len(scenario_templates) + 1})"

            scenario = TestScenario(
                chapter_id=chapter.id,
                source_document_id=chapter.source_document_id,
                name=f"{base_name} - {suffix}",
                description=f"Fallback {category.lower()} scenario for {base_name}",
                category=category,
                priority=priority,
                risk_score=risk_score,
                impact_score=4.0,
                likelihood_score=risk_score / 4.0 if risk_score > 0 else 2.0,
                rationale=f"Senior QA fallback {category} scenario"
            )
            scenarios.append(scenario)

        logger.warning(f"Created {len(scenarios)} fallback scenarios with categories")
        return scenarios

    def _parse_and_create_scenarios(
        self,
        response: str,
        chapter: Chapter,
        test_type: str
    ) -> List[TestScenario]:
        """
        Parse JSON-only response array into TestScenario objects.

        Expected format: [{"title": "...", "steps": [...]}]

        Args:
            response: JSON response string
            chapter: Chapter for scenarios
            test_type: Type of generation

        Returns:
            List of TestScenario objects
        """
        # CRITICAL: This method MUST use JSON only
        # NO fallback to plain-text parsing
        # Any failure here indicates the AI is not following JSON format

        try:
            clean = clean_json_response(response)

            # ===== JSON PARSING ONLY =====
            logger.warning("🔴 [PARSE] Attempting JSON parse (JSON-ONLY, no fallback)")
            parsed = json.loads(clean)
            logger.warning("✅ [PARSE] JSON parse SUCCESS - proceeding with scenario extraction")

            if not isinstance(parsed, list):
                logger.error("❌ [PARSE] Response is not JSON array - FAILURE")
                raise ValueError(f"Response must be JSON array, got: {type(parsed).__name__}")

        except json.JSONDecodeError as e:
            logger.error("=" * 80)
            logger.error("🔴 [CRITICAL FAILURE] JSON PARSE ERROR - NO FALLBACK ALLOWED")
            logger.error("=" * 80)
            logger.error(f"JSON Error: {e}")
            logger.error(f"Error at line {e.lineno}, column {e.colno}")
            logger.error(f"Response (first 500 chars): {response[:500]}")
            logger.error("=" * 80)
            logger.error("This indicates the AI is NOT returning valid JSON.")
            logger.error("Check the system prompt and AI model output format.")
            logger.error("=" * 80)
            raise ValueError(f"JSON Parse Error (NO FALLBACK): {e}")

        except Exception as e:
            logger.error("=" * 80)
            logger.error("🔴 [CRITICAL FAILURE] RESPONSE PARSING ERROR - NO FALLBACK ALLOWED")
            logger.error("=" * 80)
            logger.error(f"Parse Error: {type(e).__name__}: {e}")
            logger.error(f"Response (first 500 chars): {response[:500]}")
            logger.error("=" * 80)
            raise ValueError(f"Parse Error (NO FALLBACK): {e}")

        # Build scenario objects
        scenarios = []
        for item in parsed:
            try:
                if not isinstance(item, dict):
                    continue

                # Extract title (required)
                title = item.get("title", "").strip()
                if not title:
                    logger.debug("Scenario missing title, skipping")
                    continue

                # Extract steps to validate structure
                steps = item.get("steps", [])
                if not isinstance(steps, list) or not steps:
                    logger.debug(f"Scenario '{title}' has no steps, skipping")
                    continue

                # Validate that steps have action and expected
                valid_steps = 0
                for step in steps:
                    if isinstance(step, dict):
                        action = step.get("action", "").strip()
                        expected = step.get("expected", "").strip()
                        if action and expected:
                            valid_steps += 1

                if valid_steps < 3:
                    logger.debug(f"Scenario '{title}' has only {valid_steps} valid steps, skipping")
                    continue

                # Infer category from title
                combined = title.lower()
                if any(word in combined for word in ["invalid", "error", "reject", "fails", "violation"]):
                    category = "NEGATIVE"
                elif any(word in combined for word in ["rule", "combine", "multiple", "conflict"]):
                    category = "BUSINESS_RULE"
                elif any(word in combined for word in ["boundary", "edge", "limit", "concurrent", "timing"]):
                    category = "EDGE_CASE"
                else:
                    category = "FUNCTIONAL"

                # Category settings
                category_settings = {
                    "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},
                    "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0},
                    "EDGE_CASE": {"priority": "MEDIUM", "risk_score": 12.0},
                    "FUNCTIONAL": {"priority": "MEDIUM", "risk_score": 9.0}
                }
                settings = category_settings.get(category, category_settings["FUNCTIONAL"])

                # Create scenario
                scenario = TestScenario(
                    chapter_id=chapter.id,
                    source_document_id=chapter.source_document_id,
                    name=title,
                    description=f"{category} test scenario",
                    category=category,
                    priority=settings["priority"],
                    risk_score=settings["risk_score"],
                    impact_score=4.0,
                    likelihood_score=settings["risk_score"] / 4.0 if settings["risk_score"] > 0 else 2.0,
                    rationale=f"Senior QA {category} scenario",
                    metadata={
                        "generation_method": "json_structured",
                        "test_type": test_type,
                        "category": category,
                        "step_count": valid_steps
                    }
                )
                scenarios.append(scenario)

            except Exception as e:
                logger.debug(f"Failed to parse scenario: {e}")
                continue

        # Fallback if parsing failed
        if not scenarios:
            scenarios = self._create_minimal_fallback_scenarios(chapter, test_type)

        return self._enforce_category_distribution(scenarios, test_type)

    def _enforce_category_distribution(
        self,
        scenarios: List[TestScenario],
        stage_name: str
    ) -> List[TestScenario]:
        """
        Analyze and log scenario category distribution.
        Target: 30% FUNCTIONAL, 30% BUSINESS_RULE, 20% NEGATIVE, 20% EDGE_CASE

        Does NOT force redistribution - respects AI's intelligent categorization.
        Only logs analysis for visibility.
        """
        if not scenarios:
            return scenarios

        total = len(scenarios)
        distribution = {}

        # Count scenarios by category
        for scenario in scenarios:
            category = scenario.category or "FUNCTIONAL"
            if category not in distribution:
                distribution[category] = 0
            distribution[category] += 1

        # Log distribution
        logger.warning("=" * 80)
        logger.warning(f"SCENARIO CATEGORY DISTRIBUTION ({total} total):")
        target = {
            "FUNCTIONAL": "30%",
            "BUSINESS_RULE": "30%",
            "NEGATIVE": "20%",
            "EDGE_CASE": "20%"
        }
        for category in ["FUNCTIONAL", "BUSINESS_RULE", "NEGATIVE", "EDGE_CASE", "INTEGRATION"]:
            count = distribution.get(category, 0)
            pct = round((count / total * 100), 1) if total > 0 else 0
            target_pct = target.get(category, "N/A")
            logger.warning(f"  {category:15} : {count:3} ({pct:5}% actual) target: {target_pct}")
        logger.warning("=" * 80)

        return scenarios

    def _create_minimal_fallback_scenarios(
        self,
        chapter: Chapter,
        test_type: str,
        count: int = 3
    ) -> List[TestScenario]:
        """
        Create minimal fallback scenarios when parsing completely fails.
        Includes proper categorization and risk assessment.
        """
        scenarios = []
        first_words = chapter.name.split()[:2]
        base_name = ' '.join(first_words) if first_words else "Test Scenario"

        # Templates with categories for senior QA approach
        templates = [
            (f"FUNCTIONAL: {base_name} - happy path operation", "FUNCTIONAL", "MEDIUM", 9.0),
            (f"BUSINESS_RULE: {base_name} - rule validation", "BUSINESS_RULE", "HIGH", 18.0),
            (f"NEGATIVE: {base_name} - error handling", "NEGATIVE", "HIGH", 20.0),
        ]

        for i, (template, category, priority, risk_score) in enumerate(templates[:count]):
            scenario = TestScenario(
                chapter_id=chapter.id,
                source_document_id=chapter.source_document_id,
                name=template,
                description=f"Minimal fallback {category.lower()} scenario",
                category=category,
                priority=priority,
                risk_score=risk_score,
                impact_score=4.0,
                likelihood_score=risk_score / 4.0 if risk_score > 0 else 2.0,
                rationale=f"Fallback {test_type} scenario (parsing failed)",
                metadata={"generation_method": "minimal_fallback", "test_type": test_type}
            )
            scenarios.append(scenario)

        return scenarios

    def _deduplicate_scenarios(self, scenarios: List[TestScenario]) -> List[TestScenario]:
        """
        Remove duplicate scenarios by name.
        """
        seen = set()
        unique = []
        for scenario in scenarios:
            if scenario.name not in seen:
                seen.add(scenario.name)
                unique.append(scenario)
        return unique

    def _validate_and_fix_hebrew_scenarios(
        self,
        scenarios: List[TestScenario],
        lang_code: str,
        chapter: Chapter,
        original_response: str
    ) -> List[TestScenario]:
        """
        Validate Hebrew scenarios for English contamination and apply fixes.

        For Hebrew mode: Check each scenario for English words.
        If found: Log warning but keep scenario (don't fail entire generation).
        If heavily contaminated: Mark in metadata for review.

        Args:
            scenarios: Parsed scenarios to validate
            lang_code: Language code ("he")
            chapter: Chapter being processed
            original_response: Original API response for debugging

        Returns:
            Validated scenarios (with metadata updated if issues found)
        """
        if lang_code != "he" or not scenarios:
            return scenarios

        contaminated_scenarios = []
        validated_scenarios = []

        for scenario in scenarios:
            # Check scenario name, description, and any text fields
            text_to_check = f"{scenario.name} {scenario.description}"

            has_english, english_words = detect_english_words(text_to_check, language="he")

            if has_english:
                # Log warning but keep the scenario
                logger.warning(
                    f"⚠️ Hebrew scenario has English: '{scenario.name}' "
                    f"(found: {', '.join(english_words[:3])})"
                )

                # Add contamination info to metadata for tracking
                if not scenario.metadata:
                    scenario.metadata = {}
                scenario.metadata["language_warnings"] = {
                    "has_english_words": True,
                    "detected_words": english_words[:5],
                    "contamination_count": len(english_words)
                }

                contaminated_scenarios.append(scenario)
            else:
                # Scenario is clean
                log_language_validation(text_to_check, "he", is_valid=True)

            validated_scenarios.append(scenario)

        if contaminated_scenarios:
            logger.warning(f"⚠️ Language validation: {len(contaminated_scenarios)} scenarios with English contamination")
            logger.warning(f"   Total scenarios: {len(scenarios)}")
            logger.warning(f"   Clean scenarios: {len(scenarios) - len(contaminated_scenarios)}")
            logger.warning("   Note: Scenarios kept for generation. Consider regenerating if quality is poor.")

        return validated_scenarios

    def _filter_business_only(self, scenarios: List[TestScenario]) -> List[TestScenario]:
        """
        Filter scenarios to keep only business-focused scenarios.
        
        Rejects scenarios that mainly describe:
        - Updates between systems
        - Interface management
        - Synchronization
        - Generic platform interaction
        - System-centric naming (starting with "the system", "the platform", etc.)
        - Vague analytical descriptions
        
        Unless they are explicitly the business goal.
        
        Args:
            scenarios: List of scenarios to filter.
        
        Returns:
            Filtered list containing only business-focused scenarios.
        """
        # Technical/integration keywords that indicate non-business scenarios
        technical_keywords = [
            # System integration patterns
            'system integration', 'platform integration', 'integration between',
            'updates between', 'update between', 'synchronization between', 'sync between',
            'interface management', 'interface between', 'interface synchronization',
            'data synchronization', 'data sync', 'system synchronization', 'system sync',
            
            # Generic system patterns
            'generic workflow', 'generic process', 'generic system',
            'platform workflow', 'platform process', 'platform management',
            'system workflow', 'system process', 'system management',
            
            # Technical linkage patterns
            'linkage between', 'connection between', 'communication between',
            'exchange between', 'transfer between', 'handoff between systems',
            
            # Infrastructure patterns
            'infrastructure', 'middleware', 'api integration', 'service integration',
            'database synchronization', 'database sync', 'data exchange',
            
            # Hebrew technical patterns
            'שקוף נתונים', 'סנכרון בין מערכות', 'עדכונים בין מערכות',
            'ניהול ממשקים', 'עדכון טכני', 'אינטגרציה בין',
        ]
        
        # System-centric naming patterns (forbidden in business_only mode)
        system_centric_patterns = [
            'the system ', 'the platform ', 'the module ', 'the application ',
            'system validates', 'system processes', 'system handles', 'system manages',
            'platform validates', 'platform processes', 'platform handles', 'platform manages',
            # Hebrew system-centric patterns
            'המערכת מטפלת', 'המערכת מעבדת', 'המערכת מנהלת', 'המערכת בודקת',
            'הפלטפורמה מטפלת', 'הפלטפורמה מעבדת',
        ]
        
        # Vague/analytical patterns (forbidden in business_only mode)
        vague_patterns = [
            'understanding which', 'describing the', 'managing interfaces',
            'workflow handling', 'data exists', 'process overview',
            'system architecture', 'platform architecture',
            # Hebrew vague patterns
            'להבין איזה', 'תרחיש שמתאר', 'ניהול ממשקים',
            'חשוב שהמערכת', 'אילו עדכונים', 'תהליך כללי',
        ]
        
        filtered_scenarios = []
        rejected_count = 0
        
        for scenario in scenarios:
            scenario_name_lower = scenario.name.lower()
            
            # Check if scenario name contains technical keywords
            is_technical = any(keyword in scenario_name_lower for keyword in technical_keywords)
            
            # Check if scenario name uses system-centric patterns
            is_system_centric = any(pattern in scenario_name_lower for pattern in system_centric_patterns)
            
            # Check if scenario name is vague/analytical
            is_vague = any(pattern in scenario_name_lower for pattern in vague_patterns)
            
            if is_technical:
                logger.debug(f"Rejected technical scenario: {scenario.name}")
                rejected_count += 1
            elif is_system_centric:
                logger.debug(f"Rejected system-centric scenario: {scenario.name}")
                rejected_count += 1
            elif is_vague:
                logger.debug(f"Rejected vague/analytical scenario: {scenario.name}")
                rejected_count += 1
            else:
                filtered_scenarios.append(scenario)
        
        if rejected_count > 0:
            logger.info(f"Filtered out {rejected_count} non-business scenarios in business_only mode")
        
        return filtered_scenarios
    
    def _filter_integration_only(self, scenarios: List[TestScenario]) -> List[TestScenario]:
        """
        Filter scenarios to keep only integration/technical scenarios.
        
        Keeps scenarios that describe:
        - Updates between systems
        - Interface management
        - Synchronization
        - Platform interaction
        
        Args:
            scenarios: List of scenarios to filter.
        
        Returns:
            Filtered list containing only integration/technical scenarios.
        """
        # Technical/integration keywords that indicate integration scenarios
        technical_keywords = [
            'system integration', 'platform integration', 'integration between',
            'updates between', 'update between', 'synchronization between', 'sync between',
            'interface management', 'interface between', 'interface synchronization',
            'data synchronization', 'data sync', 'system synchronization', 'system sync',
            'generic workflow', 'platform workflow', 'system workflow',
            'linkage between', 'connection between', 'communication between',
            'exchange between', 'transfer between', 'handoff between systems',
            'infrastructure', 'middleware', 'api integration', 'service integration',
        ]
        
        filtered_scenarios = []
        
        for scenario in scenarios:
            scenario_name_lower = scenario.name.lower()
            
            # Check if scenario name contains technical keywords
            is_technical = any(keyword in scenario_name_lower for keyword in technical_keywords)
            
            if is_technical:
                filtered_scenarios.append(scenario)
        
        logger.info(f"Kept {len(filtered_scenarios)} integration/technical scenarios in integration_only mode")
        
        return filtered_scenarios

    def _extract_chapter_keywords(self, text: str, max_keywords: int = 50) -> List[str]:
        """
        Safe simplified keyword extraction after refactor.
        Prevents crashes from leftover legacy logic.
        """
        if not text:
            return []

        import re

        words = re.findall(r'\b\w+\b', text.lower())

        seen = set()
        keywords = []

        for word in words:
            if word not in seen:
                seen.add(word)
                keywords.append(word)

        return keywords[:max_keywords]
    
    def _build_scenario_prompt(
        self,
        chapter: Chapter,
        num_scenarios: int,
        context: str,
        language: str,
        flow_structure: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Build prompt for scenario generation using extracted flow structure and generation mode.
        
        Args:
            chapter: Chapter to generate scenarios for.
            num_scenarios: Number of scenarios to generate.
            context: Knowledge context.
            language: Target language ("hebrew" or "english").
            flow_structure: Extracted flow structure with nodes and transitions.
        
        Returns:
            Formatted prompt string.
        """
        language_instruction = ""
        if language == "hebrew":
            language_instruction = "\n- Generate all scenario names in Hebrew"
        else:
            language_instruction = "\n- Generate all scenario names in English"
        
        # Build flow structure section if available
        flow_section = ""
        if flow_structure and flow_structure.get('classified_nodes'):
            # Filter to business nodes only in business_only mode
            if self.generation_mode == "business_only":
                business_nodes = [
                    n for n in flow_structure.get('classified_nodes', [])
                    if n.get('classification') in ['business_actor_action', 'business_decision', 'business_outcome']
                ]
                logger.info(f"Using {len(business_nodes)} business nodes for scenario generation (filtered from {len(flow_structure.get('classified_nodes', []))} total)")
            else:
                business_nodes = flow_structure.get('classified_nodes', [])
            
            if not business_nodes:
                logger.warning("No business nodes available for scenario generation")
                flow_section = "\nWARNING: No business nodes found in flow structure.\n"
            else:
                nodes_text = "\n".join([
                    f"  - [{n.get('classification')}] (confidence: {n.get('confidence', 0.0)}) {n.get('node_text', '')}"
                    for n in business_nodes
                ])
                
                # Filter transitions to only those between business nodes
                business_node_ids = {n.get('node_id') for n in business_nodes}
                business_transitions = [
                    t for t in flow_structure.get('transitions', [])
                    if t.get('from_node_id') in business_node_ids and t.get('to_node_id') in business_node_ids
                ]
                
                transitions_text = "\n".join([
                    f"  - {t.get('from_node_id', '')} → {t.get('to_node_id', '')}: {t.get('label', '')}"
                    for t in business_transitions
                ]) if business_transitions else "  (No transitions between business nodes)"
                
                flow_section = f"""

CLASSIFIED BUSINESS NODES (USE ONLY THESE):

Business Nodes (GENERATE SCENARIOS FROM THESE ONLY):
{nodes_text}

Business Transitions:
{transitions_text}

CRITICAL RULES:
- Generate scenarios ONLY from nodes classified as business_actor_action, business_decision, or business_outcome
- DO NOT generate scenarios from technical_supporting_step or generic_noise nodes
- Use EXACT node_text from business nodes shown above
- Each scenario must be traceable to specific business nodes listed above
"""
        
        # Build generation mode section
        mode_section = ""
        if self.generation_mode == "business_only":
            mode_section = """

GENERATION MODE: BUSINESS_ONLY (DEFAULT)

CRITICAL RESTRICTION: Generate ONLY business-process scenarios. DO NOT generate technical/integration scenarios.
FORBIDDEN SCENARIO TYPES (DO NOT GENERATE):
- Updates between systems
- Interface management
- Synchronization between platforms
- Generic system-level concerns
- System integration
- Platform linkage
- Data exchange between systems
- API integration
- Service communication
- Middleware workflows

FORBIDDEN NAMING PATTERNS (DO NOT USE):
- Starting with "The system..." (e.g., "The system validates request")
- Starting with "The platform..." (e.g., "The platform processes workflow")
- Starting with "The module..." (e.g., "The module handles approval")
- System-centric verbs: "System validates", "System processes", "Platform handles"
- Vague descriptions: "Understanding which data exists", "Describing the process"
- Analytical summaries: "Managing interfaces", "Workflow handling"

REQUIRED SCENARIO TYPES (GENERATE THESE):
- Business actor actions (e.g., "Business owner opens license request")
- Business decisions (e.g., "Early information check")
- Business outcomes (e.g., "Permit issuance", "Request rejection")
- Business state transitions (e.g., "Standard review to manager approval")
- End-to-end business journeys (e.g., "License request to permit issuance")

REQUIRED NAMING STYLE:
- Start from business actor/role perspective
- Use format: [Actor/Role] + [Business Action] + [Condition/Outcome]
- Examples: "Business owner opens license request", "Manager approves building permit"
- For component tests: "[Business Action] - [Test Focus]"
- For E2E tests: "[E2E] [Flow Type] - [Actor] [Business Journey]"

If a scenario candidate mainly describes system integration, updates, interfaces, synchronization,
OR uses system-centric naming (starts with "the system", "the platform"),
REJECT IT and generate a business-focused scenario with business actor naming instead.
"""
        elif self.generation_mode == "integration_only":
            mode_section = """

GENERATION MODE: INTEGRATION_ONLY

Focus on technical integration and system interaction scenarios:
- Updates between systems
- Interface management
- Synchronization between platforms
- System integration
- Data exchange
- API integration
"""
        else:  # mixed mode
            mode_section = """

GENERATION MODE: MIXED

Generate both business-process scenarios and technical integration scenarios.
"""
        
        prompt = f"""You are a QA expert generating test scenario names for business process testing.

Chapter Name: {chapter.name}

Chapter Content:
{chapter.content}
{flow_section}
{mode_section}

Additional Context Knowledge:
{context if context else "No additional context available"}

CRITICAL INSTRUCTIONS - BUSINESS-FIRST DIAGRAM-FAITHFUL GENERATION:

1. STRICT FLOW EXTRACTION REQUIREMENT:
   {"- You MUST use the extracted flow structure above as your PRIMARY source" if flow_structure else "- Extract explicit flow structure from chapter content"}
   - Use EXACT node_text from extracted nodes - do NOT paraphrase
   - Use EXACT transition labels from extracted transitions - do NOT generalize
   - Generate scenarios ONLY from actual extracted flow paths
   - DO NOT generate scenarios based on broad business interpretation

2. BUSINESS-FIRST PRIORITIZATION (CRITICAL):
   In flow-based requirements, prioritize scenarios around THE ACTUAL BUSINESS JOURNEY:
   
   A. PRIMARY SCENARIOS (generate these FIRST):
      - Actor actions (e.g., "Business owner opens license request", "Applicant submits permit")
      - Business decisions (e.g., "Early information check", "Building approval decision")
      - Business outcomes (e.g., "Permit issuance", "Request rejection", "Exceptional use approval")
      - Full business process progression (e.g., "License request to permit issuance")
      - Business state transitions (e.g., "Standard review to manager approval")
   
   B. SECONDARY SCENARIOS (generate these ONLY if explicitly central in source AND generation_mode allows):
      - Technical system integration
      - Updates between systems
      - Interface management
      - System synchronization
      - Generic platform workflows
   
   CRITICAL: If a scenario name is mainly about interfaces, updates, synchronization, or generic system relationships,
   it should be generated ONLY as secondary coverage, NOT as the main scenarios.
   
   C. CONCRETE BENCHMARK FOR NODE CLASSIFICATION:
      
      STRICT SOURCE GROUNDING REQUIREMENT:
      
      CRITICAL: Generate scenarios ONLY from terms, actions, entities, and concepts that actually appear in the selected chapter content above.
      
      FORBIDDEN: DO NOT reuse any benchmark examples or terms from previous documents.
      
      SOURCE VALIDATION RULES:
      - Every scenario term MUST be traceable to the selected chapter content
      - Every business action MUST appear in the chapter text
      - Every entity name MUST be mentioned in the chapter
      - If a term does not appear in the chapter, DO NOT use it in scenarios
      
      BENCHMARK CONTAMINATION PREVENTION:
      - These examples are for STYLE GUIDANCE ONLY - DO NOT reuse their content
      - Municipality/licensing terms are FORBIDDEN unless they appear in the current chapter
      - Building permit terms are FORBIDDEN unless they appear in the current chapter
      - Business license terms are FORBIDDEN unless they appear in the current chapter

3. USE EXACT BUSINESS TERMS FROM SOURCE:
   - If source mentions "license request" → use "license request", NOT "licensing system"
   - If source mentions "early information" → use "early information", NOT "preliminary data"
   - If source mentions "building approval" → use "building approval", NOT "construction validation"
   - If source mentions "exceptional use" → use "exceptional use", NOT "special case handling"
   - If source mentions "permit issuance" → use "permit issuance", NOT "document generation"

4. AVOID GENERIC TECHNICAL SCENARIO NAMES:
   DO NOT generate scenarios like:
   - "System integration between platforms"
   - "Updates between licensing systems"
   - "Management of system interfaces"
   - "Generic workflow synchronization"
   - "Platform data exchange"
   
   UNLESS these are explicitly the main goal of the source AND generation_mode allows.

5. PATH FIDELITY OVER CREATIVITY:
   - Exact box text and arrow meaning are MORE IMPORTANT than generalized business wording
   - Prioritize diagram fidelity over creative interpretation
   - DO NOT invent modules, entities, or process steps not in extracted flow
   - DO NOT generalize beyond explicit flow unless clearly implied

6. SOURCE_NODES AND SOURCE_TRANSITIONS MUST BE EXACT:
   - source_nodes: Use EXACT node_text from extracted nodes (not broad inferred system names)
   - source_transitions: Use EXACT transition labels from extracted transitions
   - If a node says "Open License Request" → use "Open License Request", NOT "Initiate licensing process"
   - If a transition says "Request → Early Information Check" → use "Request → Early Information Check", NOT "Submit to validation"

7. GENERATE TWO TYPES OF SCENARIOS:
   
   A. COMPONENT-LEVEL SCENARIOS (for isolated business actions):
      - Test individual business actions using EXACT node_text
      - Focus on specific business functionality of that node
      - Examples: "Early Information Check - Validation", "Building Approval - Decision criteria"
   
   B. END-TO-END BUSINESS FLOW SCENARIOS (for complete business journeys):
      - Generate ONLY from actual extracted flow paths
      - Use EXACT node_text for each business step in the path
      - Use EXACT transition labels for each business transition
      - Happy Flow: Complete successful business journey (e.g., "License request to permit issuance")
      - Alternate Flow: Alternative business paths (e.g., "Exceptional use request path")
      - Exception Flow: Business exception paths (e.g., "Request rejection due to non-compliance")
      - Rejection/Failure Flow: Business rejection paths (e.g., "Permit denial")
      - Recovery Flow: Business recovery paths (e.g., "Resubmission after rejection")

8. SCENARIO NAMING STYLE - BUSINESS TEST SCENARIOS (CRITICAL):
   
   MANDATORY NAMING RULES:
   - Write scenario names as BUSINESS TEST SCENARIOS, not system descriptions
   - Prefer: [Business Actor/Role] + [Business Action] + [Condition/Outcome]
   - Start from BUSINESS PERSPECTIVE, not system perspective
   - Use EXACT business nouns from source flow
   - Names must be CONCRETE, TESTABLE, and tied to real source steps
   
   STYLE GUIDANCE ONLY - DO NOT REUSE CONTENT:
   
   GOOD SCENARIO NAMING PATTERNS (format reference only):
   - "[Actor] [Action] [Object]" format
   - "[Business Process] - [Specific Focus]" format
   - "[E2E] [Flow Type] - [Business Journey]" format
   
   FORBIDDEN SCENARIO NAMING PATTERNS (DO NOT USE):
   - Starting with "The system..." (too system-centric)
   - Starting with "The platform..." (too technical)
   - Starting with "The module..." (too architectural)
   - Generic system wording: "Understanding which data exists"
   - Analysis summaries: "Describing the process"
   - Technical management: "Managing interfaces"
   - Vague system actions: "System workflow handling"
   - "ניהול ממשקים בבניה" (Interface management in construction)
   - "סנכרון נתונים בין מערכות" (Data synchronization between systems)
   - "תהליך כללי של עדכוני מערכת" (General process of system updates)
   
   English equivalents to AVOID:
   - "System integration for licensing platform"
   - "Updates between permit management systems"
   - "Understanding which data exists"
   - "Describing the process"
   - "Managing interfaces"
   - "System workflow handling"
   
   PREFERRED NAMING PATTERNS:
   - "Business owner opens license request"
   - "Early information check for building approvals"
   - "Opening exceptional use request"
   - "Processing exceptional use request"
   - "Permit issuance after approval"
   - "Rejection path for exceptional use request"
   - "Applicant submits permit request"
   - "Manager approves building permit"
   - "System rejects non-compliant request"
   
   FORBIDDEN NAMING PATTERNS (DO NOT USE):
   - Starting with "The system..." (too system-centric)
   - Starting with "The platform..." (too technical)
   - Starting with "The module..." (too architectural)
   - Generic system wording: "Understanding which data exists"
   - Analysis summaries: "Describing the process"
   - Technical management: "Managing interfaces"
   - Vague system actions: "System workflow handling"
   
   COMPONENT SCENARIO NAMING:
   - Format: "[Business Action from Flow] - [Specific Test Focus]"
   - Use terms that appear in the selected chapter content
   
   END-TO-END SCENARIO NAMING:
   - Format: "[E2E] [Flow Type] - [Business Actor] [Business Journey]"
   - Use only actors and journeys mentioned in the selected chapter
   
   CRITICAL ENFORCEMENT:
   - If a scenario name starts with "The system", "The platform", "The module" → REJECT IT
   - If a scenario name is vague or analytical → REJECT IT
   - If a scenario name cannot be tested as a business action → REJECT IT
   - If a scenario name uses terms not found in the selected chapter → REJECT IT
   - Generate a business-oriented alternative using only chapter content

9. TRACEABILITY REQUIREMENT:
   - Every E2E scenario MUST list exact business node_text values in source_nodes
   - Every E2E scenario MUST list exact business transition labels in source_transitions
   - If you cannot map to extracted business nodes/transitions, DO NOT generate the scenario
   - Component scenarios must reference exact business node_text from extracted flow

Generate exactly {num_scenarios} distinct test scenario names.
{"Focus on BUSINESS JOURNEY scenarios from the extracted flow structure." if flow_structure else "Include a mix of component-level and end-to-end scenarios based on the content."}
Generate E2E scenarios ONLY when explicit flow paths exist in extracted structure.

PRIORITIZATION ORDER:
1. FIRST: Business actor actions and business decisions from extracted flow
2. SECOND: Business outcomes and state transitions from extracted flow
3. THIRD: Full business process progressions (E2E scenarios)
4. LAST: Technical/system integration scenarios (only if explicitly central in source AND generation_mode allows)

CRITICAL: Return ONLY a pure JSON array of objects with scenario name and traceability metadata.

Format:
[
  {{
    "name": "Scenario name using EXACT business terms from extracted flow",
    "source_nodes": ["Exact Business Node Text 1", "Exact Business Node Text 2"],
    "source_transitions": ["Exact Business Transition Label 1", "Exact Business Transition Label 2"],
    "flow_type": "happy|alternate|exception|rejection|recovery|component",
    "is_end_to_end": true|false
  }}
]

Requirements:
- Use EXACT business node_text from extracted flow for scenario names
- source_nodes: List EXACT business node_text values from extracted flow (not system names)
- source_transitions: List EXACT business transition labels from extracted flow
- flow_type: Must match actual business path type in extracted flow
- is_end_to_end: true only if scenario spans multiple business nodes in extracted flow
- PRIORITIZE business journey scenarios over technical integration scenarios
- DO NOT generate scenarios that cannot be traced to extracted flow{language_instruction}
- Return ONLY the JSON array - no markdown code blocks, no explanations, no additional text before or after
"""
        return prompt
    
    def _parse_scenario_response(
        self,
        response: str,
        chapter_id: str,
        source_document_id: str = ""
    ) -> List[TestScenario]:
        """
        Parse AI response into TestScenario objects with traceability metadata.
        
        Args:
            response: AI response text.
            chapter_id: Chapter ID for scenarios.
        
        Returns:
            List of TestScenario objects with traceability fields populated.
        
        Raises:
            ValueError: If response cannot be parsed.
        """
        try:
            # Try to extract JSON array from response
            response = response.strip()
            
            # Remove markdown code blocks if present
            if '```json' in response:
                # Extract content between ```json and ```
                start = response.find('```json') + 7
                end = response.find('```', start)
                if end != -1:
                    response = response[start:end].strip()
            elif '```' in response:
                # Extract content between ``` and ```
                start = response.find('```') + 3
                end = response.find('```', start)
                if end != -1:
                    response = response[start:end].strip()
            
            # Find JSON array in response
            start_idx = response.find('[')
            end_idx = response.rfind(']')
            
            if start_idx == -1 or end_idx == -1:
                logger.error(f"No JSON array found in response: {response[:200]}")
                raise ValueError(f"Response does not contain a JSON array. Response preview: {response[:200]}")

            json_str = response[start_idx:end_idx + 1]
            json_str = clean_json_response(json_str)
            scenario_data = json.loads(json_str)
            
            if not isinstance(scenario_data, list):
                logger.error("Parsed JSON is not a list")
                raise ValueError("Response JSON is not an array")
            
            # Create TestScenario objects with traceability metadata
            scenarios = []
            for item in scenario_data:
                # Handle both old format (string) and new format (object with metadata)
                if isinstance(item, str):
                    # Old format: just scenario name
                    # Filter out empty strings
                    if not item.strip():
                        continue
                    scenario = TestScenario(
                        chapter_id=chapter_id,
                        source_document_id=source_document_id,
                        name=item.strip()
                    )
                    scenarios.append(scenario)
                elif isinstance(item, dict):
                    # New format: object with name and traceability metadata
                    name = item.get('name', '').strip()
                    if not name:
                        logger.warning("Skipping scenario with empty name")
                        continue
                    
                    scenario = TestScenario(
                        chapter_id=chapter_id,
                        source_document_id=source_document_id,
                        name=name,
                        source_nodes=item.get('source_nodes', []),
                        source_transitions=item.get('source_transitions', []),
                        flow_type=item.get('flow_type'),
                        is_end_to_end=item.get('is_end_to_end', False)
                    )
                    scenarios.append(scenario)
                    
                    logger.debug(
                        f"Parsed scenario with traceability: {name}, "
                        f"nodes={len(scenario.source_nodes)}, "
                        f"transitions={len(scenario.source_transitions)}, "
                        f"flow_type={scenario.flow_type}, "
                        f"is_e2e={scenario.is_end_to_end}"
                    )
            
            if not scenarios:
                logger.error("No valid scenarios parsed from response")
                raise ValueError("No valid scenario names found in response")
            
            logger.debug(f"Parsed {len(scenarios)} scenarios from response")
            return scenarios
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"JSON string attempted: {json_str if 'json_str' in locals() else 'N/A'}")
            raise ValueError(f"Invalid JSON in response: {e}")
        except Exception as e:
            logger.error(f"Failed to parse scenario response: {e}")
            raise ValueError(f"Failed to parse response: {e}")
    
    def _validate_context_traceability(
        self,
        context: str,
        chapter: Chapter,
        language: str
    ) -> Dict[str, Any]:
        """
        Validate that retrieved knowledge context belongs to the current document.
        
        This method implements document fingerprinting and content validation
        to ensure scenarios are generated only from current document context.
        
        Args:
            context: Retrieved knowledge context
            chapter: Current chapter being processed
            language: Target language for validation
            
        Returns:
            Dictionary with validation result:
            - is_valid: Boolean indicating if context is valid
            - reason: String explaining validation result
            - confidence: Float indicating confidence level (0.0-1.0)
        """
        if not context or not context.strip():
            return {
                'is_valid': True,
                'reason': 'Empty context - no contamination risk',
                'confidence': 1.0
            }
        
        # Extract key terms from current chapter
        chapter_terms = self._extract_chapter_keywords(chapter.content, max_keywords=20)
        context_terms = self._extract_chapter_keywords(context, max_keywords=20)
        
        if not chapter_terms:
            return {
                'is_valid': True,
                'reason': 'No chapter terms to validate against',
                'confidence': 0.5
            }
        
        # Calculate term overlap between chapter and context
        common_terms = set(chapter_terms) & set(context_terms)
        overlap_ratio = len(common_terms) / len(chapter_terms) if chapter_terms else 0.0
        
        # Validation thresholds
        min_overlap_ratio = 0.1  # At least 10% term overlap required
        
        if overlap_ratio >= min_overlap_ratio:
            return {
                'is_valid': True,
                'reason': f'Context validation passed - {overlap_ratio:.2%} term overlap ({len(common_terms)} common terms)',
                'confidence': min(overlap_ratio * 2, 1.0)  # Scale confidence
            }
        else:
            # Check for obvious contamination indicators
            contamination_indicators = self._detect_contamination_indicators(
                context, chapter.content, language
            )
            
            if contamination_indicators:
                return {
                    'is_valid': False,
                    'reason': f'Context contamination detected: {contamination_indicators}',
                    'confidence': 0.8
                }
            else:
                return {
                    'is_valid': False,
                    'reason': f'Low term overlap ({overlap_ratio:.2%}) - context may not belong to current document',
                    'confidence': 0.6
                }
    
    def _detect_contamination_indicators(
        self,
        context: str,
        chapter_content: str,
        language: str
    ) -> List[str]:
        """
        Detect obvious contamination indicators in knowledge context.
        
        Args:
            context: Knowledge context to check
            chapter_content: Current chapter content
            language: Target language
            
        Returns:
            List of contamination indicators found
        """
        contamination_indicators = []
        
        # Define domain-specific contamination patterns
        domain_patterns = {
            'restaurant_licensing': ['restaurant', 'food service', 'dining', 'kitchen', 'menu'],
            'building_permits': ['building', 'construction', 'structural', 'architect', 'contractor'],
            'business_licensing': ['business license', 'commercial', 'retail', 'shop', 'store'],
            'project_management': ['project', 'milestone', 'task', 'team', 'deadline']
        }
        
        # Detect current chapter domain
        chapter_lower = chapter_content.lower()
        current_domains = []
        for domain, patterns in domain_patterns.items():
            if any(pattern in chapter_lower for pattern in patterns):
                current_domains.append(domain)
        
        # Check for contamination from other domains
        context_lower = context.lower()
        for domain, patterns in domain_patterns.items():
            if domain not in current_domains:
                # This domain should not appear in context
                found_patterns = [pattern for pattern in patterns if pattern in context_lower]
                if found_patterns:
                    contamination_indicators.extend([f"{domain}:{pattern}" for pattern in found_patterns])
        
        return contamination_indicators
    
    def _extract_chapter_keywords(self, text: str, max_keywords: int = 50) -> List[str]:
        """
        Extract keywords from text (simple tokenization).
        
        Args:
            text: Text to extract keywords from
            max_keywords: Maximum number of keywords to return
            
        Returns:
            List of keywords
        """
        # Common stop words to filter out
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their'
        }
        
        # Convert to lowercase and split
        words = text.lower().split()
        
        # Filter and clean
        keywords = []
        for word in words:
            # Remove punctuation
            word = ''.join(c for c in word if c.isalnum())
            # Filter: length >= 3, not a stop word
            if len(word) >= 3 and word not in stop_words:
                keywords.append(word)
        
        # Return unique keywords (preserve order)
        seen = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)
                if len(unique_keywords) >= max_keywords:
                    break
        
        return unique_keywords

    def _extract_key_terms(self, text: str, max_terms: int = 30) -> List[str]:
        """
        Extract key terms from text for source grounding validation.
        
        Args:
            text: Text to extract terms from
            max_terms: Maximum number of terms to extract
            
        Returns:
            List of key terms found in the text
        """
        import re
        from collections import Counter
        
        # Clean and normalize text
        text = text.lower()
        
        # Remove common stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by',
            'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above', 'below',
            'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'shall',
            'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they',
            'my', 'your', 'his', 'her', 'its', 'our', 'their',
            # Hebrew stop words
            'של', 'את', 'על', 'אל', 'מן', 'בין', 'כל', 'אם', 'כי', 'לא', 'לו', 'לה', 'להם', 'להן',
            'זה', 'זו', 'זאת', 'אלה', 'אלו', 'הוא', 'היא', 'הם', 'הן', 'אני', 'אתה', 'את', 'אנחנו', 'אתם', 'אתן'
        }
        
        # Extract words (including Hebrew)
        words = re.findall(r'[\w\u0590-\u05FF]+', text)
        
        # Filter out stop words and short words
        meaningful_words = [
            word for word in words 
            if len(word) >= 3 and word not in stop_words
        ]
        
        # Count frequency and get most common terms
        word_counts = Counter(meaningful_words)
        key_terms = [word for word, count in word_counts.most_common(max_terms)]
        
        return key_terms

    def _validate_source_grounding(self, scenarios: List[TestScenario], chapter_content: str) -> Dict[str, Any]:
        """
        Validate that generated scenarios are grounded in the source chapter content.

        CRITICAL FIX: This validation is PERMISSIVE by design. We prefer keeping scenarios
        over rejecting them. The validation provides signals for UI display but does NOT
        prevent scenarios from being used.

        Args:
            scenarios: Generated scenarios to validate
            chapter_content: Source chapter content

        Returns:
            Dictionary with validation results including grounding scores and rejected scenarios
        """
        logger.warning("=" * 80)
        logger.warning(f"SOURCE GROUNDING VALIDATION: Processing {len(scenarios)} scenarios")
        logger.warning("=" * 80)

        chapter_terms = set(self._extract_key_terms(chapter_content))

        validation_results = {
            'chapter_terms': list(chapter_terms),
            'scenario_validations': [],
            'rejected_scenarios': [],  # CRITICAL: Will remain EMPTY - we never reject scenarios
            'average_grounding_score': 0.0,
            'benchmark_leakage_detected': False
        }

        # Define benchmark contamination terms (municipality/licensing domain)
        benchmark_terms = {
            'municipality', 'licensing', 'permit', 'license', 'building', 'construction',
            'approval', 'exceptional', 'business', 'owner', 'request', 'issuance',
            'רישוי', 'היתר', 'בניה', 'עסק', 'בקשה', 'אישור', 'חורג', 'שימוש', 'בעל'
        }

        grounding_scores = []
        low_grounding_count = 0
        leakage_count = 0

        for scenario in scenarios:
            scenario_terms = set(self._extract_key_terms(scenario.name))

            # Calculate grounding score (overlap with chapter terms)
            if chapter_terms:
                overlap = len(scenario_terms.intersection(chapter_terms))
                grounding_score = overlap / len(scenario_terms) if scenario_terms else 0.0
            else:
                grounding_score = 0.0

            # Check for benchmark leakage
            benchmark_overlap = scenario_terms.intersection(benchmark_terms)
            chapter_benchmark_overlap = chapter_terms.intersection(benchmark_terms)

            # Leakage detected if scenario uses benchmark terms not in chapter
            leakage_terms = benchmark_overlap - chapter_benchmark_overlap
            has_leakage = len(leakage_terms) > 0

            if has_leakage:
                validation_results['benchmark_leakage_detected'] = True
                leakage_count += 1

            # CRITICAL FIX: Mark is_valid for UI display only, but NEVER add to rejected_scenarios
            is_valid = grounding_score >= 0.3 and not has_leakage

            if grounding_score < 0.3:
                low_grounding_count += 1

            scenario_validation = {
                'scenario_name': scenario.name,
                'scenario_terms': list(scenario_terms),
                'grounding_score': grounding_score,
                'has_benchmark_leakage': has_leakage,
                'leakage_terms': list(leakage_terms),
                'is_valid': is_valid  # For display only, never blocks scenarios
            }

            validation_results['scenario_validations'].append(scenario_validation)

            # CRITICAL: NEVER add to rejected_scenarios - we keep all scenarios
            # Validation signals are for UI display and monitoring only
            grounding_scores.append(grounding_score)

        # Calculate average grounding score
        if grounding_scores:
            validation_results['average_grounding_score'] = sum(grounding_scores) / len(grounding_scores)

        logger.warning("VALIDATION RESULTS:")
        logger.warning(f"  Total scenarios: {len(scenarios)}")
        logger.warning(f"  Low grounding (< 30%): {low_grounding_count}")
        logger.warning(f"  With leakage: {leakage_count}")
        logger.warning(f"  Average grounding score: {validation_results['average_grounding_score']:.2f}")
        logger.warning(f"  Rejected scenarios: {len(validation_results['rejected_scenarios'])} (ALWAYS 0 - permissive mode)")
        logger.warning("=" * 80)

        return validation_results

    def _detect_benchmark_leakage(self, scenarios: List[TestScenario], chapter_content: str) -> Dict[str, Any]:
        """
        Enhanced detection of benchmark leakage in generated scenarios.
        
        Args:
            scenarios: Generated scenarios to check
            chapter_content: Source chapter content
            
        Returns:
            Dictionary with leakage detection results
        """
        # Define comprehensive benchmark domain terms
        municipality_terms = {
            'municipality', 'municipal', 'city', 'town', 'council', 'mayor', 'civic',
            'עירייה', 'עיריית', 'עירוני', 'עיר', 'ראש', 'מועצה'
        }
        
        licensing_terms = {
            'license', 'licensing', 'permit', 'approval', 'authorization', 'certification',
            'רישוי', 'רישיון', 'היתר', 'אישור', 'הרשאה', 'אימות'
        }
        
        building_terms = {
            'building', 'construction', 'architectural', 'engineering', 'structural',
            'בניה', 'בנייה', 'קונסטרוקציה', 'אדריכלי', 'הנדסי', 'מבנה'
        }
        
        business_terms = {
            'business', 'commercial', 'enterprise', 'company', 'firm', 'owner',
            'עסק', 'עסקי', 'מסחרי', 'חברה', 'בעל', 'בעלים'
        }
        
        all_benchmark_terms = municipality_terms | licensing_terms | building_terms | business_terms
        
        # Extract terms from chapter
        chapter_terms = set(self._extract_key_terms(chapter_content))
        chapter_benchmark_terms = chapter_terms.intersection(all_benchmark_terms)
        
        leakage_results = {
            'chapter_benchmark_terms': list(chapter_benchmark_terms),
            'contaminated_scenarios': [],
            'leakage_detected': False,
            'leakage_summary': {}
        }

        for scenario in scenarios:
            pass  # TODO: Implement leakage detection loop

        return leakage_results
