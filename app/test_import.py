import sys
sys.path.insert(0, '.')
try:
    from app.generation.scenario_generator import ScenarioGenerator
    print("✓ ScenarioGenerator imported successfully")
    print(f"✓ Has generate_scenarios: {hasattr(ScenarioGenerator, 'generate_scenarios')}")
    print(f"✓ Has _parse_and_create_scenarios: {hasattr(ScenarioGenerator, '_parse_and_create_scenarios')}")
    print(f"✓ Has _enforce_priority_distribution: {hasattr(ScenarioGenerator, '_enforce_priority_distribution')}")
    print(f"✓ Has _create_minimal_fallback_scenarios: {hasattr(ScenarioGenerator, '_create_minimal_fallback_scenarios')}")
    print(f"✓ Has _deduplicate_scenarios: {hasattr(ScenarioGenerator, '_deduplicate_scenarios')}")
except Exception as e:
    print(f"✗ Import failed: {e}")
    import traceback
    traceback.print_exc()
