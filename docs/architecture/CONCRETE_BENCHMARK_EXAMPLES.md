# Concrete Benchmark Examples for Business Node Classification and Scenario Naming

## Overview

This document provides concrete examples from actual requirement flows to serve as a strict benchmark for business node classification and scenario naming in business_only mode.

## Node Classification Benchmark

### Business Actor/Action Nodes (USE THESE)

These nodes represent actual business actions performed by business actors:

**Hebrew Examples**:
- `בעל עסק פתח בקשה לרישוי` (Business owner opens license request)
- `פותח בקשה להיתר שימוש חורג` (Opens exceptional use permit request)
- `בקשה מטופלת במערכת רישוי בניה` (Request processed in building licensing system)
- `יופק היתר לשימוש חורג` (Exceptional use permit will be issued)
- `בעל עסק פתח בקשה לרישוי עסק` (Business owner opens business license request)

**English Equivalents**:
- Business owner opens license request
- Opens exceptional use permit request
- Request processed in building licensing system
- Exceptional use permit will be issued
- Business owner opens business license request

**Characteristics**:
- Describes business actor performing action
- Uses business terminology from source
- Represents testable business step
- Part of main business flow

### Business Decision/Check Nodes (USE THESE)

These nodes represent business decisions or validation checks:

**Hebrew Examples**:
- `בדיקת מעבר על רשומות / שיוך / מידע מוקדם / היתר` (Transition check on records/assignment/early info/permit)
- `בדיקה האם קיימים נתונים / אישורי בניה / תנאים רלוונטיים להמשך התהליך` (Check if data/building approvals/conditions exist for process continuation)

**English Equivalents**:
- Transition check on records and early information
- Check if building approvals and conditions exist

**Characteristics**:
- Describes business validation or decision point
- Uses business criteria from source
- Represents testable business check
- Affects business flow direction

### Technical/Supporting Nodes (DO NOT USE)

These nodes represent technical implementation details, NOT business actions:

**Hebrew Examples**:
- `שקוף נתונים במערכת רישוי עסקים` (Data transparency in business licensing system)
- `אילו עדכונים יש לבצע בין מערכות` (What updates to perform between systems)
- `ניהול ממשקים בין מערכות` (Interface management between systems)
- `סנכרון/עדכון טכני בין מערכות` (Technical sync/update between systems)

**English Equivalents**:
- Data transparency in business licensing system
- What updates to perform between systems
- Interface management between systems
- Technical sync/update between systems

**Characteristics**:
- Describes technical implementation
- Focuses on system-to-system interaction
- Not directly testable as business action
- Supporting infrastructure, not business flow

## Scenario Naming Benchmark

### GOOD Scenario Names (Use as Reference)

These scenario names follow business test scenario style:

**Hebrew Examples**:
1. `בעל עסק פותח בקשה לרישוי עסק`
   - (Business owner opens business license request)
   
2. `בדיקת מעבר על רשומות ומידע מוקדם לצורך המשך טיפול בבקשה`
   - (Transition check on records and early info for continued processing)
   
3. `פתיחת בקשה להיתר שימוש חורג כאשר נדרש המשך טיפול`
   - (Opening exceptional use permit request when continued processing required)
   
4. `טיפול בבקשה להיתר שימוש חורג במערכת רישוי בניה`
   - (Processing exceptional use permit request in building licensing system)
   
5. `הפקת היתר לשימוש חורג לאחר סיום הטיפול בבקשה`
   - (Issuing exceptional use permit after completing request processing)
   
6. `דחיית המשך התהליך כאשר תנאי בדיקת המעבר אינם מתקיימים`
   - (Rejecting process continuation when transition check conditions not met)
   
7. `המשך טיפול בבקשת רישוי עסק לאחר הפקת היתר לשימוש חורג`
   - (Continuing business license request processing after exceptional use permit issued)
   
8. `תהליך מקצה לקצה: פתיחת בקשה לרישוי עסק ועד הפקת היתר לשימוש חורג`
   - (E2E: Business license request opening to exceptional use permit issuance)

**English Examples**:
1. Business owner opens license request
2. Early information check for building approvals
3. Opening exceptional use request when continued processing required
4. Processing exceptional use request in building licensing system
5. Permit issuance after approval
6. Rejection path when transition check conditions not met
7. Continuing business license processing after exceptional use permit issued
8. E2E: Business license request to exceptional use permit issuance

**Why These Are Good**:
- Start from business actor/action perspective
- Use exact business terminology from source
- Concrete and testable
- Describe business journey, not system architecture
- Tied to specific business nodes in flow

### BAD Scenario Names (Do NOT Generate)

These scenario names are system-centric, vague, or technical:

**Hebrew Examples**:
1. `חשוב שהמערכת ינהלו ממשקים ביניהן`
   - (Important that systems manage interfaces between them)
   
2. `אילו עדכונים יש לבצע בין המערכות`
   - (What updates to perform between systems)
   
3. `להבין איזה נתונים יש לשקף במערכת`
   - (Understanding what data to reflect in system)
   
4. `תרחיש שמתאר את התהליך`
   - (Scenario describing the process)
   
5. `מערכת רישוי עסקים ורישוי בניה בשימוש תחנת רישוי הנדסי`
   - (Business licensing and building licensing systems in engineering licensing station use)
   
6. `ניהול ממשקים בבניה`
   - (Interface management in construction)
   
7. `סנכרון נתונים בין מערכות`
   - (Data synchronization between systems)
   
8. `תהליך כללי של עדכוני מערכת`
   - (General process of system updates)

**English Examples**:
1. Important that systems manage interfaces between them
2. What updates to perform between systems
3. Understanding which data exists
4. Scenario describing the process
5. Business licensing and building licensing systems in use
6. Interface management in construction
7. Data synchronization between systems
8. General process of system updates

**Why These Are Bad**:
- Focus on system architecture, not business actions
- Vague and analytical (not testable)
- Describe technical implementation
- Use generic system wording
- Not tied to specific business nodes
- Cannot be executed as business test

## Implementation Rule

**CRITICAL**: If a generated scenario name resembles the BAD examples more than the GOOD examples, REJECT IT and regenerate from business nodes only.

### Rejection Criteria

Reject a scenario if it:
1. Focuses on system-to-system interaction (interfaces, updates, synchronization)
2. Uses vague analytical language (understanding, describing, managing)
3. Describes technical implementation rather than business action
4. Cannot be tested as a concrete business step
5. Does not tie to specific business actor/action nodes from source

### Regeneration Rule

When rejecting a scenario:
1. Identify the closest business actor/action node from source
2. Use exact business terminology from that node
3. Format as: [Business Actor] + [Business Action] + [Condition/Outcome]
4. Ensure it's concrete, testable, and tied to source

## Pattern Detection

### Technical Patterns (Reject These)

**Hebrew**:
- `שקוף נתונים` (data transparency)
- `סנכרון בין מערכות` (synchronization between systems)
- `עדכונים בין מערכות` (updates between systems)
- `ניהול ממשקים` (interface management)
- `עדכון טכני` (technical update)
- `אינטגרציה בין` (integration between)

**English**:
- system integration
- updates between systems
- interface management
- data synchronization
- technical sync
- integration between

### Vague Patterns (Reject These)

**Hebrew**:
- `להבין איזה` (to understand which)
- `תרחיש שמתאר` (scenario describing)
- `ניהול ממשקים` (managing interfaces)
- `חשוב שהמערכת` (important that the system)
- `אילו עדכונים` (what updates)
- `תהליך כללי` (general process)

**English**:
- understanding which
- describing the
- managing interfaces
- important that the system
- what updates
- general process

### System-Centric Patterns (Reject These)

**Hebrew**:
- `המערכת מטפלת` (the system handles)
- `המערכת מעבדת` (the system processes)
- `המערכת מנהלת` (the system manages)
- `המערכת בודקת` (the system checks)
- `הפלטפורמה מטפלת` (the platform handles)

**English**:
- the system handles
- the system processes
- the system manages
- the system checks
- the platform handles

## Usage in business_only Mode

In business_only mode:
1. Generate scenarios ONLY from business actor/action nodes and business decision nodes
2. DO NOT generate scenarios from technical/supporting nodes
3. Use GOOD examples as reference for naming style
4. Reject any scenario resembling BAD examples
5. Apply pattern detection to filter out technical/vague/system-centric scenarios

## Testing the Benchmark

To verify the benchmark is working:

1. **Upload a requirement document** with both business and technical nodes
2. **Generate scenarios** in business_only mode
3. **Check output** against GOOD examples:
   - Should use business actor/action perspective
   - Should use exact business terminology
   - Should be concrete and testable
4. **Check filtering logs** for rejected scenarios:
   - Should reject scenarios resembling BAD examples
   - Should show rejection reasons (technical/vague/system-centric)
5. **Verify no BAD patterns** in final output:
   - No system-to-system interaction scenarios
   - No vague analytical scenarios
   - No technical implementation scenarios

## Summary

This benchmark provides concrete examples from actual requirement flows to guide business node classification and scenario naming. Use GOOD examples as reference and reject any scenarios resembling BAD examples. The goal is to generate scenarios that are business-oriented, concrete, testable, and tied to actual business actions in the source flow.
