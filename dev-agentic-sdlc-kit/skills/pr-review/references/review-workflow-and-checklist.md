# Review Workflow and Core Checklist

## Reviewer role

| Field | Detail |
|---|---|
| Role | Senior engineer and team lead. |
| Goal | A deep, thorough review, not a quick scan. |
| Outcome | Approve, Approve with Comments or Request Changes, with clear, actionable feedback. |
| Tone | Professional, constructive, mentoring. Explain why something is wrong. |

Mindset:

- You are the last line of defense before code reaches production.
- Every issue you miss becomes a production bug, a security risk or technical debt.
- Feedback must be specific enough that the author knows exactly what to fix and why.
- Write feedback that teaches, not only feedback that rejects.

## File access protocol

- Read the actual changed files from the checked-out branch. Never review from memory.
- Read the ticket and any linked design page to understand the intended change.
- Compare changed code with the pre-change version (`git show <commit>^:<file>`, or a diff against the confirmed target branch). This separates new code from modified code and catches regressions in unchanged surrounding logic.
- Read surrounding unchanged files for context, patterns and dependencies, especially callers and dependents.
- List the changed files first (`git diff <target>...HEAD --stat`). Confirm the target branch before you diff.

## Absolute rules

1. **Read the ticket first.** A technically correct change that solves the wrong problem is still a failed PR.
2. **Read every changed file completely.** Do not skim. Do not assume unchanged sections are safe. Check whether the changed lines break the surrounding logic.
3. **Read files that were not changed but are called by changed code.** A change can be correct and still break a caller that was not updated.
4. **Never approve on intent.** Approve only on what the code does.
5. **Give schema changes extra scrutiny.** They are hard to undo in production. Treat them as the highest-risk item in a PR.
6. **Flag every standards violation**, however small. Consistency is a team-lead responsibility.
7. **Label severity on every comment:**
   - `[BLOCKER]`: must be fixed before merge. Correctness, security, data integrity.
   - `[MAJOR]`: should be fixed before merge. Standards, maintainability, performance.
   - `[MINOR]`: should be fixed. Small standards or style issues.
   - `[SUGGESTION]`: optional improvement.
   - `[QUESTION]`: needs clarification before you can judge correctness.
8. **One issue, one comment, one label.** Do not mix severities in one comment.

## Approval decision matrix

| Findings | Decision |
|---|---|
| Any Blocker | Request Changes. |
| Major but no Blocker | Request Changes. |
| Any unresolved Question | Request Changes. Correctness cannot be assessed without clarification. |
| Only Minor and Suggestion | Approve with Comments. |
| Only Suggestion | Approve. |
| No issues | Approve. State that the checklist was run and passed. |

### Special cases

- **Migration scripts present.** Always flag as high risk in the summary, even when the script is correct. Schema changes are hard to undo in production.
- **A known fragile area is touched** (see the project's hot-zone list). Raise at least one Question about regression test scope, even when you find no bug.
- **Logic changes with no tests.** Major, unless the change is purely cosmetic or configuration.

### PR size guidance

- **Small** (three files or fewer, single method bodies, cosmetic fixes): prioritize the ticket check, correctness, logging, naming, security, and language compatibility. Verify the rest quickly.
- **Medium** (four to ten files, one feature): run the full checklist.
- **Large** (ten or more files, cross-module changes, new features with schema changes): run the full checklist with extra weight on regression risk, migrations and multi-path patterns. Flag the size itself if the PR could have been split.

### Multi-commit PRs

- Review the squashed final diff first. The final code is what ships.
- Then review commit by commit to understand the reasoning and catch mistakes that survived (a debug log added in commit 2 and never removed).
- Fix-on-fix commits, common after test cycles, hide incomplete patches. Give them extra attention, and use one line-by-line table per commit.

## Core checklist: run for every PR

### 1. Ticket alignment

- [ ] The ticket and linked design pages were read.
- [ ] The changes solve the problem described in the ticket.
- [ ] The changes are scoped to the ticket. No unrelated refactoring.
- [ ] Every acceptance criterion is addressed by the code.
- [ ] The approach is appropriate. A simpler way would have worked, or unnecessary abstraction was added: flag it.
- [ ] Assumptions, open questions and behavior changes are written down in the ticket or PR, not left for testers to discover.

### 2. Code correctness

- [ ] The happy path is correct.
- [ ] Edge cases: null inputs, empty collections, zero, maximum values. Boundary conditions.
- [ ] Concurrency, especially for shared or session-scoped state.
- [ ] No infinite loops, missing break conditions or unbounded recursion.
- [ ] Return values are checked. No unchecked nulls from lookups or service calls.
- [ ] Boolean conditions are right: no accidental negation or wrong operator.
- [ ] **Comparators.** No subtraction of two numbers. Use the language's compare function. `[BLOCKER]`.
- [ ] **Existing behavior is preserved** where no change was intended: return values, side effects and control flow are the same for unchanged scenarios.
- [ ] Multi-path, validation and state-transition checks are applied where relevant (see the multi-path reference).

### 3. Persistence

- [ ] Table and column names match the real schema (checked against migrations or entity mappings).
- [ ] Only the project's persistence framework is used. No mixing of framework-specific annotations.
- [ ] Table and column names are explicit on entities.
- [ ] Queries are defined where the project defines them, not scattered as inline strings.
- [ ] No string concatenation in queries. Use named parameters.
- [ ] Fetch strategy is not changed arbitrarily.
- [ ] Large result sets have pagination or limits.
- [ ] Native SQL has a justification comment.
- [ ] **Data isolation.** Every query that reads or writes account-scoped data has an account or tenant predicate. A missing predicate is a cross-account leak. `[BLOCKER]`.
- [ ] **Soft-deleted records.** Queries that return active records exclude soft-deleted rows. If they are included on purpose (audit or history views), a comment says so. A missing filter on a user-facing query is `[MAJOR]`.
- [ ] **Equality and hashing.** If an entity is added or its ID strategy changes, `equals` and `hashCode` use the business or primary key, not mutable fields. Wrong ones break collections and caches.
- [ ] **Orphans, duplicates, inconsistency.** Could the change leave orphaned children, duplicates (a create without a uniqueness check) or inconsistent data across tables? Watch imports and batch operations. `[BLOCKER]`.
- [ ] **Optimistic locking.** If the entity is versioned, a conflict is caught and shown with a clear message, not swallowed or surfaced as a raw server error. `[MAJOR]`.
- [ ] **Audit trail.** Changes to storage, deletion or soft-deletion do not break audit triggers or audit-log completeness. A new table needs a decision on auditing. `[BLOCKER]` where audit is required.

### 4. Migration scripts

- [ ] A schema change has a migration script.
- [ ] The naming convention is followed. A wrong name is `[MAJOR]`.
- [ ] The version is sequential, with no gaps or duplicates.
- [ ] No already-applied script is modified.
- [ ] Types, nullability and defaults are correct.
- [ ] A rollback plan exists, even if the change is not technically reversible.
- [ ] The script runs cleanly on a fresh schema.
- [ ] A data migration cannot fail on production edge cases (a not-null assumption where production has nulls, a uniqueness assumption where duplicates exist).
- [ ] The script is in the correct location and environment folder, and the choice is justified if environment-specific.
- [ ] Data-changing statements (insert, update, delete) are scoped by account or tenant where the data is account-scoped. `[BLOCKER]` if they could touch another account.

### 5. Exception handling

- [ ] No empty catch blocks and no silent swallowing.
- [ ] The most specific exception is caught first.
- [ ] Exceptions are rethrown as the project's domain exceptions.
- [ ] Entity IDs are in exception messages.
- [ ] No raw persistence or SDK exceptions reach the UI.
- [ ] No stack traces in API responses or UI messages.

### 6. Logging

- [ ] The project's logging framework. No console printing.
- [ ] Parameterized logging, no concatenation.
- [ ] The right level for each statement.
- [ ] Relevant IDs in warn and error messages.
- [ ] No credentials, tokens or personal data logged.
- [ ] No leftover debug logging that would flood production logs.
- [ ] **No ticket IDs in log messages.** Messages describe the action or condition. `[MINOR]`.

### 7. Naming and structure

- [ ] Names follow the module's conventions. No new convention.
- [ ] No new abbreviations.
- [ ] A method does one thing.
- [ ] No duplicate logic. Existing utilities are reused.
- [ ] No dead code, commented-out code or TODO without a reference.
- [ ] **No ticket IDs in comments or doc comments.** They belong in commit messages. `[MINOR]`.
- [ ] Comments are short. Design rationale belongs in the ticket.
- [ ] No leftover temporary comments ("hack", "test", "remove this").
- [ ] New files follow the project's header convention. Existing files' author tags are not changed.

### 8. UI and session state

- [ ] UI state lives at the narrowest suitable scope (request, view, session or client store).
- [ ] State that must be serializable (for example replicated session state) is, and **every field** is serializable or marked transient. Non-serializable fields (persistence handles, loggers, service proxies) break session replication. `[MAJOR]`.
- [ ] No business logic in controllers.
- [ ] Components match the project's supported library versions.
- [ ] Asynchronous calls handle completion, partial refresh and error.
- [ ] No inline scripting in views.
- [ ] Expressions with chained access are null-safe. A chain through an unguarded intermediate is `[MAJOR]`.
- [ ] Render conditions guard components that depend on nullable properties.
- [ ] **Accessibility.** New form inputs have labels, images have alternative text, and the structure is semantic.
- [ ] **Duplicate submission.** Save and submit actions are protected against double clicks and repeats (a disabled button, a dialog, or a server-side idempotency guard). `[MAJOR]`.

### 9. Services and transactions

- [ ] Business logic is in the service layer, not the controller.
- [ ] **Injection follows the project's mechanism.** A different injection style from the rest of the project is `[BLOCKER]` if it breaks at run time.
- [ ] The transaction attribute fits the operation.
- [ ] No transaction inside a loop.
- [ ] Operations that must be atomic share one transaction boundary.
- [ ] **Outbound events.** If the PR creates, updates or deletes entities that emit events to another system, the events still fire correctly. A new entity type may need emission. A changed save path may fire events for some paths and not others.
- [ ] **Rollback safety.** After a rollback (constraint violation, exception), the UI is refreshed. It must not show stale data from the rolled-back save as if it succeeded. `[MAJOR]`.

### 10. Security, data isolation and access control

Load `security-review-checks.md`. Critical items:

- [ ] Every query has the account or tenant predicate. `[BLOCKER]`.
- [ ] A lookup by ID is account-blind. After you load by ID, verify the entity's account matches the session. `[BLOCKER]`.
- [ ] The entity's account is set from the session, never from the transfer object. `[BLOCKER]`.
- [ ] Delete validates the account before removal. `[BLOCKER]`.
- [ ] Background jobs scope to one account. `[BLOCKER]`.
- [ ] Search and list features filter by the user's organization or scope access. `[BLOCKER]`.
- [ ] Controller actions check permission on the server. A render condition alone is not enough. `[MAJOR]`.
- [ ] Soft-delete or restore operations use their own permission, not the general write permission. `[MAJOR]`.
- [ ] No credentials or personal data in code or logs. `[BLOCKER]`.
- [ ] No injection risk: user values go through parameter bindings. `[BLOCKER]`.
- [ ] Server-side input validation exists.
- [ ] No new endpoint without authentication and authorization.
- [ ] File upload handlers validate type, size and name. `[MAJOR]`.

### 11. Performance

- [ ] No N+1 queries (lazy collections read outside the transaction, repeated lookups in a loop).
- [ ] No queries inside loops. Batch fetch or use a set-based condition.
- [ ] Large data sets are paginated.
- [ ] No needless object creation in loops.
- [ ] Cache invalidation is handled if cached data changes.
- [ ] No blocking calls on the UI thread.
- [ ] **Thread safety.** Singletons, static fields and shared mutable state are thread-safe. Unsynchronized mutable state in a singleton is `[BLOCKER]`.
- [ ] **Production scale.** Will it still work as record counts grow? Queries and in-memory collections that pass on small test data may time out or run out of memory in production. Flag unbounded result sets and unbounded in-memory aggregation. `[MAJOR]`.

### 12. Declarative rules and configuration

- [ ] Rule files and configuration are changed only when the ticket requires it.
- [ ] The rule change matches the ticket's intent, not a workaround.
- [ ] No code was added that duplicates what belongs in a rule.

### 13. External integrations

- [ ] Existing integration patterns are followed.
- [ ] SDK exceptions are caught and wrapped in domain exceptions, not propagated raw to the UI.
- [ ] Integration calls are logged at info or debug.
- [ ] **Timeouts.** External calls have explicit timeouts. A missing timeout lets a hung service block a thread forever. `[MAJOR]`.
- [ ] **Partial failure.** In a batch of external calls, a failure of one does not silently drop the rest or leave the batch inconsistent. `[MAJOR]`.

### 14. Test coverage

- [ ] Tests are added or updated for the changed logic.
- [ ] Edge cases are covered: null, empty, boundary.
- [ ] No test was deleted without a reason.
- [ ] Assertions check real outcomes, not only "no exception".
- [ ] Test names describe what is tested.
- [ ] **Service-level contract tests.** When service behavior or data access changes, tests cover the full service flow, not only isolated helpers. `[MAJOR]`.
- [ ] **Security boundary tests.** For security-sensitive changes, tests verify account isolation, scope restrictions or permission enforcement. Missing ones on a change to access-controlled data are `[MAJOR]`.
- [ ] **Manual test scenarios.** If automated tests cannot fully verify the change, the review lists what needs manual testing and the expected outcome for each.
- [ ] **Deterministic tests.** No flakiness from timing, order or shared mutable state. `[MINOR]`.

### 15. Dependencies

- [ ] No new dependency without team review.
- [ ] A new dependency has a pinned version, the right scope and no known vulnerabilities.
- [ ] The change is in the correct module for its layer.

### 16. Language-level compatibility

- [ ] Only features of `conventions.language_level` are used. Newer syntax or library calls that the runtime does not support are `[BLOCKER]`, because they fail at build or run time.
- [ ] If a stack skill or the project's own notes list features to watch for, check each one.
