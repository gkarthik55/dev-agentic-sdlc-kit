# Implementation Checklist

Apply during every code change. Framework-specific items live in the stack skill named by the profile (`conventions.stacks`), if there is one. Read it too.

## Code correctness

- [ ] The logic is correct for the happy path.
- [ ] Edge cases are handled: null inputs, empty collections, zero, maximum values.
- [ ] Boundary conditions are checked.
- [ ] Return values are checked. No unchecked nulls from lookups or service calls.
- [ ] Boolean conditions are verified: no accidental negation or wrong operator.
- [ ] Concurrency is considered, especially for session-level or view-level state:
  - After a storage write, in-memory state is refreshed from storage before the next UI action reads it.
  - If the entity is versioned, handle an optimistic-lock conflict gracefully: tell the user, reload, retry. Do not swallow it.
  - If the same action can fire twice (double click, double submit), the result is safe and idempotent.
- [ ] No infinite loops or missing break conditions.

## Null handling

- [ ] Required parameters of public service and repository methods are checked at the top, with the project's argument-check helper if there is one.
- [ ] Methods that can return null are marked with the language's nullable convention. Callers check before use.
- [ ] Optional parameters are guarded with an early return at the top. No nested null checks.
- [ ] In the conversion from transfer object to entity, every optional reference field handles both branches: null clears the field, non-null sets it. A missing null branch leaves stale data.
- [ ] Collections are checked for emptiness with the project's collection helper before iteration.
- [ ] Strings are checked with the project's blank-check helper, not hand-written null and empty tests.
- [ ] The result of every lookup by ID is null-checked before use.
- [ ] Nested object chains are guarded inline. Never chain without a null check.
- [ ] An unexpected null on a path that should always succeed is logged at error level with the entity type and ID. It is never swallowed.
- [ ] "Find one" repository methods return an optional type, not raw null, where the language supports it.

## Logging

- [ ] The project's logging framework is used. No console printing.
- [ ] Log statements are parameterized. No string concatenation.
- [ ] The level fits: debug for diagnostics, info for lifecycle events, warn for recoverable issues, error for failures.
- [ ] Temporary entry, exit and branch logging is added while you work and **removed before merge**.
- [ ] Relevant identifiers (record, user, account) appear in warn and error messages.
- [ ] No personal data, credentials or tokens appear in any log statement.

## Language standards

- [ ] Only language features available at `conventions.language_level` are used.
- [ ] No raw types. Generics are typed correctly.
- [ ] Comparators use the language's compare function. Never subtract two numbers: it overflows at the extremes.
- [ ] The project's helper libraries are used where they exist.
- [ ] No magic numbers or strings. Constants are named.

## Persistence

- [ ] Schema objects are referenced from the correct migration location only.
- [ ] No string concatenation in queries. Use named parameters.
- [ ] Queries are defined where the project defines them (on the entity or in mapping files), not as inline strings in service code.
- [ ] Fetch strategy is not changed without a reason.
- [ ] No N+1 queries. No queries inside loops.
- [ ] Use a lookup that returns nothing when existence is uncertain. Use a lazy reference only for a key that is guaranteed to exist.
- [ ] If you refresh an entity from storage, do it before you modify it, or after an explicit flush. Refreshing with pending changes silently discards them.
- [ ] Large result sets have pagination or a limit.
- [ ] **Data isolation.** Every query that returns data scoped to an account or tenant filters by it. A missing filter is a cross-account data leak.
- [ ] **Soft-deleted records.** Soft-deleted rows still exist. Queries that show data to users exclude them unless the feature needs them. Queries that check existence (duplicates, key validation) decide explicitly whether soft-deleted rows count.
- [ ] **Identifier sequences.** If you add a sequence-backed ID, the allocation size in the mapping matches the database sequence's increment. A mismatch causes duplicate-key errors.

## Schema migrations

A migration is needed for any change to the schema: new tables, columns, types, nullability, defaults, indexes, constraints, triggers, and data migrations. Code-only changes do not need one.

- [ ] The change has a migration script in the project's migration location.
- [ ] The script is in the correct environment folder, with a justification if it is environment-specific.
- [ ] The naming convention is followed and the version is sequential, with no gaps or duplicates.
- [ ] No already-applied script is modified.
- [ ] Types, nullability and defaults are correct.
- [ ] A rollback plan is written, even if the change is not technically reversible.
- [ ] The script runs cleanly on a fresh schema.

Backward compatibility with existing data:

- [ ] Adding a not-null column: supply a default, or migrate existing rows first. A bare not-null fails on populated tables.
- [ ] Changing a column type: confirm no existing value is truncated or fails to convert.
- [ ] Making a column not-null: confirm no existing row holds null, or fill them first.
- [ ] Dropping a column: confirm no code, query or view still uses it.
- [ ] Adding an index on a very large table: consider a non-blocking build.
- [ ] Objects created outside the repository's migrations (for example triggers added directly to a database) can make a fresh-schema run fail. Document the dependency.

## Exception handling

- [ ] No empty catch blocks and no silent swallowing.
- [ ] The most specific exception is caught first.
- [ ] Exceptions are rethrown as the project's domain exceptions.
- [ ] Entity IDs are in exception messages.
- [ ] No raw persistence or SDK exceptions reach the UI.

## UI and session state

- [ ] UI state lives at the narrowest suitable scope (request, view, session or client store).
- [ ] State that must be serializable (for example replicated session state) is.
- [ ] No business logic in the controller. It belongs in the service layer.
- [ ] Components and libraries match the project's supported versions.
- [ ] Asynchronous UI calls handle completion, partial refresh and error cases.
- [ ] No inline scripting in view templates.
- [ ] Expressions that chain through nullable values are null-safe.
- [ ] Render conditions guard components that depend on nullable properties.

## Transactions

- [ ] Business logic is in the transactional service layer.
- [ ] The transaction attribute fits the operation.
- [ ] No transaction is started inside a loop.
- [ ] Operations that must be atomic share one transaction boundary.
- [ ] A call into a method that starts a new transaction has a separate transaction. A failure in it does not roll back the caller's changes. Document it.
- [ ] A background method's exceptions are not visible to the caller. If it can fail, make sure a log or notification reports the failure.

## Security

- [ ] No credentials, tokens or personal data are hardcoded or logged.
- [ ] No injection risk. Use parameterized queries.
- [ ] Authorization checks are present on new methods that restrict access.
- [ ] Server-side validation exists for all user input. UI-side validation is not enough.
- [ ] No cross-account access: every path filters by the account or tenant.
- [ ] File upload and download endpoints check the user's access to the resource.
- [ ] No stack traces, internal paths or SQL appear in error messages shown to users.

## Performance

- [ ] No N+1 queries and no queries in loops.
- [ ] No needless object creation in loops.
- [ ] Cache invalidation is handled if cached data changes.
- [ ] No blocking calls on the UI thread.

## External integrations

If the change touches entities that publish or receive events to or from another system:

- [ ] Check whether the save fires an outbound event. A change in what is saved also changes what is published.
- [ ] If you add a field, check that the event includes or excludes it on purpose.
- [ ] If you change save logic, check the event still fires after a successful save, not before.
- [ ] If the fix makes a save fail where it used to succeed, the event that used to be published will no longer be. Downstream systems that relied on it are affected.
- [ ] For inbound events: if you change how inbound data is mapped or validated, check the handler still accepts the other system's payload format.

## Naming, structure and documentation

- [ ] Names follow the module's conventions. No new convention is introduced.
- [ ] No abbreviations unless the code base already uses them.
- [ ] A method does one thing.
- [ ] Existing utilities are reused. No duplicate logic.
- [ ] No dead code, commented-out code or TODO without a reference.
- [ ] New files follow the project's file header convention. Existing files' author tags are left alone.
- [ ] No ticket IDs in comments or doc comments. They belong in commit messages.
- [ ] Doc comments on public methods describe the contract (purpose, parameters, return value), not the ticket that introduced them.

## Multi-path consistency

For features with parallel code paths:

- [ ] Every path that should produce equivalent output is identified.
- [ ] All of them run the same validators with the same limits.
- [ ] All of them produce error messages in the same format.
- [ ] Where two paths differ, a concrete reason exists and is written down.

## Test coverage

See the implementation principles in the `engineering-principles` skill (items 14 to 17), and the `unit-testing` skill.

- [ ] Unit tests are added or updated for all changed logic.
- [ ] Size and length limits have tests at N, N-1, N+1, null and empty.
- [ ] Edge cases: null input, empty collection, maximum and minimum values.
- [ ] Negative tests: invalid input, missing required fields, unauthorized access, constraint violations. They return meaningful errors, not silent success.
- [ ] If the change involves queries, a test shows results are limited to the correct account.
- [ ] No test is deleted without a reason.
- [ ] Assertions check real outcomes, not only "no exception".
- [ ] Test names describe what is tested.
- [ ] Parallel paths have a cross-path consistency test.
- [ ] A change to authorization has tests for both allowed and denied.
