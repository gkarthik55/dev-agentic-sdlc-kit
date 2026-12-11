---
name: dev-testing
description: Perform or document concise local developer testing after an implementation change. Use when asked to validate a change locally, record developer test results, check logs or UI behavior, work out the deploy action, or prepare QA handoff steps.
---

# Developer Testing

Perform or document the minimum local checks that show a change works in its intended workflow and did not break the most relevant existing behavior. This skill follows the test plan. It does not widen the scope without a concrete risk.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.run_locally` | How the developer starts the application. | Ask the user. |
| `capabilities.db_query_readonly` | Read-only checks of stored results. | Ask the user for the stored values, or note the check as pending. |
| `capabilities.log_search` | Where to read application logs. | Ask the user where logs live. |
| `diagnostics.logs` | Where each log lives, per environment. | Ask the user where logs live. |
| `policies.network_probing` | Whether you may run connectivity tests or port checks. | Treat as `forbidden`. |
| `environments` | Which environments you may name. | Ask the user. |
| `conventions.stacks` | Stack skills with environment-specific diagnostics, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Use the general diagnostics in this skill. |
| `conventions.deploy_actions` | How each kind of change is applied locally. | Use the generic levels in the diagnostics reference. |
| `policies.builds`, `policies.git`, `policies.db_write`, `policies.tracker_write` | What you may run, change or write. | Treat as `manual`, `read-only`, `forbidden`, `forbidden`. |
| `policies.sensitive_data` | Treatment of personal data in results. | Treat as `redact`. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Read the ticket, the implementation summary, the changed code, the unit-test status and the test plan first. Do not test from the ticket title.
- Database checks are read-only: `SELECT` or `EXPLAIN` only.
- Do not build, commit, push, deploy, change source code or write to the tracker unless the profile allows it. Ask the developer to do it and read the result.
- Never claim a test passed unless it was performed and the observed result matches the expected one.
- Do not put credentials or personal, customer or health data in results or QA notes. Use safe identifiers, counts or masked values.

## References

| Reference | Read when |
|---|---|
| `references/dev-test-checklist.md` | Always, before you perform or document developer testing. |
| `references/deploy-and-diagnostics.md` | When you pick the local update action, read logs, or investigate UI and runtime failures. |
| `references/runtime-diagnostics.md` | While you run test scenarios: pre-test setup, log monitoring, console and network inspection, and the troubleshooting table. |
| `references/qa-handoff-template.md` | Always, before you write QA notes. |

## Process

1. **Confirm what changed.** Read the changed files, the intended behavior, the test plan, the unit-test status and the known risks.
2. **State the local update action.** Choose from the deploy actions in the profile or the generic levels. If unsure, mark it as pending developer confirmation. A wrong action means the change is not loaded and the results mean nothing.
3. **Run the pre-test setup.** Apply the checks in the runtime-diagnostics reference: correct deploy, cleared browser cache, a clean session, migrations applied.
4. **Run the minimum planned scenarios.** Execute only the relevant happy path, negative or validation path, and regression path from `feature-test-plan`. Keep the application log and the browser console open while you do.
5. **Check the right evidence.** For a save or query change, check the visible result and, where needed, an approved read-only query. For a UI change, check the rendered state and the partial updates. For an error, read the logs and the browser diagnostics.
6. **Record each result.** Mark each scenario Pass, Fail, Pending, Not run or Blocked, with the observed result and the evidence.
7. **Prepare the QA handoff.** List the exact scenarios QA must repeat with their expected results, any special role, account, data, configuration or deploy need, and everything not tested locally.

## Minimum rule

For a normal feature or defect change, run or document only:

- One intended end-to-end workflow.
- One negative, validation, permission, empty-data or boundary workflow, when the change can affect it.
- One existing workflow at realistic regression risk.

Add another scenario only for a distinct changed entry point, account setting, user role, integration, import or data state.

## Stop conditions

Stop and ask the user when:

- You cannot tell which deploy action was applied.
- The local environment cannot run the scenario, or the only data available is real personal or customer data.
- A log error appears during a scenario, even if the UI reports success. Investigate it before you record a pass.
- A scenario needs a write to a shared database or environment.
- The test plan is missing and the expected behavior is unclear.

## Completion standard

Developer testing is complete when the local update action, the planned scenarios, the observed results, the diagnostic evidence, the untested gaps and the QA handoff steps are recorded. A blocked or untested scenario stays Pending or Not run. It is never reported as passed.
