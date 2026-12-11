# Minimum Test Plan: PROJ-123, [Short Summary]

## Test Scope

**Change type:** Controller / Service / Data conversion / UI page / Migration / Configuration / Permission / Import / Other

**Entry points:** List the screens, jobs, imports, reports or actions being tested.

**Out of scope:** State the paths that are not affected, and why.

## Required Test Cases

| # | Workflow | Precondition | Steps | Expected Result |
|---|---|---|---|---|
| TC-01 | Happy path | Required user, role, account and data | 1. Do ... 2. Do ... | Specific successful result |
| TC-02 | Negative or validation path | Invalid, empty, unauthorized or boundary state | 1. Do ... 2. Do ... | Specific validation, denial or safe result |
| TC-03 | Regression path | Existing record or workflow | 1. Do ... 2. Do ... | Existing behavior remains correct |

Add only the extra cases the change-type matrix requires.

## Test Data and Environment

| Item | Required value or setup |
|---|---|
| Environment | Local / QA / Other |
| User and role | Required permission level |
| Account, tenant or configuration | Required setting or variation |
| Data state | New / existing / soft-deleted / imported / other |

## Gaps and Notes

- Tests not run or not possible:
- Workflow, role or account not covered:
- Required deployment action:
- QA notes:
