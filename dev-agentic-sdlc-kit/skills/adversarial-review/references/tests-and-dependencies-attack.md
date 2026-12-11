# Test Coverage and Hidden Dependency Attack

## Phase 9: Test coverage attack

Do not accept existing tests as proof of correctness. Tests that pass against a broken implementation are worse than no tests, because they create false confidence.

### Test gap analysis

For every changed method, answer each question. A "no" is a test gap.

| Question |
|---|
| Is the happy path tested with realistic inputs? |
| Is the method tested with null for every nullable parameter? |
| Is it tested with empty collections and empty strings? |
| Is it tested at boundary values (at the limit, one above, one below)? |
| Is it tested with invalid input that should be rejected? |
| Is the error or exception path tested? |
| Is it tested with data in an unexpected state (soft-deleted, closed, failed)? |
| Is account isolation tested (the query returns only the right account's data)? |
| Is scope access tested (the query returns only the accessible scope's data)? |
| Is permission enforcement tested (an unauthorized user is rejected)? |
| If two paths should give the same output, is consistency tested? |
| Could a test pass even if the implementation is subtly wrong? |

### False-positive tests

A test that always passes is not a test. Look for:

- Tests that assert only "no exception".
- Tests that fake so much that no real logic runs.
- Tests that assert on a faked return value, so they test the fake and not the code.
- Tests that are skipped or disabled without a reference.
- Tests that set up data but never assert the post-condition.

### Recommended test scenario format

For every gap, give a concrete scenario:

```text
TEST GAP: [title]
Scenario: [what to test]
Input: [specific values, states and conditions]
Steps: [1. call X with Y, 2. verify Z]
Expected outcome: [a specific assertion: return value, stored state, exception type]
Why it matters: [what breaks if this is not tested]
```

## Phase 10: Cross-requirement and hidden dependency analysis

Look beyond the current ticket. Defects often come from interactions between changes that are each correct.

### Related tickets

- [ ] Search for tickets that mention the same feature area, classes or tables.
- [ ] Look for open or in-progress tickets that change the same code. Could this PR conflict with an in-flight change?
- [ ] Look for recently closed tickets in the same area. Was a related fix merged that this PR could break, or be broken by?
- [ ] Look for known technical debt or "fix later" items in the area.

### Hidden contracts

| Contract | What to check |
|---|---|
| UI and back end | Does the view expect a specific return type, list order or null behavior from the backing bean? Does the change alter it? |
| Service and conversion | Does the service expect the conversion class to handle nulls, set defaults or fill audit fields? Does the change alter that? |
| Code and database | Does the code assume a column is not null, has a default or is unique? Is that enforced by the schema? |
| Code and configuration | Does the code assume an account setting, lookup entry or feature flag exists? What if it does not? |
| Code and integration | Does the code assume events arrive exactly once, in order, within a timeout? |
| Module and module | Does a change in one module break a consumer in another? |

### Deployment and migration dependencies

- [ ] Must the migration run before or after the code is deployed?
- [ ] Does the change need a configuration update (an account setting, a lookup entry) before it works?
- [ ] Does it need a cache clear or a restart?
- [ ] Could deploying one service (web) before another (background workers) cause inconsistent behavior during the rollout?
