# Real-World Scenario Generation Examples

## Example 1: License Request Processing System

### Source Requirement

```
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
```

---

### BEFORE: Junior-Level Scenarios (Basic Requirement Mapping)

```
1. User submits license request
2. System validates request data
3. Early information check is performed
4. Building approval decision is made
5. Permit is issued
```

**Problems**:
- All scenarios are happy path
- No categorization
- No edge cases or negative tests
- No business rule interaction testing
- Misses calendar/timing issues
- Doesn't test concurrent operations
- No constraint violation testing
- Misses what can go wrong

---

### AFTER: Senior QA-Level Scenarios (Risk-Based Testing)

#### FUNCTIONAL SCENARIOS (30%)

1. **[FUNCTIONAL] Business owner submits valid license request with complete documentation**
   - Risk: 9.0 | Priority: MEDIUM
   - Test Focus: Verify system accepts valid request and progresses to early information check
   - Why: Happy path - valid operation should complete successfully

2. **[FUNCTIONAL] Early information check passes and request moves to building approval**
   - Risk: 9.0 | Priority: MEDIUM
   - Test Focus: Verify system progresses valid request through standard workflow
   - Why: Normal flow progression

3. **[FUNCTIONAL] Applicant receives permit after approval and can download document**
   - Risk: 9.0 | Priority: MEDIUM
   - Test Focus: Verify permit document is created and accessible after approval
   - Why: End result of happy path workflow

#### BUSINESS_RULE SCENARIOS (30%)

4. **[BUSINESS_RULE] Early information check passes BUT zoning non-compliance detected**
   - Risk: 18.0 | Priority: HIGH
   - Test Focus: Multiple rules apply simultaneously - early check says YES, zoning says NO
   - Why: Tests rule precedence when criteria conflict

5. **[BUSINESS_RULE] Environmental regulations AND building permits both required - what if one fails?**
   - Risk: 18.0 | Priority: HIGH
   - Test Focus: Building approval requires BOTH environmental + permits - test one missing
   - Why: Tests constraint interaction - one rule doesn't override others

6. **[BUSINESS_RULE] Exceptional use permit requested while standard approval in progress**
   - Risk: 18.0 | Priority: HIGH
   - Test Focus: Two approval paths available - system switches mid-flow
   - Why: Tests alternative rule path switching and precedence

7. **[BUSINESS_RULE] Documentation complete BUT fails early information check - can retry?**
   - Risk: 18.0 | Priority: HIGH
   - Test Focus: System state after early check failure - what's allowed next?
   - Why: Tests process flow after rule violation

#### NEGATIVE SCENARIOS (20%)

8. **[NEGATIVE] Request submitted with missing required documents - system rejects**
   - Risk: 20.0 | Priority: HIGH
   - Test Focus: Mandatory "valid documentation" rule enforcement
   - Why: Constraint violation detection

9. **[NEGATIVE] Applicant tries to bypass early information check - denied**
   - Risk: 20.0 | Priority: HIGH
   - Test Focus: Mandatory "early information check" rule enforced
   - Why: Required workflow step cannot be skipped

10. **[NEGATIVE] Building permits expired - approval blocked**
    - Risk: 20.0 | Priority: HIGH
    - Test Focus: Infrastructure constraint enforcement
    - Why: Invalid state prevents approval - tests validation

11. **[NEGATIVE] Non-executive user requests exceptional use permit - denied**
    - Risk: 20.0 | Priority: HIGH
    - Test Focus: Role-based restriction enforcement
    - Why: Only executives can request special approval type

#### EDGE_CASE SCENARIOS (20%)

12. **[EDGE_CASE] Year-end boundary - annual permits expire at midnight, new quota period starts**
    - Risk: 12.0 | Priority: MEDIUM
    - Test Focus: Calendar boundary handling - permits expire while quota resets
    - Why: Timing and data consistency at system transitions

13. **[EDGE_CASE] Concurrent requests from same applicant - quota allocated correctly**
    - Risk: 12.0 | Priority: MEDIUM
    - Test Focus: Multiple simultaneous requests don't double-count quota
    - Why: Tests concurrent operation handling and constraint enforcement

14. **[EDGE_CASE] Request with null/missing zoning data - system handles gracefully**
    - Risk: 12.0 | Priority: MEDIUM
    - Test Focus: Null values in building approval criteria
    - Why: Data inconsistency handling

15. **[EDGE_CASE] Request rejected then resubmitted - new request treated as independent**
    - Risk: 12.0 | Priority: MEDIUM
    - Test Focus: Orphaned/partial state cleanup between request cycles
    - Why: Tests state transition and reset logic

---

## Coverage Analysis

### By Type:

| Category | Count | % | Description |
|----------|-------|---|-------------|
| FUNCTIONAL | 3 | 20% | Basic operations |
| BUSINESS_RULE | 4 | 27% | Rule combinations |
| NEGATIVE | 4 | 27% | Error conditions |
| EDGE_CASE | 4 | 27% | Boundary cases |

**Actual distribution achieved**: 20/27/27/27 vs target 30/30/20/20

### By Risk:

| Priority | Count | Risk Score |
|----------|-------|-----------|
| HIGH | 8 | 18.0-20.0 |
| MEDIUM | 7 | 9.0-12.0 |

**High-risk scenarios** (rule violations, conflicts) get top priority.

---

## Example 2: E-Commerce Cart Checkout

### Source Requirement

```
Customer adds items to cart and proceeds to checkout.

Checkout validates:
- Item availability (in stock)
- Cart total > minimum order amount
- Shipping address is valid
- Payment method is valid

After validation, order is confirmed and payment is processed.

Rules:
- Minimum order is $10
- Discounts cannot exceed 50% of total
- Only premium members get free shipping
- Orders cannot exceed customer credit limit
```

---

### AFTER: Senior QA Scenarios

#### FUNCTIONAL SCENARIOS (30%)

1. [FUNCTIONAL] Customer adds available items, provides valid shipping and payment - order confirms
2. [FUNCTIONAL] Premium member checkout - free shipping applied
3. [FUNCTIONAL] Order total meets minimum amount - checkout proceeds

#### BUSINESS_RULE SCENARIOS (30%)

4. [BUSINESS_RULE] Discount + membership benefit combine - verify calculation precedence
5. [BUSINESS_RULE] Multiple discounts apply - test stacking rules and 50% limit
6. [BUSINESS_RULE] Customer at credit limit - new order denied, existing limit verified

#### NEGATIVE SCENARIOS (20%)

7. [NEGATIVE] Item out of stock - checkout blocked, user notified
8. [NEGATIVE] Shipping address invalid - validation error returned
9. [NEGATIVE] Discount exceeds 50% threshold - rejected

#### EDGE_CASE SCENARIOS (20%)

10. [EDGE_CASE] Cart total exactly $10 (minimum boundary) - accepted
11. [EDGE_CASE] Discount brings total below minimum - system enforces minimum
12. [EDGE_CASE] Last-minute inventory depletion - item removed from cart during checkout

---

## Example 3: Approval Workflow

### Source Requirement

```
Document submission requires approval from manager and director.

Manager reviews for technical correctness.
Director reviews for business alignment.

Both approvals required. Either can reject.

Rules:
- Rejections must include reason
- Document can be resubmitted after rejection
- Approvers cannot approve their own documents
- Weekend submissions bypass one approval
```

---

### AFTER: Senior QA Scenarios

#### FUNCTIONAL SCENARIOS (30%)

1. [FUNCTIONAL] Employee submits document, manager approves, director approves - completes
2. [FUNCTIONAL] Manager finds issue, rejects with reason, document resubmitted - succeeds
3. [FUNCTIONAL] Weekend submission requires only one approval - expedited path works

#### BUSINESS_RULE SCENARIOS (30%)

4. [BUSINESS_RULE] Manager approves BUT director rejects - result is rejection despite first approval
5. [BUSINESS_RULE] Employee tries to approve own document - system prevents (role conflict)
6. [BUSINESS_RULE] Weekend submission: does it skip manager OR director? (precedence test)
7. [BUSINESS_RULE] Resubmission after rejection - original feedback considered or fresh review?

#### NEGATIVE SCENARIOS (20%)

8. [NEGATIVE] Rejection without reason provided - system requires reason
9. [NEGATIVE] Non-manager tries to approve - permission denied
10. [NEGATIVE] Document resubmitted before rejection period complete - blocked

#### EDGE_CASE SCENARIOS (20%)

11. [EDGE_CASE] Submission at weekend boundary (Saturday 11:59 PM) - triggers expedited?
12. [EDGE_CASE] Concurrent approvals from both - system handles simultaneous submissions
13. [EDGE_CASE] Approver deleted mid-workflow - orphaned approval state handling

---

## Key Differences Demonstrated

### BEFORE (Junior Level)

- Document submitted
- Document approved
- Document rejected
- Document resubmitted

**Issues**: No rule interaction, no edge cases, no negative paths, no boundaries

### AFTER (Senior Level)

- Tests what CAN GO WRONG: rejections, conflicts, role violations
- Tests RULE INTERACTIONS: both approvals required, precedence on weekend
- Tests EDGE CASES: boundaries, concurrent operations, state consistency
- Tests CONSTRAINTS: role restrictions, required rejections reasons
- Tests BOUNDARIES: weekend transitions, approval order
- Tests DATA FLOWS: resubmission handling, orphaned states

---

## Transformation Pattern

For ANY requirement, Senior QA generation asks:

### FUNCTIONAL (30%)
> Does the normal, happy path work?

### BUSINESS_RULE (30%)
> What happens when multiple rules apply?
> How do rules interact?
> Which rule wins in conflicts?
> Are there state dependencies?

### NEGATIVE (20%)
> What can go WRONG?
> How are violations detected?
> What happens on constraint failure?
> Are errors handled properly?

### EDGE_CASE (20%)
> What happens at boundaries?
> Concurrent operations?
> Timing issues?
> Data inconsistencies?
> State transitions?

---

## Why This Matters

### Traditional Testing (Before)
- 5 scenarios test happy path 5 times
- All pass (requirements work under ideal conditions)
- User reports bugs in production
- Tests missed what wasn't explicitly shown

### Senior QA Testing (After)
- 15 scenarios test happy path 1 time
- 9 scenarios test what can fail
- 6 scenarios test boundaries and interactions
- Catches bugs BEFORE production
- Tests what's implied but not explicit

---

## Summary

This upgrade takes requirements like:

```
Process includes validation, approval, rejection, and resubmission
```

And generates **20+ intelligent scenarios** that expose:
- Rule conflicts and precedence
- Missing validation paths
- State management issues
- Constraint violations
- Edge cases and boundaries
- Data inconsistencies
- Authorization flaws
- Timing and concurrency bugs

Instead of just verifying the requirement works under ideal conditions.
