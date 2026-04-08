# Quick Reference: Business Test Scenario Naming Rules

## Mandatory Format

```
[Business Actor/Role] + [Business Action] + [Condition/Outcome]
```

## ✅ GOOD Examples (Use These)

### Business Actor + Action (Hebrew & English)

**Hebrew**:
```
✅ "בעל עסק פותח בקשה לרישוי עסק"
✅ "פתיחת בקשה להיתר שימוש חורג"
✅ "טיפול בבקשה במערכת רישוי בניה"
✅ "הפקת היתר לשימוש חורג"
```

**English**:
```
✅ "Business owner opens license request"
✅ "Manager approves building permit"
✅ "Applicant submits permit request"
✅ "Inspector validates building compliance"
```

### Business Action + Context
```
✅ "Early information check for building approvals"
✅ "Opening exceptional use request"
✅ "Processing exceptional use request"
✅ "Permit issuance after approval"
✅ "Rejection path for exceptional use request"
```

### Component Scenarios
```
Format: [Business Action] - [Test Focus]

✅ "Early information check - Validation rules"
✅ "Building approval - Decision criteria"
✅ "Exceptional use request - Special approval path"
✅ "Permit issuance - Final approval and document generation"
```

### End-to-End Scenarios
```
Format: [E2E] [Flow Type] - [Actor] [Business Journey]

✅ "[E2E] Happy Flow - Business owner submits license request to permit issuance"
✅ "[E2E] Alternate Flow - Exceptional use request to special permit"
✅ "[E2E] Rejection Flow - Non-compliant request rejection"
✅ "[E2E] Recovery Flow - Resubmission after rejection"
```

## ❌ BAD Examples (Avoid These)

### System-Centric Naming (Hebrew & English)

**Hebrew**:
```
❌ "המערכת מטפלת בבקשה"
❌ "הפלטפורמה מעבדת את התהליך"
❌ "המערכת בודקת מידע מוקדם"
```

**English**:
```
❌ "The system validates early information"
❌ "The platform processes approval workflow"
❌ "The module handles exceptional use"
❌ "The application manages permit issuance"
❌ "System validates request"
❌ "Platform processes workflow"
```

### Vague/Analytical Descriptions (Hebrew & English)

**Hebrew**:
```
❌ "להבין איזה נתונים יש לשקף במערכת"
❌ "תרחיש שמתאר את התהליך"
❌ "ניהול ממשקים בבניה"
❌ "תהליך כללי של עדכוני מערכת"
```

**English**:
```
❌ "Understanding which data exists"
❌ "Describing the process"
❌ "Managing interfaces"
❌ "System workflow handling"
❌ "Process overview"
❌ "Data architecture"
```

### Technical/Generic Wording (Hebrew & English)

**Hebrew**:
```
❌ "סנכרון נתונים בין מערכות"
❌ "עדכונים בין מערכות רישוי"
❌ "שקוף נתונים במערכת"
❌ "אינטגרציה בין פלטפורמות"
```

**English**:
```
❌ "System integration for licensing platform"
❌ "Updates between permit management systems"
❌ "Interface synchronization workflow"
❌ "Generic approval process"
❌ "Platform data exchange"
```

## Naming Checklist

Before accepting a scenario name, verify:

- [ ] Starts from business actor/action perspective (NOT "the system", "the platform")
- [ ] Uses exact business nouns from source flow
- [ ] Is concrete and specific (NOT vague or analytical)
- [ ] Is testable as a business action (NOT just documentation)
- [ ] Tied to real source steps (NOT invented or generalized)

## Quick Test

**Ask yourself**: "Can I execute this as a test with clear steps and outcomes?"

**GOOD** (testable):
```
✅ "Early information check for building approvals"
   → Submit request → Trigger check → Verify validation ✓
```

**BAD** (not testable):
```
❌ "Understanding which data exists"
   → What action? What data? What outcome? ✗
```

## Common Mistakes to Avoid

1. **Starting with "The system..."**
   - ❌ "The system validates request"
   - ✅ "Business owner submits request for validation"

2. **Using platform/module language**
   - ❌ "The platform processes workflow"
   - ✅ "Manager processes approval workflow"

3. **Being vague or analytical**
   - ❌ "Understanding the approval process"
   - ✅ "Manager approves building permit"

4. **Using generic system wording**
   - ❌ "System integration for licensing"
   - ✅ "Business owner opens license request"

5. **Inventing terminology not in source**
   - ❌ "Preliminary data validation"
   - ✅ "Early information check" (if source says "early information")

## Remember

- **Business actor/action perspective** (not system perspective)
- **Exact business nouns from source** (not invented terms)
- **Concrete and testable** (not vague or analytical)
- **Tied to real source steps** (not generalized)
