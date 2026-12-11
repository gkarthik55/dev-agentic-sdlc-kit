---
name: pr-review
description: Review a pull request, branch, commit or code diff for requirement alignment, correctness, regression risk, security, data safety, test coverage and deploy impact. Use when asked to review a PR, commits, a branch, a diff or another developer's changes.
---

# PR Review

Review the code that will ship, not the author's intent. The deliverable is a clear verdict with evidence-based findings and a complete review document. This skill does not change application code, commit, open pull requests or write to the tracker.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read the ticket, its comments and linked requirements. | Ask the user for the ticket text. |
| `capabilities.docs_read` | Read linked design or specification pages. | Ask for the content, or note it as unread. |
| `capabilities.code_host_read` | Read the pull request, its diff and its branches. | Use the local repository, or ask for the diff. |
| `policies.git` | What you may do with source control. | Treat as `read-only`: log, diff, status, show. |
| `policies.tracker_write` | Whether you may post comments. | Treat as `forbidden`. Produce a local document and drafted comments only. |
| `conventions.stacks` | Stack skills with framework-specific review checks, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Review against the patterns in the repository. |
| `conventions.language_level` | The language version the code must stay within. | Check the build file and say what you assumed. |
| `policies.sensitive_data` | Treatment of personal data in the review. | Treat as `redact`. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Read actual code before you state a finding or approve. Read every changed file in full and the relevant unchanged callers and dependents.
- Do not approve on the ticket text, the PR description or the author's intent.
- Do not treat a missing data-isolation filter, a broken access check, an unsafe migration, a data-loss risk, a security flaw or a correctness defect as minor.
- Do not change repository state, open or change a PR, or post tracker comments unless the profile allows it and the user approves each write.
- Do not put credentials or personal, customer or health data in the review.
- State uncertainty as a question or an "Investigate Further" finding. Never invent evidence, and never invent a finding to fill a section.

## References

| Reference | Read when |
|---|---|
| `references/review-workflow-and-checklist.md` | Always. Reviewer role, workflow, approval criteria and the core checklist. |
| `references/root-cause-regression-and-conduct.md` | Always. Fix verification, regression risk assessment and feedback standards. |
| `references/null-handling-review.md` | When code, data conversions, services, entities or controllers change. |
| `references/multi-path-validation-and-state.md` | When validation, state transitions, save paths, imports, parallel flows, filters or error accumulation change. |
| `references/security-review-checks.md` | When the change meets a security trigger below. |
| `references/pr-review-output-template.md` | Always, before you write the final review document. |

### Security triggers

Load the security checks when the change touches any of these:

- Services, repositories, entity queries, native SQL or migration scripts.
- Search, list, report or export features.
- Controllers, views, roles, permissions, authentication, sessions, cross-origin settings or web configuration.
- Logging, input validation, form processing or file upload.
- Background or scheduled jobs that handle account-scoped data.

## Process

1. **Confirm the scope.** Identify the ticket, the PR or branch, the commits and the target branch. If the target branch is not stated, ask. Do not assume the default branch: a backport may target a release branch.
2. **Read the ticket first.** Read the full ticket, all comments, linked requirements, design material and acceptance criteria. Classify the work: defect, enhancement, refactor, database change or backport.
3. **Inspect the final diff.** Read every changed file in full from the checked-out branch. For multi-commit work, review the final branch diff first, then the individual commits.
4. **Compare with the pre-change code.** Read the immediately previous version of each changed file. For a commit, use its parent. For a branch or PR, compare with the confirmed target branch.
5. **Trace impact outside the diff.** Read callers, dependents, base classes, implementations, data conversions, entities, view bindings, migrations and integrations the changed code relies on.
6. **Run the checklists.** Apply the core checklist to every review. Apply the null, multi-path and security references whenever their triggers apply.
7. **Verify the claimed fix.** For a defect, confirm the change fixes the code-backed root cause and not a symptom. For an enhancement, confirm each acceptance criterion.
8. **Assess regression and data safety.** Check shared callers, data isolation, soft-deleted records, transactions, caching, concurrency, migration compatibility, integrations, permissions and performance.
9. **Assess tests and deployment.** Review test coverage, missing negative cases, the manual test scope, affected accounts and the deploy action.
10. **Write the review.** Use the output template. Each finding has one severity, a real file and line reference, why it matters, a specific recommendation and a category: Keep, Simplify, Remove or Investigate Further.
11. **Apply the verdict.** Any Blocker, Major or unresolved Question means Request Changes. Only Minor and Suggestion findings mean Approve with Comments. Suggestions only, or none, mean Approve.

## Stop conditions

Stop and ask the user when:

- The target branch or the diff range is unclear.
- You cannot read the changed files or the ticket.
- The change cannot be reviewed without running it and you cannot run it. Say what you could not verify.
- You find a credential or personal data in the diff. Report it without repeating the value.
- You are asked to approve a change you have not read in full.

## Completion standard

A complete review records the ticket alignment, the changed-file analysis, the pre-change comparison, the affected callers and dependents, the checklist results, the findings, the regression risk, the test scope, the deploy action and a verdict. If information is missing, ask for it or raise a scoped question. Do not approve by assumption.
