# Pre-Merge Quality Gates

Run every item before you declare an implementation done. A change that passes the problem-solving discipline but fails a gate here is not ready for review.

## Gate 1: Requirement completeness

Every requirement in the ticket is addressed, not only the title or the first paragraph.

- [ ] The full description is read, every paragraph.
- [ ] Every comment is read. Developers and testers add critical constraints in comments.
- [ ] Acceptance criteria are identified and matched one by one against the implementation.
- [ ] Linked tickets are read: related issues, parent epics, duplicates, earlier fixes.
- [ ] Attachments and screenshots are reviewed.
- [ ] If testers gave steps to reproduce, those exact steps pass with the fix.
- [ ] If the ticket describes several scenarios ("this fails and that fails"), all are covered.
- [ ] If an earlier fix attempt exists, you understand why it failed and how this one avoids that.
- [ ] If the ticket was reopened, the reason is read and the new gap is addressed.

If the ticket says "X should happen" and your fix makes X happen in one scenario but not another, the ticket is not satisfied. Partial compliance fails the gate.

## Gate 2: Best and most reliable resolution

Confirm this is the most robust fix, not the first one that worked.

- [ ] The approach fixes the root cause, not only the visible symptom.
- [ ] Among the approaches considered, the chosen one is the most resilient: it holds if surrounding code evolves (a message format changes, an enum value is added, a caller changes).
- [ ] The fix does not depend on an external system to enforce a constraint your system needs.
- [ ] The fix works for all data states: new records, old and migrated records, partially populated records, records in error states, records with null legacy fields.
- [ ] The fix works for all relevant account or tenant configurations, not only the test account.
- [ ] Every assumption is documented.
- [ ] If a simpler approach was rejected, the concrete reason is written down.
- [ ] The fix is minimal. Every extra line is a possible regression.

## Gate 3: Coding standards

The change looks like the rest of the code base and follows its conventions. The implementation checklist has the detail. If it and this gate differ, this gate governs.

- [ ] Language level: only features of `conventions.language_level`.
- [ ] Helper libraries and comparators used as the project does (compare function, not subtraction).
- [ ] No raw types. No magic numbers or strings.
- [ ] Null and collection handling follows the project's helpers. Both branches of optional-field conversions are present.
- [ ] Logging uses the project framework, parameterized, with the right levels, identifiers in warn and error messages and no sensitive data. All temporary debug logs are removed.
- [ ] The project's architecture rules are met (from a stack skill if the profile names one, otherwise from the existing code): logic in the service layer, narrowest UI scope, queries defined where the project defines them, no string-built queries, no inline scripting.
- [ ] No ticket IDs in comments. Comments are short and explain why, not what. No commented-out code, no unreferenced TODOs, no dead code.
- [ ] New files follow the project's header convention.

## Gate 4: Regression prevention

Nothing that worked before is broken.

- [ ] Every call site of the changed method or class is found, and its behavior verified. Not only the one being fixed.
- [ ] Shared conversion classes: the fix for feature A does not change how feature B loads or saves.
- [ ] Shared services: the fix does not change behavior for unrelated callers.
- [ ] Entity changes do not break existing queries that select from that entity.
- [ ] Signature changes: every caller is updated.
- [ ] Migration: existing production data satisfies the new constraint, or the script handles existing rows safely.
- [ ] No incidental behavior change outside the fix scope.
- [ ] Related screens and features that share the touched code are walked through, or noted as not verified with a reason.

## Gate 5: Side effects

The fix causes no unintended change in adjacent features, shared infrastructure or cross-cutting concerns.

- [ ] Changes to shared UI or session state: no other panel or screen that uses the same state is affected.
- [ ] Conversion changes: other screens using the same class are unaffected.
- [ ] Transaction boundary changes: adjacent operations in the same transaction are not affected (a method that now throws earlier rolls back more than before).
- [ ] Caches: if cached data changes, invalidation is explicit.
- [ ] Events and observers: if you add or remove an event, downstream observers are identified and verified.
- [ ] Schema changes do not affect integrity, nullability or defaults for other features.
- [ ] Security: the fix does not expose data or bypass a permission check, especially for shared entity reads.
- [ ] UI changes do not affect other components on the page that share bean state or refresh regions.
- [ ] Performance: no N+1 query, no unbounded collection load, no new blocking operation.

## Gate 6: Reliability

The change is hardened for production.

**Failure modes**
- [ ] All failure paths are handled, not only the happy path.
- [ ] No empty catch blocks. Every exception is handled meaningfully or rethrown.
- [ ] No silent swallowing. Unexpected failures are logged at error with the entity type and IDs.
- [ ] Every lookup by ID and every nullable return value is null-checked.

**Concurrency and state**
- [ ] Safe under concurrent requests: no race in session-level or shared in-memory state.
- [ ] Versioned entities handle optimistic-lock conflicts.
- [ ] An action triggered twice (double click, double submit, re-save) is safe and idempotent.

**Transactions**
- [ ] If the transaction rolls back mid-fix, the system stays consistent and recoverable.
- [ ] Operations that must be atomic share one transaction boundary.
- [ ] No transaction starts inside a loop.

**Data compatibility**
- [ ] Works for old and migrated records with null or missing fields.
- [ ] Works for partially populated records (error states, incomplete imports, partly corrected records).
- [ ] Behaves the same for records created before and after an earlier schema change.

**Data isolation**
- [ ] No data leaks across account or tenant boundaries.
- [ ] Correct for accounts with different configurations.
- [ ] No hardcoded account ID, user ID or environment value.

**Scale**
- [ ] No unbounded queries on large datasets.
- [ ] No quadratic loops that run a query or heavy operation per item.
- [ ] Large collections have pagination or limits.

## Final declaration checklist

Before you say "this implementation is complete", confirm all of these:

```text
[ ] Requirements   Every stated requirement, criterion and comment is addressed.
[ ] Resolution     The root cause is fixed. The most reliable approach is chosen. No fragile assumptions.
[ ] Standards      Language level, framework rules, logging, null patterns and naming comply.
[ ] Regression     All call sites are checked. No existing behavior is broken.
[ ] Side effects   No unintended impact on adjacent features or shared infrastructure.
[ ] Reliability    Failure modes are handled. Safe under concurrency, rollback, legacy data and multiple accounts.
[ ] Diff reviewed  The final diff is read end to end: no stray changes, debug artifacts or unrelated edits.
[ ] Tests          Relevant tests pass (or are stated as not run). New tests cover the changed logic.
[ ] Out of scope   Items not fixed are named. Remaining risk is documented.
[ ] Deploy action  Stated explicitly.
[ ] Tracking file  Updated with the root cause, fix summary, test instructions and known risks.
```

If any item is unchecked, the implementation is not complete. Do not declare it done.
