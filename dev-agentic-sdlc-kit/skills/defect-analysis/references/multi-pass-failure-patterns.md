# Multi-Pass Failure Patterns

For bugs that have been through one or more fix cycles and keep coming back. They signal that the original design had structural gaps, not just one missed case.

## When to use this

- The ticket was "fixed" and merged, and testing fails it again.
- The same feature area has three or more tickets over a short period.
- A developer says "fixed the issue from the last cycle" but testing finds something different.
- The fix cycle count is three or more (the original plus two or more re-fails).

## Step A: map the failure cycle

Before you read code, read every ticket comment and list:

1. What testing originally reported.
2. What each commit fixed.
3. What testing found each time the bug came back.
4. What changed between each fix.

This gives you the failure topology: the shape of how the bug kept evolving. It usually exposes the structural gap.

## Step B: classify the problem

| Class | Description | Signal |
|---|---|---|
| Two-path divergence | Two parallel code paths should give the same output but were fixed separately and drifted. | A fix in path A worked, and the same scenario in path B is still broken. |
| Blanket filter too broad | A de-duplication, filter or condition was written for one case and covers unintended cases too. | Some errors are silently dropped, and different scenarios show inconsistent output. |
| Implicit precondition violation | A save path assumes clean data but is called when some data is still invalid. | The save fails entirely, or a partial save rolls back everything. |
| Half-complete transition | A state-transition function updates one field but not all the fields the new state needs. | The status changes but data fields stay stale or null. |
| Status ambiguity | One business status separates scenarios that have different technical causes. | Wrong behavior when different actors set the same status. |
| Asymmetric validators | One validator gets a new check, but the parallel validators of the same category do not. | An error shows in one scenario but not in another for the same logical violation. |

## Step C: class-specific checks

**Two-path divergence.**
- List every path that should produce the same output for the same input.
- For each pair: do they call the same validators, use the same limits and defaults, and produce messages in the same format?
- Write a cross-path equivalence test: same input, both paths, same output.

**Blanket filter too broad.**
- Find the filter logic, for example `if (!msg.contains("substring"))`.
- Ask: is this checking string content or field identity?
- If content-based, replace it with identity-based matching (field keys, sets, typed enums).
- Write isolation tests: an item that should be excluded is, an item that should not be excluded is not.

**Implicit precondition violation.**
- Find the save path and write its precondition in plain words: "This save works when ___."
- Find all callers. Does each guarantee the precondition?
- Add a guard (for example, deferring the entity write) for callers where it cannot be guaranteed.

**Half-complete transition.**
- List every field a valid record in the target state needs.
- Verify the transition function sets each one.
- Verify it clears technical flags from the old state.

**Status ambiguity.**
- Find the `isX()` method or the `status == Y` check.
- Ask: can this condition be true for a different scenario than the intended one?
- Add a secondary discriminator unique to the intended scenario.

**Asymmetric validators.**
- Find all validators in the category (email, phone, text, date).
- Do they accept the same parameters and run the same kinds of checks?
- If one has a check the others lack, add it to all of them.

The matching principles are items 6 to 10 of the implementation principles in the `engineering-principles` skill.

## Step D: audit the "after correction" path

Multi-pass failures survive because the initial save path was fixed and the correction or edit path was not. Trace these explicitly:

1. A user opens a failed record and saves with all fields corrected. (The happy path of correction.)
2. A user opens a failed record and saves with some fields still invalid. (Partial correction. This is almost always the missed case.)
3. A user corrects all fields and the record moves to the valid state. Is the entity fully written, or only the status?
4. A user opens a record that was previously corrected and makes a routine edit, such as adding a comment. Does the record stay valid, or does the save re-trigger validation or transition logic that should not apply?

If any of these four is not handled in the code, it is the source of the next test failure.

## Confidence rules for multi-pass analysis

| Situation | Cap | Reason |
|---|---|---|
| Only one fix cycle so far | Medium | The structural gap may not be visible yet. |
| Two or more fix cycles | Medium | The pattern is clear, but the code must be verified to confirm the class. |
| All four paths traced in code | High | Full verification. |
| Any path traced only from ticket comments, not code | Low | You cannot confirm it without reading the implementation. |

## Phrases for the root cause section

- "Two parallel paths producing the same output diverged after commit X: path A was fixed and path B was not audited."
- "The de-duplication filter matched on message content, not field identity. It suppressed errors for fields outside the original set."
- "The save path had an implicit precondition (all values fit their columns) that does not hold during step-by-step correction of an invalid record."
- "`transitionFromX()` updated only the status column and left the entity's field values nulled or stale."
- "The `isX()` check tested only the business status, which both the system and staff can set. They need different code paths."
- "The email and phone validators were asymmetric: the text validator had a length check and the others did not, so length violations were invisible on the normal path."
