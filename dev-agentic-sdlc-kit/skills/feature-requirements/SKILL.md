---
name: feature-requirements
description: Clarify and document feature or defect requirements before design or implementation. Use when asked to analyse requirements, define acceptance criteria, clarify scope, prepare a feature brief, assess a ticket for readiness, or find out what must be decided before coding.
---

# Feature Requirements

Turn a ticket or requested change into clear, testable, implementation-ready requirements. The purpose is to remove ambiguity before design or coding starts. This skill does not design a solution and does not change source code.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read the ticket, comments, links and attachments. | Ask the user for the ticket text. |
| `capabilities.docs_read` | Read linked wiki or specification pages. | Ask the user for the content, or note it as unread. |
| `policies.tracker_write` | Whether you may comment or edit. | Treat as `forbidden`. Draft text for the user instead. |
| `policies.sensitive_data` | How to treat personal data in the ticket. | Treat as `redact`. |
| `paths.knowledge_dir` | Project index, topic notes and saved copies of tickets and pages. Look here before you fetch. | Use `.agentic-sdlc/knowledge`. If there is no index, say so. |
| `paths.tracking_dir` | Where the tracking file lives. | Ask the user. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Read the whole ticket before you define anything: summary, description, every comment, links and attachments.
- Read code only to describe current behavior, constraints and affected flows. Do not infer intended business behavior from code alone.
- Do not write to the tracker, change source code or create repository files.
- Do not put credentials or personal, customer or health data in the requirements record. Use roles and masked or generic examples.
- If expected behavior is unclear, conflicting or missing, write it as a question. Do not invent a requirement.

## References

| Reference | Read when |
|---|---|
| `references/requirements-template.md` | Always, before you write the requirements record. |
| `references/requirements-quality-checklist.md` | Always, before you declare the requirements ready for design. |
| `references/ticket-classification-and-routing.md` | When you decide whether the request is a feature, defect, data correction, investigation or out of scope. |

## Process

1. **Read the request completely.** Review the ticket summary, description, comments, attachments, linked issues, linked wiki pages and any existing tracking file.
2. **Classify the work.** Decide whether it is a new feature, an enhancement, a clear defect, an unclear defect, a data correction, an investigation or a PR review. Route requests that do not need feature requirements to the right skill.
3. **Describe the problem.** State who is affected, what happens today, why it matters and the expected business outcome. Keep observed behavior separate from assumptions.
4. **Confirm current behavior.** When needed, read the relevant code, configuration and workflows to see what the application does today. Record code findings as current behavior, not as business requirements.
5. **Define scope.** List included and excluded behavior, and the affected roles, accounts or tenants, screens, data, reports, imports, integrations, permissions and downstream workflows.
6. **Write testable acceptance criteria.** Each criterion names a precondition, an action or event, and a specific expected result. Include error, validation, permission, data-state and regression expectations where they apply.
7. **Identify non-functional requirements.** Consider access control, data isolation between accounts or tenants, protection of personal data, audit, retention, performance, compatibility with existing data, accessibility, reporting and deployment limits.
8. **Record uncertainty.** List assumptions, open questions, conflicts, missing examples, missing data, and the decisions needed from product, QA, support or technical owners.
9. **Apply the readiness gate.** Use the quality checklist. Requirements are not ready for design while a decision-blocking question is open.
10. **Record the outcome.** Update the tracking file with the requirements record, the readiness status and the next action.

## Requirements gate

Requirements are ready for `feature-design` only when all of these hold:

- The business problem and the expected behavior are clear.
- Acceptance criteria are specific and testable.
- In-scope and out-of-scope behavior are documented.
- Affected users, permissions, data, integrations and workflows are identified where they apply.
- Known constraints and non-functional needs are recorded.
- Decision-blocking questions are resolved, or the user has approved them as documented assumptions.
- The next owner and next action are clear.

If the gate is not met, stay at requirements clarification. Do not start design or implementation.

## Stop conditions

Stop and ask the user when:

- The expected behavior is missing or two sources disagree about it.
- The ticket cannot be read in full (missing comments, attachments or linked pages).
- The only evidence of intended behavior is the current code.
- A decision belongs to product, QA, support or a technical owner and has not been made.
- The request looks like a data correction or a PR review, and the routing is not obvious.

## Completion standard

A complete requirements record lets a designer, developer, tester and product owner agree on what will change, what will stay the same, how success is measured and what still needs a decision.
