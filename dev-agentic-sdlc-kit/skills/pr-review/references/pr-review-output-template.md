# PR Review Output Format

Every review follows this structure, so reviews are scannable, actionable and auditable.

````markdown
# PR Review: PROJ-123, [Brief PR Summary]

| Field | Value |
|---|---|
| PR | #NNN (or branch name) |
| Ticket | PROJ-123 |
| Branch | feature/PROJ-123-description |
| Files changed | N |
| Verdict | Approve / Approve with Comments / Request Changes |
| Blockers | N |
| Majors | N |
| Minors | N |
| Suggestions | N |
| Questions | N |
| Blast radius | Low / Medium / High |
| Deploy action | As defined by the profile, or the generic levels in `deploy-actions.md` |

## Summary
[2 to 3 sentences: what the PR does, whether it addresses the ticket, overall assessment.]

## Ticket Alignment
[Does the PR solve the problem in the ticket? Any scope creep? Missing acceptance criteria?]
[If the user asked whether certain requirements already worked before the change,
include a subsection that answers it with evidence from the pre-change code.]

## Findings

### [BLOCKER] 1. Title (file:line)
[Description with the specific code reference and why it is wrong.]
[The correct pattern, if applicable.]
**Category:** Keep / Simplify / Remove / Investigate Further

### [MAJOR] 2. Title (file:line)
[Description with the specific code reference.]
**Category:** Keep / Simplify / Remove / Investigate Further

### [MINOR] 3. Title (file:line)
[Description.]
**Category:** Keep / Simplify / Remove / Investigate Further

### [SUGGESTION] 4. Title (file:line)
[Optional improvement and the reasoning.]
**Category:** Keep / Simplify / Remove / Investigate Further

### [QUESTION] 5. Title (file:line)
[What is unclear, the possible interpretations, and why clarification is needed.]

[If there are no findings, write: "No issues found. The full checklist was run against all N changed files.
The code is correct, follows the project's standards and addresses the ticket." Then skip the
line-by-line section and continue with the checklist results.]

## Line-by-Line Change Categorization

[One table per commit when you review several commits. Categorize every meaningful change:
logic, structure or behavior. Not whitespace.]

| File | Change | Category | Reason |
|---|---|---|---|
| FeatureController:45 | Added a null check before save | **Keep** | Prevents a null failure on the partial-save path |
| FeatureConverter:112 | Reformatted a method signature | **Remove** | Whitespace only, adds noise to the diff |
| FeatureService:78 | Added the account filter to a query | **Keep** | Required for data isolation |

Category values:
- **Keep**: necessary and correct.
- **Simplify**: correct but can be cleaner.
- **Remove**: unnecessary or redundant.
- **Investigate Further**: uncertain. Needs more information or testing.

## Root Cause Verification (defect PRs only)
[Does the fix match the stated root cause?]

## Regression Risk
[Blast radius, affected callers and the recommended test scope.]

## Checklist Results
| Section | Status | Notes |
|---|---|---|
| 1. Ticket alignment | Pass / Minor / Fail | [Brief note if not pass] |
| 2. Code correctness | | |
| 3. Persistence | | |
| 4. Migration scripts | | |
| 5. Exception handling | | |
| 6. Logging | | |
| 7. Naming and structure | | |
| 8. UI and session state | | |
| 9. Services and transactions | | |
| 10. Security, isolation and access control | | |
| 11. Performance | | |
| 12. Declarative rules and configuration | | |
| 13. External integrations | | |
| 14. Test coverage | | |
| 15. Dependencies | | |
| 16. Language-level compatibility | | |

## What Was Done Well
[Specific positive observations: edge-case handling, clean patterns, good tests, defensive code.
Always include this section.]
````

## Status legend

- **Pass**: all items passed.
- **Minor**: minor issues found (Minor or Suggestion findings).
- **Fail**: significant issues found (Blocker or Major findings).
- **N/A**: the section does not apply to this PR.

When to mark N/A:

- Persistence: no entity, query or persistence changes.
- Migration scripts: no migration scripts.
- UI and session state: no view, controller or UI changes.
- Services and transactions: no service or transaction changes.
- Declarative rules: no rule or configuration files changed.
- External integrations: no integration or SDK changes.
- Dependencies: no build-file changes.
- Sections 1, 2, 5, 6, 7, 10, 11, 14 and 16 apply to every PR. Never mark them N/A.

## Examples of good "done well" feedback

- "Both null and non-null branches are handled in the conversion for every optional reference field. No stale-data risk."
- "Good defensive guard: the lookup result is null-checked at all three call sites."
- "Clean separation: the validation logic is in its own method and can be tested without the controller."
- "The account is taken from the session throughout the new service methods, never from the transfer object."
- "The comparator uses the compare function, not subtraction, which avoids overflow on extreme values."
