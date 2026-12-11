# Implementation Principles

Lessons that prevent repeated fix-and-retest cycles. Each one comes from a failure pattern: a first fix that handled one case and left related cases broken.

## Before you write code

1. **List every code path, not only the happy path.** For a feature with conditions, draw the paths as a tree or table. For each path, check that it runs the same validations and produces the same output as its equivalent paths. Write that equivalence down as a test first.
2. **Treat external systems as unreliable.** If your system needs a constraint to hold, your system must enforce it, even when an outside system claims to. A client-side length limit does not protect your database column.
3. **Define the error-message contract first.** When several paths produce messages that are merged or de-duplicated, fix the format up front. Prefer a structured object (`field`, `limit`, `actual`, `type`) to a formatted string. If you must use strings, define one shared constant and never repeat the literal.
4. **Write down the preconditions of every save.** Ask: what must be true about this data for the save to succeed? Put the answer in a comment at the save point. If a caller cannot guarantee it, add a guard.
5. **Describe the whole problem before you fix any part of it.** Write one paragraph covering all dimensions. If it reveals dimensions you have not addressed, address them. A reported bug is a sign of a design gap, not of one specific gap.

## During design

6. **Design the partial-correction case.** When users edit data that failed validation, decide what happens if they fix some fields and not all. Do not send a partly corrected record through the final write path. Save the draft only, and write to the real record when all validations pass.
7. **Keep validator interfaces symmetric.** If one validator accepts a parameter such as `maxLength`, every validator of the same kind accepts it, even if unused today. Asymmetric interfaces drift.
8. **Do not use a business status as a technical discriminator.** A status such as "invalid" says what state a record is in, not why. Add a second field that identifies the cause when different actors can set the same status for different reasons.
9. **Make a transition function finish the job.** A function that moves a record from state X to state Y must leave a complete, valid Y record, with no stale values from X. List every field a valid Y needs and check each one is set.
10. **Separate detection, reporting and persistence.** "Which fields are bad", "what does the user see" and "how do we store the failure" belong in separate methods so each can be tested and changed alone.

## During implementation

11. **Filter by identity, not by content.** Do not decide which field a message belongs to by searching its text. Use the field key, the object, or a typed enum. Text matching breaks when wording changes or two fields share a phrase.
12. **Audit parallel implementations.** After fixing logic in one place, search for every other place that does the same thing. Two paths built at different times drift apart unless kept in sync.
13. **Audit the neighborhood of a reported bug.** Before you fix the reported point, ask which other paths in the same feature have the same gap, and fix the class of problem.

## Testing

14. **Test boundaries first for any size or length limit.** For a limit of N, test N, N-1, N+1, null and empty (and 0 for numeric limits).
15. **Test that parallel paths agree.** If two paths should produce equal results, assert it: same input through path A and path B gives the same output.
16. **Test include/exclude logic alone.** Cover an item that should be excluded, an item that should be kept, and an item whose content overlaps but whose identity differs.
17. **Test that errors accumulate.** Run all validators on one input with several violations and assert that every expected error appears in the final output.

## Review

18. **Challenge every assumption.** For each implicit assumption about an outside system, a data state or the environment, ask what happens if it is wrong. Common places: lookups, default values, checks that assume another system validated something.
19. **Compare new paths with existing ones.** When a new path is added, find existing paths that do similar work and confirm the new path handles the same edge cases.
20. **Check that a condition identifies only its scenario.** For `if (isX())` or `status == Y`, ask whether the condition can be true for a different scenario than the one intended. If yes, it needs another condition.
21. **Review the "after correction" path as carefully as the first save.** Walk through what happens when a user corrects some fields, then all fields, and what state the record is in after each save.
