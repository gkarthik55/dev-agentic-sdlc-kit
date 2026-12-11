# Test Report Format

Use this format for large or high-risk changes. A small change uses `minimum-test-plan-template.md`.

```markdown
# Test Plan: PROJ-123, [Summary]

| Field | Value |
|---|---|
| Ticket type | Defect / Maintenance / Feature |
| Fix type | Data conversion / Service logic / UI page / Migration / Configuration |
| Blast radius | Low / Medium / High |
| Coverage level | Complete / Partial / Insufficient |
| Test environment | Local / QA / UAT |
| Accounts | The account types covered, for example "default account" and "account with the option enabled" |

## Changed Files
| File | Change summary | Impact |
|---|---|---|
| `FeatureConverter` | `toEntity()` keeps the linked ID when the input is null | All saves through this converter |
| `FeatureController` | Fills the linked ID before the conversion call | The UI save flow only |

## Test Scenarios

### Group 1: Fix verification
| # | Scenario | Precondition | Steps | Expected result | Priority |
|---|---|---|---|---|---|
| TC-01 | Happy path: [describe] | [state] | 1. Do X 2. Do Y | [specific outcome] | P1 |
| TC-02 | Negative: missing field | [state] | 1. Leave the field blank 2. Save | A validation error shows and nothing is saved | P1 |

### Group 2: Edge cases
| # | Scenario | Precondition | Steps | Expected result | Priority |
|---|---|---|---|---|---|
| TC-03 | Null link on a comment-only save | A record with a linked item | 1. Open the record 2. Add a comment only 3. Save | The link is preserved | P1 |

### Group 3: Regression
| # | Scenario | Precondition | Steps | Expected result | Priority |
|---|---|---|---|---|---|
| TC-04 | [Regression] Create a new record | None | 1. Create a record 2. Fill all fields 3. Save | All fields saved correctly | P2 |
| TC-05 | [Regression] Edit an existing record | An existing record | 1. Open it 2. Change field X 3. Save | Field X is updated and all other fields are unchanged | P2 |

### Group 4: Related workflows
| # | Scenario | Workflow | Steps | Expected result | Priority |
|---|---|---|---|---|---|
| TC-06 | [Workflow] The list view shows saved data | List view | 1. Save through the fix 2. Open the list | The record appears with the correct values | P2 |

## Risks and Gaps
| Risk | Details | Mitigation |
|---|---|---|
| Import pipeline not covered | The import also calls the changed converter | Run an import manually and verify the link is preserved |
```

## Rules for the report

- Every scenario has a specific, measurable expected result.
- Label regression scenarios `[Regression]` and workflow scenarios `[Workflow]`.
- State the coverage level and say why if it is not Complete.
- List what was not tested and why.
- Do not claim any scenario passed. This is a plan, not a test result.
