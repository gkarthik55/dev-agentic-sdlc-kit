# Scenario Categories

## What testing a ticket means

Testing a ticket is more than checking the reported bug. It covers five things:

1. **The fix.** The reported scenario now works.
2. **Edge cases.** The boundaries around the fix.
3. **Regression.** Nothing that worked before is broken.
4. **Related workflows.** Every path that touches the changed code still works.
5. **Data integrity.** Saves produce the right stored state and loads show the right data.

Two failure modes to avoid:

| Failure mode | What happens | Result |
|---|---|---|
| Shallow testing | Only the reported steps are tested. Variants are missed. | The bug returns from a different trigger. |
| Tunnel testing | The fix is tested in isolation. Related features are missed. | A regression ships. |

## Non-negotiable rules

- Never test only the happy path. Every save is also tested with missing or null data.
- Never assume a fix is isolated. Read the changed files to find the blast radius.
- Never skip regression when the changed class is shared (data conversion, service, validator).
- A scenario is incomplete without a precondition, an action, an expected result and the data used.
- An expected result must be specific. "Works correctly" is not a result.

## Mandatory categories per entry point

| Category | Description | Include when |
|---|---|---|
| Happy path | Normal use with valid data. | Always. |
| Null or empty input | Required fields missing or null. | Always. |
| Boundary values | Minimum and maximum length, date ranges, numeric limits. | The field has a size or range constraint. |
| Existing record edit | Update an existing record, not only create one. | The change touches save logic. |
| No-change save | Open a record and save without modifying it. | The change touches save logic. |
| Partial save | Fill some fields and leave others blank. | Form saves. |
| Concurrent access | Two users edit the same record. | Optimistic locking is involved. |
| Permission boundary | A user with the minimum required role. | The change touches permissions. |
| Account variation | Test on a second account or tenant. | The behavior could depend on account configuration. |
| Data-loss check | After a scenario that creates or modifies records, verify related records were not deleted or corrupted. Count rows before and after. | The change touches a method that deletes, updates or filters a collection. |

## Coverage level

| Level | Criteria |
|---|---|
| Complete | All entry points are identified. Happy path, negative and regression cases are defined. |
| Partial | Entry points are identified, but some edge cases or regression scenarios are missing. |
| Insufficient | The blast radius cannot be determined. A manual code review is needed before testing. |

## Rules for reading the change

1. Read the changed files before you derive scenarios. Do not guess.
2. Trace the call chain from the UI to storage.
3. Find all entry points that call the changed method.
4. Read private helpers that the changed method calls.
5. Include at least one negative case per scenario group.
6. Include a regression block for every shared class that changed.
7. If the change touches data conversion, test both directions: save and display.
8. If the change touches a service used by several features, every consuming feature is in regression scope.
9. If the change includes a database migration, check the data state before and after.
10. If you cannot determine the blast radius from reading, say so.
