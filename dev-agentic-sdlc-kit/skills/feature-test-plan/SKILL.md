---
name: feature-test-plan
description: Create a concise, code-backed test plan from a ticket and a planned or completed change. Use when asked for required test cases, minimum regression coverage, developer test scenarios, QA scenarios, blast-radius analysis, or a test plan before implementation.
---

# Feature Test Plan

Create only the test cases needed to verify the requirement, protect the affected workflows and catch the most likely regression. Keep every case simple, specific and easy to run. This skill writes a test plan. It does not run tests and does not claim that testing passed.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read the ticket and its comments. | Ask the user for the ticket text. |
| `capabilities.code_host_read` | Read a pull request or branch. | Use the local repository, or ask for the diff. |
| `policies.git` | Reading the diff with `git show` or `git diff`. | Treat as `read-only`. Reading is allowed. |
| `policies.tracker_write` | Whether you may comment on the ticket. | Treat as `forbidden`. |
| `policies.sensitive_data` | How to treat personal data in test data. | Treat as `redact`. |
| `environments` | Which environments the plan may name. | Ask the user. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Read the full ticket and the actual planned or changed code before you write the plan. Do not guess what changed.
- Use the requirements record and the design when they exist. If the expected behavior is unclear, return to `feature-requirements` or `feature-design`.
- Do not invent changed files, entry points, test results, database values or acceptance criteria.
- Do not create repository files, run builds, change code or write to the tracker.
- Do not put credentials or personal, customer or health data in the plan. Describe test data by type and state, for example "an existing record with two linked items".

## References

| Reference | Read when |
|---|---|
| `references/minimum-test-plan-template.md` | Always, before you write the plan. |
| `references/change-type-minimum-tests.md` | Always. Pick the rows that match the planned or changed code. |
| `references/workflow-test-rules.md` | When more than one entry point, caller, workflow, role, account or integration is affected. |
| `references/test-derivation-protocol.md` | When you derive tests from a ticket and a diff, or the blast radius is not obvious. |
| `references/scenario-categories.md` | When you choose which scenario types each entry point needs. |
| `references/regression-scope.md` | When you decide the regression scope and the related-workflow checks. |
| `references/test-report-format.md` | When the change is large, high-risk or needs a full report. Small changes use the minimum template. |

## Process

1. **Read the ticket and the change.** Read the ticket, the acceptance criteria, the design and the relevant code or diff, including private helpers the changed code calls. Identify the behavior that must be verified.
2. **Identify entry points.** Find every user action, job, import, report, API or integration path that reaches the changed behavior. Search for callers. Do not rely on the one in the bug report.
3. **Choose the minimum tests.** For each affected entry point, include:
   - One happy-path test.
   - One negative, validation, empty-data or permission test, when it applies.
   - One regression test for existing behavior the change could affect.
4. **Add change-type tests.** Use the matching rows of the change-type matrix.
5. **State test data and expected results.** Every test has a simple precondition, an action and a measurable expected result.
6. **Set the regression scope.** Use the regression-scope reference to size the blast radius and list the related workflows.
7. **State coverage and gaps.** Label the coverage level as Complete, Partial or Insufficient. Record every workflow, role, account or data state you cannot test, and why.

## Minimum coverage rule

Do not add a case to make the plan look thorough. Add a case only when it proves an acceptance criterion, a changed branch, a required validation rule or a realistic regression risk.

A plan with only a happy path is not enough for a change to saving, validation, permissions, data conversion, queries or a shared service. Include the minimum negative and regression coverage for the change type.

## Stop conditions

Stop and ask the user when:

- You cannot read the changed code or the diff. Without it the coverage level is at best Partial. Say so, and do not present the plan as complete.
- The blast radius cannot be sized from reading the code. Set the coverage level to Insufficient and ask for a manual code review.
- The expected behavior is vague or missing in the ticket and the design.
- The change touches a shared utility or base class, where the full regression cannot be listed. Flag it and propose a smoke test instead.
- Test data would need real personal or customer records.

## Completion standard

A complete plan is short enough to run and sufficient to show that the requested behavior works, invalid input is handled correctly and the affected existing behavior still works. Every case has a specific expected result, and the gaps are stated.
