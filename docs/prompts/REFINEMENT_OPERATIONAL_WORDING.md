# Refinement: Operational Wording and Business State Outcomes

## What Was Refined

Light refinement to improve step wording and final expected results without changing overall logic.

## Changes Made

### 1. Enhanced Step Wording Guidance

**Updated rule**:
```
Each step MUST have:
- A concrete, operational action (what the user/actor does)
- A distinct, verifiable expected result (system response or state change)
```

**Updated examples**:

**Before**:
```
Action: "בעל העסק מזין את פרטי הבקשה"
Expected: "המערכת מקבלת את הנתונים"
```

**After** (more operational):
```
Action: "בעל העסק ממלא את פרטי הבקשה (שם עסק, כתובת, סוג פעילות) ולוחץ על כפתור שמירה"
Expected: "המערכת מאמתת את הנתונים, מסמנת שדות חובה כתקינים, ומציגה הודעת אישור"
```

### 2. Enhanced Expected Results with Business State

**Updated rule**:
```
Expected Results: Final business state outcomes
(e.g., request created, status assigned, available for handling)
```

**Updated examples**:

**Before**:
```
Expected Results:
- "נפתחת בקשה חדשה לרישוי"
- "פרטי הבקשה נשמרים במערכת"
- "הבקשה זמינה להמשך טיפול"
```

**After** (with business state):
```
Expected Results:
- "בקשה חדשה לרישוי עסק נוצרת במערכת עם מספר בקשה ייחודי"
- "סטטוס הבקשה מוגדר כ'נפתחה' והבקשה משויכת לבעל העסק"
- "הבקשה זמינה במערכת להמשך טיפול על ידי הגורמים המוסמכים"
```

### 3. Added Operational Wording Reminders

**New reminders**:
```
- Actions should be OPERATIONAL and user-executable
  (e.g., 'ממלא שדות ולוחץ שמירה')
- Expected results should include BUSINESS STATE changes
  (e.g., 'סטטוס מתעדכן ל...', 'מספר ייחודי מוקצה')
```

## Key Improvements

1. ✅ Actions are more operational and user-executable
2. ✅ Expected results include specific system responses
3. ✅ Final expected results include business state outcomes
4. ✅ Examples show concrete details (field names, button clicks, status values)
5. ✅ No changes to overall logic or structure
6. ✅ All 18 tests still pass

## Example Comparison

### Simple Scenario: "בעל עסק פתח בקשה לרישוי"

**Before refinement**:
```
Step 1: בעל העסק נכנס למסלול פתיחת בקשה
       → מסך פתיחת בקשה מוצג
Step 2: בעל העסק מזין פרטי הבקשה
       → המערכת מקבלת הנתונים
Step 3: בעל העסק שומר את הבקשה
       → הבקשה נפתחת ונרשמת
```

**After refinement**:
```
Step 1: בעל העסק נכנס למסלול פתיחת בקשה לרישוי במערכת
       → מסך פתיחת בקשה חדשה מוצג עם כל השדות הנדרשים למילוי
Step 2: בעל העסק ממלא את פרטי הבקשה (שם עסק, כתובת, סוג פעילות) ולוחץ על כפתור שמירה
       → המערכת מאמתת את הנתונים, מסמנת שדות חובה כתקינים, ומציגה הודעת אישור
Step 3: בעל העסק לוחץ על כפתור שליחה להמשך טיפול
       → הבקשה נשמרת במערכת עם סטטוס 'נפתחה' ומספר בקשה ייחודי מוקצה

Expected Results:
- בקשה חדשה נוצרת עם מספר בקשה ייחודי
- סטטוס הבקשה מוגדר כ'נפתחה'
- הבקשה זמינה להמשך טיפול
```

### E2E Scenario

**Before refinement**:
```
Step 1: בעל העסק פותח בקשה לרישוי
       → הבקשה נרשמת במערכת
Step 2: המערכת מבצעת בדיקת מעבר
       → מתקבלת החלטה
```

**After refinement**:
```
Step 1: בעל העסק ממלא ושולח בקשה חדשה לרישוי עסק במערכת
       → הבקשה נרשמת במערכת עם סטטוס 'ממתינה לבדיקה' ומועברת לתור הטיפול
Step 2: המערכת או הגורם המטפל מבצע בדיקת מעבר על רשומות קיימות, מידע מוקדם ותנאים רלוונטיים
       → המערכת מזהה שנדרש המשך טיפול במסלול שימוש חורג ומעדכנת את סטטוס הבקשה ל'דורש היתר שימוש חורג'
```

## Summary

Light refinement to make test case steps more operational and user-executable, with expected results that include specific business state outcomes. The overall structure and logic remain unchanged, ensuring backward compatibility while improving test case quality.
