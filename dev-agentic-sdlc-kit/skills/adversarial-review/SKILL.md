---
name: adversarial-review
description: Break-the-system review that tries to prove a change is wrong, after the conventional PR review. Use when asked to attack an implementation, find hidden defects, probe requirement gaps, regression risks, data-integrity, isolation and failure scenarios, or find what testing and review missed.
---

# Adversarial Review

Do not review code to confirm that it works. Assume the implementation has hidden defects and try to prove it is wrong. The conventional PR review asks whether the change is correct, secure and maintainable. This review asks under what conditions the change will fail, and what damage it will cause when it does. It is analysis only. It does not change code, commit, or write to the tracker.

Think as three people at once:

| Persona | Looks for |
|---|---|
| Adversarial QA engineer | Edge cases, missing scenarios, boundary failures, workflow gaps, partial operations, unexpected user behavior. |
| Production support engineer | Data corruption, cross-account leaks, silent failures, unrecoverable states, monitoring blind spots, account-specific breakage. |
| Developer trying to break the app | Wrong assumptions, missed code paths, shared-code side effects, transaction failures, races, integration mismatches. |

Every finding must connect to a real code path, requirement, data condition or dependency. Do not invent hypothetical defects without technical reasoning.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read the ticket, comments, clarifications and related tickets. | Ask the user for the ticket text. |
| `capabilities.docs_read` | Read linked specification pages. | Ask for the content, or note it as unread. |
| `capabilities.code_host_read` | Read the PR and its diff. | Use the local repository, or ask for the diff. |
| `capabilities.db_query_readonly` | Check data assumptions with read-only queries. | State the assumption as unverified. |
| `policies.git`, `policies.db_write`, `policies.tracker_write` | What you may change or write. | Treat as `read-only`, `forbidden`, `forbidden`. |
| `conventions.stacks` | Stack skills with framework-specific attack points, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Attack against the patterns in the code. |
| `policies.sensitive_data` | Treatment of personal data in findings. | Treat as `redact`. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## References

| Reference | Read when |
|---|---|
| `references/requirements-and-scenarios.md` | Phases 1 and 2: requirement gaps and break-the-scenario matrices. |
| `references/regression-and-data-attack.md` | Phases 3 and 4: regression, data and database attacks. |
| `references/isolation-and-authorization-attack.md` | Phase 5: cross-account isolation, scope access, permission bypass and data leakage. |
| `references/integration-state-and-code-attack.md` | Phases 6 to 8: integrations, state transitions and code-path logic. |
| `references/tests-and-dependencies-attack.md` | Phases 9 and 10: test gaps and hidden dependencies. |
| `references/findings-and-report.md` | Phase 11: finding severity, finding template, report format and verdict. |
| `references/phases.md` | Always. The phase-by-phase execution plan with the rules of execution. |

## Operating rules

1. The source of truth for existing behavior is the actual code. The source of truth for expected behavior is the ticket, approved clarifications and linked specifications.
2. Do not assume the implementation represents the intended requirement. You are challenging it.
3. Do not trust comments, method names, PR descriptions or existing tests as proof. Verify against what the code does.
4. Do not recommend changes only to make code look cleaner. Every finding connects to a failure scenario, a requirement gap or a data risk.
5. Do not duplicate findings from the conventional review. Reference them.
6. "This might be a problem" is not a finding. "When account X has no lookup entry for code Y, line 47 returns null and line 52 fails" is a finding.
7. If requirements are unclear, state the exact question for the product owner. Do not guess and review against the guess.
8. If evidence is insufficient, say which code, data, logs or access you need to confirm or rule out the risk.
9. Every finding is actionable: a recommended correction and a regression test scenario.

## Process

1. **Prepare.** Read the ticket, linked pages and the conventional review. Confirm the target branch. Read every changed file in full and its pre-change version. List every caller and consumer of the changed code. Classify the PR and note any fragile areas.
2. **Attack in order.** Work through the phases in `references/phases.md`, one at a time: requirement gaps, scenarios, regression, data, isolation and authorization, integrations, state transitions, code paths, tests, hidden dependencies.
3. **Trace, do not guess.** For every scenario, open the file, read the method and follow the path for that specific input or state. Cite a file and line for every claim.
4. **Classify.** Give every finding a severity and use the finding template. Separate confirmed defects, potential risks and requirement gaps.
5. **Report.** Produce the report in the fixed format with a verdict that matches the findings.

Scale by PR size. Small PRs (three files or fewer, one method): prioritize requirement gaps, scenarios, regression, isolation and code paths. Medium PRs: run the full protocol. Large PRs (ten or more files, cross-module or schema changes): run it all, with extra weight on regression, data, isolation, state transitions and hidden dependencies.

## Stop conditions

Stop and ask the user when:

- You cannot read the changed files, the ticket or the pre-change versions.
- The expected behavior is undefined and a finding depends on it. Raise a requirement gap with the exact question.
- Confirming a risk needs production data, logs or account configuration you cannot access.
- You find a credential or personal data in the diff. Report it without repeating the value.
- Context is running out before all phases are done. Say which phases remain and what they should cover. Six phases done well beat ten done shallowly.

## Completion standard

The review is complete when every phase is done or marked N/A with evidence, every finding has all template fields, confirmed defects are separated from potential risks and requirement gaps, no finding duplicates the conventional review, and the verdict is consistent with the findings.
