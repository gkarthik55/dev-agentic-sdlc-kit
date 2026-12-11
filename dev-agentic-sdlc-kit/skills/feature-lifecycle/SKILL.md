---
name: feature-lifecycle
description: Guide one ticket through requirements, design, test planning, implementation, unit testing, developer testing and PR review, one gated stage at a time. Use when asked to manage a ticket's lifecycle, find the next development stage, check readiness to move forward, or coordinate a change across stages.
---

# Feature Lifecycle

Guide one ticket through the delivery stages, one stage at a time, with a gate between stages. This skill is a manual guide. It decides which stage the ticket is in, hands the work to the skill that owns that stage, checks the gate and records the result. It does not write code itself, and it does not skip a failed gate.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill) before you start. Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `policies.subagents` | Whether stages may be delegated to subagents or parallel sessions. | Treat as `forbidden`. Run every stage in the current session. |
| `policies.tracker_write` | Whether you may comment on or transition tickets. | Treat as `forbidden`. |
| `policies.git`, `policies.builds` | What you may do with source control and builds. | Treat as `read-only` and `manual`. |
| `paths.tracking_dir` | Where the ticket tracking file lives. | Ask the user where to save it. |
| `capabilities.issue_tracker_read` | How to read the ticket. | Ask the user for the ticket text. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Lifecycle

```text
Requirements → Design → Test Plan → Implementation → Unit Testing → Developer Testing → PR Review
```

## References

| Reference | Read when |
|---|---|
| `references/lifecycle-checkpoints.md` | Always, before you decide the current or next stage. |
| `references/ticket-tracking-template.md` | When you create or update the ticket tracking file. |
| `references/routing-rules.md` | When the ticket may not follow the standard lifecycle. |

## Process

1. **Classify the request.** Decide whether it is a feature, an enhancement, a clear defect, an unclear defect, a data correction, a PR review, or a standalone analysis. If it does not belong in the lifecycle, route it using the routing rules and stop here.
2. **Find the current stage.** Read the tracking file, the ticket, and any existing design, test plan, implementation notes and test results. Do not assume a stage is complete because code exists.
3. **Run the stage skill.** Use the skill that owns the current stage. Keep the work in the current session unless `policies.subagents` is `allowed`.
4. **Apply the gate.** Compare the stage output with the gate in the checkpoints reference. If the gate fails, record the gap and stay at that stage.
5. **Update the tracking file.** After each meaningful outcome, record status, decision, evidence, open questions, next action and remaining risk.
6. **Advance only when ready.** Move on when the gate passes, or when the user explicitly approves a documented assumption.
7. **End with a status summary.** State the completed stage, the current stage, blocked items, the next skill and the next action.

## Guardrails

- Do not skip an incomplete gate to start a later stage.
- Do not change source code, run builds, write to the tracker or change repository state unless the current stage, the profile policy and the user request all allow it.
- If new evidence invalidates an earlier stage, go back to that stage and update the tracking file.
- A result of Pending, Blocked or Not run does not satisfy a gate.
- Keep one tracking file per ticket. Stage skills add to it. They do not create separate files for the same ticket.

## Stop conditions

Stop and ask the user when:

- The ticket type is unclear and the routing rules do not settle it.
- The tracking file and the ticket disagree about the current stage.
- A gate fails because of a decision only the user, product owner or reviewer can make.
- The next step needs a tracker write, a build, a deployment or a repository change that the profile does not allow.
- The required capability (for example reading the ticket) is not mapped in the profile.

## Completion standard

The work is complete when the ticket has reached the stage the user asked for, or is clearly blocked. A blocked ticket records the missing decision, the evidence, the owner and the next action. A ticket does not need to reach PR review in one session.
