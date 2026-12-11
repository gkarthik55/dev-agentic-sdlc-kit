# Finding Classification and Report Format

## Severity levels

| Severity | Criteria | Examples |
|---|---|---|
| Critical | Data corruption, cross-account exposure, a severe security bypass, or a major production failure affecting many users or accounts. | A query with no account filter. A conversion overwrites data with null. A transaction commits partial data with no rollback. |
| High | A significant business workflow failure, an unauthorized operation, or a major regression in existing functionality. | A missing permission check on a save. A shared service change breaks an existing list. A transition leaves a record inconsistent. |
| Medium | Valid scenarios fail under specific conditions, or important edge cases are not handled. | A null failure when an optional field is null. A value exactly at the column maximum is truncated. A double submit creates a duplicate. |
| Low | Limited impact, a minor functional inconsistency, or a maintainability concern that could become a defect. | A missing null check on an unlikely path. Needless object creation in a loop. |
| Requirement Gap | A missing, ambiguous or contradictory requirement that the ticket and the code cannot resolve. | The ticket says "save should work" with no behavior on validation failure. |
| Test Gap | An important scenario that no test covers. | No test for concurrent save, soft-deleted records or unauthorized access. |
| Potential Risk | A credible risk backed by technical reasoning that needs more evidence, production data or owner clarification. | "If account X has no lookup entry for this code, this path fails. I cannot verify account X's configuration from here." |

## Finding template

Every finding has all of these:

```text
### [SEVERITY] F-NNN: Title

Affected: file: class.method() at line NNN
Requirement: the acceptance criterion or business rule involved
Category: the phase that found it (Break-the-Scenario, Regression, Account Isolation, ...)

Scenario:
1. Precondition or setup state
2. User action or system event
3. Specific input or data condition

Expected behavior: what should happen
Actual behavior (from code analysis): what the code does, citing lines

Root cause: why the code behaves wrongly
Impact: users, data, workflows or accounts affected

Recommended correction: the smallest safe fix
Suggested regression test: a specific scenario with inputs and assertions

Evidence:
the code or diff that shows the issue
```

Rules:

- One finding per issue. Do not combine issues.
- Every finding cites a file, a method and a line.
- Every finding has a concrete scenario. Not "this could be a problem" but "when X happens, Y occurs because of line Z."
- Distinguish confirmed defects (traced through code) from potential risks (credible, not fully verified).

## Report format

````markdown
# Adversarial Review: PROJ-123, [Brief Summary]

| Field | Value |
|---|---|
| PR | #NNN |
| Ticket | PROJ-123 |
| Conventional review | Completed / Pending / N/A |
| Total findings | N |
| Critical | N |
| High | N |
| Medium | N |
| Low | N |
| Requirement gaps | N |
| Test gaps | N |
| Potential risks | N |
| Overall risk | Critical / High / Medium / Low |
| Verdict | Request Changes / Approve with Risks Documented / Approve |

## 1. Requirement Gaps
[Findings, or "No gaps identified. All acceptance criteria are addressed and unambiguous."]

## 2. Missing or Incomplete Implementation
[Scenarios from the requirements that the code does not cover.]

## 3. Break-the-System Scenarios
[Failure scenarios from phase 2, traced through code.]

## 4. Existing Workflow Regression Risks
[Callers, shared components and existing features that may break.]

## 5. Database and Data-Integrity Risks
[Transaction, query, schema and data-assumption issues.]

## 6. Multi-Account and Authorization Risks
[Isolation, scope access, permission and data-leakage issues.]

## 7. Integration and Failure-Handling Risks
[External-system failure scenarios. "N/A" if no integrations are touched.]

## 8. State-Transition and Workflow Risks
[Transition completeness, correction paths, concurrent transitions. "N/A" if no state machine.]

## 9. Missing Test Scenarios
[Specific test gaps with recommended scenarios.]

## 10. Cross-Module and Hidden Dependencies
[Related tickets, hidden contracts, deployment dependencies.]

## 11. Prioritized Findings and Recommended Corrections
[All findings ordered by severity, Critical first, each with the smallest safe correction.]

## 12. Overall Risk Assessment and PR Verdict

### Risk Summary
[2 to 3 sentences: the overall risk of merging, the most dangerous failure mode, the blast radius.]

### Verdict
[From the table below.]

### Recommended QA Focus Areas
[The top 3 to 5 scenarios testers should prioritize.]
````

### Verdict table

| Findings | Decision |
|---|---|
| Any Critical | Request Changes. |
| High but no Critical | Request Changes. |
| Unresolved requirement gaps that affect correctness | Request Changes. Correctness cannot be assessed. |
| Only Medium, Low, Test Gaps and Potential Risks | Approve with Risks Documented. |
| No findings | Approve. The adversarial review found no failure scenarios. |

### Section rules

- If a section has no findings, write "No issues identified" and one sentence on what you checked. Do not omit the section.
- Do not duplicate findings across sections. Each appears once, in the most relevant section. The prioritized list refers to them by ID.
- The verdict considers this review and the conventional review together.

## Relationship with the conventional review

| Review | Role | When |
|---|---|---|
| `pr-review` | Correctness, security, standards, maintainability, approval matrix. | Run first. |
| This review | Break-the-system scenarios, regression attack, hidden defects. | Run after, to challenge what the conventional review accepted. |

The conventional review confirms that the implementation is correct. The adversarial review challenges whether that holds under unexpected conditions, whether it breaks something else, and whether there are scenarios the implementation never considered.
