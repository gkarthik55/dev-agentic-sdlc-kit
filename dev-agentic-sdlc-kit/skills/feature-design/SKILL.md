---
name: feature-design
description: Design a feature or defect fix after requirements are ready and before implementation. Use when asked to create a technical design, compare solution approaches, choose a fix strategy, assess implementation risk, or find the affected code and data flows.
---

# Feature Design

Turn approved requirements into a small, complete, implementable design. The design must fix the root cause or deliver the required behavior at the layer that owns it, identify the affected flows, and define the tests needed before implementation starts. This skill does not change application code.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `conventions.stacks` | Stack skills with framework-specific design rules, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Design from the existing code. |
| `capabilities.issue_tracker_read` | Read the ticket and comments. | Ask the user for the ticket text. |
| `capabilities.docs_read` | Read linked design or wiki pages. | Ask the user for the content, or note it as unread. |
| `policies.tracker_write` | Whether you may comment or edit. | Treat as `forbidden`. |
| `policies.sensitive_data` | How to treat personal data. | Treat as `redact`. |
| `paths.knowledge_dir` | Project index, topic notes and saved copies of tickets and pages. Look here before you fetch. | Use `.agentic-sdlc/knowledge`. If there is no index, say so. |
| `paths.tracking_dir` | Where the tracking file lives. | Ask the user. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Start only when the requirements are marked Ready for Design. If they are unclear, return to `feature-requirements`.
- Read the actual source code and the existing patterns before you propose a design. Do not infer architecture or method behavior from names.
- Follow the architecture and frameworks the codebase already uses. Do not introduce a new layer, framework or pattern without a concrete reason from the requirements.
- Do not create repository files, change source code, run builds, deploy, commit or write to the tracker.
- Do not put credentials or personal, customer or health data in the design.
- Keep the design simple and professional. Explain the business behavior before the implementation detail.
- Apply the engineering discipline in the `engineering-principles` skill: compare approaches, prefer the smallest change that works, and state what you are not fixing.

## References

| Reference | Read when |
|---|---|
| `references/design-template.md` | Always, before you write the design record. |
| `references/design-quality-checklist.md` | Always, before you declare the design ready for implementation. |
| `references/design-patterns.md` | When you trace the architecture, choose a layer, or assess persistence, UI, transaction, data-isolation or integration impact. |

## Process

1. **Confirm requirements readiness.** Read the requirements record, the ticket, the acceptance criteria, the assumptions and the open questions. Stop if a decision-blocking requirement is unclear.
2. **Understand the current flow.** Trace the relevant path from the entry point through each layer to storage and any integration boundary. Use the real code.
3. **Identify the design problem.** For a defect, state the verified root cause and the layer that owns the broken rule. For a feature, state the capability gap and the required behavior.
4. **Find existing patterns.** Read similar features, services, data conversions, migrations, validations and tests. Reuse an established pattern when it meets the requirement.
5. **Compare two or three approaches.** For each, state the mechanism, how it covers the root cause, the affected files and flows, the trade-offs, the risks and why it could be insufficient.
6. **Choose the smallest complete solution.** Explain why the chosen approach addresses the origin of the behavior. If you reject a simpler option, name the specific failure it leaves unresolved.
7. **Define the implementation shape.** Identify the existing files, entry points, callers, data changes, validation, permissions, data isolation, transactions, integrations, logging, tests and deployment action.
8. **Define failure and regression paths.** Show the happy path and each relevant error, null, partial-save, permission, data-isolation, import, asynchronous, cache or concurrency path.
9. **Prepare the test-planning handoff.** Map each acceptance criterion and each design risk to unit, developer, regression and QA scenarios.
10. **Apply the design gate.** Use the quality checklist. Mark the design ready only when the chosen approach is complete, scoped and testable.

## Design gate

A design is ready for `feature-test-plan` and `feature-implementation` only when all of these hold:

- Requirements and acceptance criteria are clear.
- The current flow and affected entry points are verified from actual code.
- The chosen approach fixes the root cause or delivers the required behavior at the correct layer.
- Affected files, callers, data, security, data isolation, transaction, integration and deployment impacts are identified.
- The happy path, the failure path and the regression risks are documented.
- The test-planning handoff maps acceptance criteria and risks to scenarios.
- Out-of-scope work and remaining risks are explicit.

If the gate is not met, keep the design pending. Do not start implementation.

## Stop conditions

Stop and ask the user when:

- The requirements are not Ready for Design, or an acceptance criterion contradicts the code in a way the requirements do not explain.
- You cannot read the source code that owns the behavior.
- Two approaches are equally valid and the choice changes behavior, data or security.
- The design needs a schema change, a new dependency or a change to a shared contract that the requirements did not mention.
- The root cause is not verified and the design would depend on a guess.

## Completion standard

A complete design lets an implementer make one focused change without guessing the behavior, architecture, scope, safety limits, test coverage or deployment impact.
