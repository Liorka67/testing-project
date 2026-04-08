#!/bin/bash
# Find the line numbers we care about
GENERATE_SCENARIOS=$(grep -n "def generate_scenarios(" scenario_generator.py | cut -d: -f1)
EXPORT_NODE=$(grep -n "def export_node_classification(" scenario_generator.py | cut -d: -f1)
DETECT_LANG=$(grep -n "def _detect_language(" scenario_generator.py | cut -d: -f1)
PREPARE=$(grep -n "def _prepare_content(" scenario_generator.py | cut -d: -f1)
CREATE_FALLBACK=$(grep -n "def _create_fallback_scenarios(" scenario_generator.py | cut -d: -f1)
FILTER_BUS=$(grep -n "def _filter_business_only(" scenario_generator.py | cut -d: -f1)
FILTER_INT=$(grep -n "def _filter_integration_only(" scenario_generator.py | cut -d: -f1)
EXTRACT_KEYWORDS=$(grep -n "def _extract_chapter_keywords(" scenario_generator.py | cut -d: -f1 | head -1)

echo "Key method line numbers:"
echo "generate_scenarios: $GENERATE_SCENARIOS"
echo "_extract_chapter_keywords: $EXTRACT_KEYWORDS"

# Extract from line 1 to _extract_chapter_keywords definition (exclusive of second definition)
head -$((EXTRACT_KEYWORDS - 1)) scenario_generator.py > scenario_generator.py.clean

# Now append the rest of the file from the _extract_chapter_keywords definition onwards
tail -n +$EXTRACT_KEYWORDS scenario_generator.py | head -1000 >> scenario_generator.py.clean

# Replace original
mv scenario_generator.py.clean scenario_generator.py

