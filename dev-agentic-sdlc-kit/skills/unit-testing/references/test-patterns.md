# Unit-Test Patterns

Framework-specific details (test runner, mocking library, annotations) live in the project's existing tests, or in a stack skill if the profile names one. These patterns apply to any stack.

## Services

Replace the service's dependencies and its storage access with fakes. Verify business outcomes and important persistence interactions. Do not rebuild the persistence framework's internals inside the test.

## Data conversion

Test both directions separately:

```text
Transfer object → entity: save behavior and clearing of optional fields
Entity → transfer object: load and display behavior
```

For each optional reference or lookup field, test both branches. A null input must clear the stored value when that is the required behavior. A missing null branch leaves stale data.

## Validation and parallel paths

Test the boundaries of any changed limit: N-1, N, N+1, null and empty, where they apply.

When the UI save, an import and a correction flow must enforce the same rule, assert the same validation result or outcome where practical. If you cannot, record the separate path for developer testing.

Test that errors accumulate: run all validators on one input with several violations and assert that every expected error is in the final output.

## Include and exclude logic

Test the filter or de-duplication rule on its own: an item that should be excluded, an item that should be kept, and an item whose content overlaps but whose identity differs.

## Assertions

Prefer assertions that show the business result. Verify interactions with fakes only when the interaction is part of the contract, such as saving an entity or calling a required downstream service.

## Test data

- Build fixtures from synthetic values. Never copy real records.
- Keep each test independent. Do not rely on test order or shared mutable state.
- Fix the clock in tests that depend on time.
