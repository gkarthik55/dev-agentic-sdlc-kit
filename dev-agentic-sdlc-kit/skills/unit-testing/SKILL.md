---
name: unit-testing
description: Create or review automated unit tests for changed business logic. Use when asked to write unit tests, review test coverage, add regression tests, test a service or data conversion, or identify the minimum automated tests for a change.
---

# Unit Testing

Create focused automated tests for changed behavior. A unit test should prove the changed rule, its most important failure path and the most likely regression. Do not write tests to raise a count or a coverage percentage.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `conventions.stacks` | Stack skills with the test framework and patterns, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Use the test framework and style already in the repository. |
| `conventions.language_level` | The language version the tests must stay within. | Check the build file and say what you assumed. |
| `capabilities.test` | The command the developer runs. | Ask the user. |
| `policies.builds` | Whether you may run the test command. | Treat as `manual`. Do not run it. |
| `policies.git` | Source control access. | Treat as `read-only`. |
| `policies.sensitive_data` | Treatment of personal data in fixtures. | Treat as `redact`. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Use the test framework, libraries and style the repository already uses. Do not add a new framework or test dependency without approval.
- Read the changed method, its callers, the related tests and the test style before you propose or change a test.
- Do not create new repository files if the environment or the user forbids it. If a new test class is needed, state it as a required action and stop before you create it.
- Do not run builds or tests, commit, push or deploy unless the profile allows it. Never claim a test passed without execution evidence.
- Do not use credentials, personal data or production records in fixtures or test output.

## References

| Reference | Read when |
|---|---|
| `references/unit-test-template.md` | Always, before you create or review unit tests. |
| `references/minimum-unit-test-matrix.md` | Always. Choose the rows that match the changed code. |
| `references/test-patterns.md` | When you test services, data conversions, controllers, validation, persistence behavior or parallel paths. |

## Process

1. **Read the change and the existing tests.** Identify the changed method, its behavior, branches, dependencies and the current test style.
2. **Define the minimum tests.** Include only tests that prove the changed behavior, a meaningful invalid or boundary path, and preserved behavior that could regress.
3. **Fake only the outside boundaries.** Replace dependencies outside the unit: other services, storage access, the clock, integrations. Test the unit's own behavior. Do not test the fake.
4. **Name tests clearly.** Name the condition and the expected result, for example `shouldClearOptionalReferenceWhenInputValueIsNull`.
5. **Assert observable outcomes.** Assert a returned value, entity state, validation result, exception, interaction or side effect that proves the behavior. A not-null check or "no exception" is never the only assertion for business logic.
6. **Cover the changed branches.** Add a test for each meaningful new condition, especially null clearing, validation, state transitions, permissions, account isolation and error paths.
7. **Check parallel paths.** When two paths should give the same result, add a consistency test, or state the untested path as a risk.
8. **Report execution status truthfully.** State which tests you added or reviewed and whether each was executed, pending or not run.

## Minimum rule

For a changed business method, the minimum set is:

- One valid or happy-path test.
- One invalid, null, empty, boundary or error-path test, when it applies.
- One regression test for existing behavior that the changed condition could affect.

Add more only for distinct branches, data states, callers or rules. Do not repeat the same assertion with equivalent inputs.

## Stop conditions

Stop and ask the user when:

- You cannot read the changed code or the existing tests.
- A new test file or test dependency is needed and creating it is not permitted.
- The expected behavior is unclear, so you could only assert what the code does today.
- The only way to test the change is against real or production data.
- You cannot tell whether a test ran. Do not report it as passed.

## Completion standard

Unit-test work is complete when each changed rule has meaningful assertions, the important failure behavior is covered, the regression risk is addressed, the test limitations are explicit and the execution status is truthful.
