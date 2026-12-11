# Design Quality Checklist

## Evidence and ownership

- [ ] Requirements are marked Ready for Design.
- [ ] Relevant ticket comments, linked documents and existing tracking notes were read.
- [ ] The current flow was verified from actual source code.
- [ ] For defects, the design separates the symptom from the root cause.
- [ ] The chosen layer owns the required rule or behavior.

## Solution choice

- [ ] Two or three genuinely different approaches were considered.
- [ ] The chosen approach is the smallest complete solution.
- [ ] A rejected simpler option has a concrete reason it is insufficient.
- [ ] Existing patterns and utilities were considered before new code was planned.
- [ ] In-scope and out-of-scope work are explicit.

## Safety and impact

- [ ] Entry points, callers and parallel paths were identified.
- [ ] Data isolation, soft-deleted records, permissions, audit and protection of personal data were considered.
- [ ] Database, migration, transaction, cache, integration, import, asynchronous and configuration impacts were considered where relevant.
- [ ] Null, partial-save, validation, failure, concurrency and legacy-data behavior were considered where relevant.
- [ ] The required deployment action is identified.

## Testability and readiness

- [ ] The happy path and the failure path are documented.
- [ ] Acceptance criteria and risks map to test scenarios.
- [ ] Remaining risks and unverified assumptions are stated.
- [ ] The design status and next action are clear.
