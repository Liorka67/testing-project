"""
Demo of the upgraded SENIOR QA LEVEL scenario generation system.

This demonstrates how the new system generates expert-level test scenarios
instead of basic requirement mapping.
"""

import json
from app.core.models import Chapter, TestScenario
from app.generation.senior_qa_generator import SeniorQAGenerator


def demo_senior_qa_generation():
    """Demonstrate the senior QA scenario generation approach."""

    print("\n" + "=" * 100)
    print("SENIOR QA LEVEL SCENARIO GENERATION DEMO")
    print("=" * 100)

    # Create a sample chapter
    sample_chapter = Chapter(
        id="ch_001",
        name="License Request Processing",
        source_document_id="doc_001",
        content="""
        A business owner submits a license request for a new business operation.

        The system performs an early information check to verify basic eligibility.
        If the early check passes, the request moves to building approval decision.

        Building approval considers multiple criteria:
        - Valid building permits
        - Zoning compliance
        - Environmental regulations

        If approved, the system issues a permit.
        If denied, the request is rejected and the owner is notified.

        Special cases include exceptional use permits that bypass standard approval.

        Business rules:
        - All requests must have valid documentation
        - Early information check is mandatory
        - Exceptional use requires executive approval
        - Permits expire annually
        """
    )

    # Initialize the Senior QA Generator
    qa_generator = SeniorQAGenerator()

    print("\n[CHAPTER ANALYZED]")
    print(f"  Name: {sample_chapter.name}")
    print(f"  Content length: {len(sample_chapter.content)} characters")

    print("\n" + "=" * 100)
    print("SENIOR QA SYSTEM PROMPT")
    print("=" * 100)
    print(qa_generator.build_senior_qa_system_prompt())

    # Calculate scenario distribution
    num_scenarios = 20
    distribution = qa_generator.distribute_scenarios_by_category(num_scenarios)

    print("\n" + "=" * 100)
    print(f"SCENARIO DISTRIBUTION TARGET ({num_scenarios} total)")
    print("=" * 100)
    for category, count in distribution.items():
        pct = round((count / num_scenarios * 100), 1)
        description = qa_generator.categories[category]["description"]
        print(f"  {category:15} : {count:2} scenarios ({pct:5}%) — {description}")

    # Build the user prompt
    user_prompt = qa_generator.build_senior_qa_user_prompt(
        sample_chapter,
        num_scenarios,
        distribution
    )

    print("\n" + "=" * 100)
    print("USER PROMPT FOR CLAUDE (excerpt)")
    print("=" * 100)
    print(user_prompt[:2000] + "\n... [truncated for brevity]")

    # Example of what scenarios might look like after parsing
    print("\n" + "=" * 100)
    print("EXAMPLE SCENARIOS (what AI would generate)")
    print("=" * 100)

    example_scenarios = [
        {
            "name": "Business owner submits valid license request with complete documentation",
            "category": "FUNCTIONAL",
            "description": "User initiates standard business license process with all required information",
            "test_focus": "Verify system accepts valid request and progresses to early information check",
            "preconditions": "Business owner account exists with valid credentials",
            "key_action": "Submit license request with all mandatory documents"
        },
        {
            "name": "Early information check and building approval criteria combine to determine eligibility",
            "category": "BUSINESS_RULE",
            "description": "Multiple business rules apply simultaneously affecting approval decision",
            "test_focus": "Verify correct rule precedence when early check passes but zoning fails",
            "preconditions": "Request passed early information check, zoning data is available",
            "key_action": "System evaluates combined criteria and determines approval/denial"
        },
        {
            "name": "Request denied due to expired building permits preventing approval",
            "category": "NEGATIVE",
            "description": "Valid request fails due to infrastructure constraint violations",
            "test_focus": "Verify system rejects request when required permits are expired",
            "preconditions": "Request has valid documentation but referenced permits expired",
            "key_action": "System blocks approval and returns specific error about permit expiration"
        },
        {
            "name": "Year-end boundary - annual permits expire and new period quota initiates",
            "category": "EDGE_CASE",
            "description": "Edge case at calendar boundary where permit validity and quota reset interact",
            "test_focus": "Verify correct handling of permit expiration and quota reset at year boundary",
            "preconditions": "Current date is December 31, system has tracked annual permit counts",
            "key_action": "System transitions to new year, resets quota, expires old permits"
        },
        {
            "name": "Concurrent requests from same applicant - quota enforcement and ordering",
            "category": "EDGE_CASE",
            "description": "Integration scenario testing concurrent operations and constraint enforcement",
            "test_focus": "Verify system correctly allocates quota when multiple requests arrive simultaneously",
            "preconditions": "Applicant has submitted multiple requests within short time window",
            "key_action": "System processes requests in correct order and enforces single quota deduction"
        },
        {
            "name": "Exceptional use permit requested while standard approval in progress",
            "category": "BUSINESS_RULE",
            "description": "Two alternative approval paths attempted simultaneously requiring rule conflict resolution",
            "test_focus": "Verify system correctly handles applicant switching approval type mid-process",
            "preconditions": "Request in standard approval flow, applicant requests exceptional use override",
            "key_action": "System determines correct processing path and applies appropriate rules"
        },
    ]

    for i, scenario_data in enumerate(example_scenarios, 1):
        # Create TestScenario object
        scenario = TestScenario(
            chapter_id=sample_chapter.id,
            source_document_id=sample_chapter.source_document_id,
            name=scenario_data["name"],
            description=scenario_data["description"],
            category=scenario_data["category"]
        )

        # Set priority and risk based on category
        category_settings = {
            "NEGATIVE": {"priority": "HIGH", "risk_score": 20.0},
            "BUSINESS_RULE": {"priority": "HIGH", "risk_score": 18.0},
            "EDGE_CASE": {"priority": "MEDIUM", "risk_score": 12.0},
            "INTEGRATION": {"priority": "MEDIUM", "risk_score": 14.0},
            "FUNCTIONAL": {"priority": "MEDIUM", "risk_score": 9.0}
        }
        settings = category_settings.get(scenario.category, category_settings["FUNCTIONAL"])
        scenario.priority = settings["priority"]
        scenario.risk_score = settings["risk_score"]
        scenario.impact_score = 4.0
        scenario.likelihood_score = settings["risk_score"] / 4.0

        print(f"\n{i}. [{scenario.category}] {scenario.name}")
        print(f"   Priority: {scenario.priority} | Risk Score: {scenario.risk_score}")
        print(f"   Test Focus: {scenario_data['test_focus']}")
        print(f"   Why This Matters: {scenario_data['description']}")

    print("\n" + "=" * 100)
    print("KEY IMPROVEMENTS OVER BASIC GENERATION")
    print("=" * 100)

    improvements = [
        ("CATEGORIZATION", "Each scenario is labeled with its type (FUNCTIONAL, BUSINESS_RULE, NEGATIVE, EDGE_CASE)"),
        ("RISK-FOCUSED", "Scenarios emphasize what CAN FAIL, not just requirements"),
        ("BUSINESS LOGIC", "Tests complex rule combinations and dependencies"),
        ("BOUNDARY TESTING", "Includes edge cases at data transitions and constraints"),
        ("SENIOR THINKING", "Generated with 10+ years QA experience mindset"),
        ("NO UI ASSUMPTIONS", "Tests business logic, not UI implementation details"),
        ("EXACT TRACEABILITY", "Each scenario tied to specific business concepts"),
    ]

    for title, description in improvements:
        print(f"[OK] {title:20} : {description}")

    print("\n" + "=" * 100)
    print("COVERAGE DISTRIBUTION TARGET")
    print("=" * 100)

    coverage_targets = {
        "FUNCTIONAL": {
            "target": "30%",
            "description": "Core happy path and basic operations"
        },
        "BUSINESS_RULE": {
            "target": "30%",
            "description": "Complex rule combinations and interdependencies"
        },
        "NEGATIVE": {
            "target": "20%",
            "description": "Invalid states, errors, constraint violations"
        },
        "EDGE_CASE": {
            "target": "20%",
            "description": "Boundary conditions, timing issues, data inconsistencies"
        },
    }

    for category, info in coverage_targets.items():
        print(f"{category:15} ({info['target']:>3}): {info['description']}")

    print("\n" + "=" * 100)
    print("SUMMARY")
    print("=" * 100)
    print("""
This upgrade transforms scenario generation from JUNIOR to SENIOR QA LEVEL:

BEFORE:
  [NO] One scenario per requirement
  [NO] Basic requirement restatement
  [NO] No categorization
  [NO] Misses interdependencies
  [NO] Focuses on happy path only

AFTER:
  [YES] Multiple categories of scenarios
  [YES] Expert-level risk assessment
  [YES] Complex business logic testing
  [YES] Edge cases and boundary conditions
  [YES] Tests what CAN GO WRONG
  [YES] Proper prioritization by risk
  [YES] 30/30/20/20 coverage distribution
    """)

    print("=" * 100)


if __name__ == "__main__":
    demo_senior_qa_generation()
