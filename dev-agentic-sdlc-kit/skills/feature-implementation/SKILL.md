---
name: feature-implementation
description: Implement an approved feature or defect fix as the smallest complete, correct change. Use when asked to modify source code, implement a design, fix a verified defect, add a small feature, prepare an implementation change, run pre-merge quality gates, or write a technical design code review document for a ticket.
---

# Feature Implementation

Implement the smallest complete change that addresses a verified requirement or root cause. Understand the problem before you change code. This skill sets the procedure, the evidence you need before you choose a fix, and the quality gates you run before you call the change ready for review.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `conventions.stacks` | Stack skills you wrote, if any. For each entry `<name>`, load the skill `stack-<name>`. | Follow the patterns already in the code. |
| `conventions.language_level` | The language version you must stay within. | Check the build file and say which version you assumed. |
| `conventions.deploy_actions` | How the developer applies each kind of change. | Describe what must be rebuilt, restarted or redeployed, and ask when unsure. |
| `capabilities.issue_tracker_read` | Read the ticket, comments, links and attachments. | Ask the user for the ticket text. |
| `capabilities.build`, `capabilities.test` | Commands the developer runs. | Ask the user. |
| `policies.builds` | Whether you may run build and test commands. | Treat as `manual`: do not run them. Say what the developer must run. |
| `policies.git` | What you may do with source control. | Treat as `read-only`. Never commit or push. |
| `policies.tracker_write` | Whether you may write to the tracker. | Treat as `forbidden`. |
| `paths.tracking_dir` | Where the single tracking file lives. | Ask the user. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## References

| Reference | Read when |
|---|---|
| `references/evidence-gate-and-fix-layer.md` | Always. The session flow, the evidence you must gather before choosing an approach, and how to pick the layer to fix. |
| `references/pre-implementation-checklist.md` | Always, before you change code. |
| `references/implementation-checklist.md` | Always, while you code. |
| `references/debugging-and-search.md` | When you investigate logs, stack traces, null behavior or an unexplained result, or when you search the code. |
| `references/defect-fix-discipline.md` | When you fix a defect, especially a reopened, multi-pass or high-risk one, or when a fix has failed. |
| `references/pre-merge-quality-gates.md` | Always, before you report the change ready for developer review. |
| `references/change-summary-and-deploy.md` | When you write comments, state the deploy action, summarize the change or update the tracking file. |
| `references/change-record-template.md` | When the user asks for a technical design code review document, QA handoff document or risk assessment for a ticket. The six-section format and its rules. |

Also apply the `engineering-principles` skill: its discipline, implementation principles and safety rules apply to every change. When the profile names a stack skill, apply its rules too.

## Rules

- Do not start coding from a ticket title, a symptom or an assumption.
- Do not write code before the problem statement and the evidence gate are complete.
- Do not run builds, commit, push, deploy or write to the tracker unless the profile allows it. Record what the developer must run or check.
- Do not create new repository files (classes, tests, migrations) if the environment or the user forbids it. Stop and ask.
- Do not put credentials or personal, customer or health data in code, comments, logs or tracking notes.
- Do not put ticket IDs in code comments, Javadoc-style docs or log messages. They belong in commit messages.

## Process

1. **Confirm readiness.** Read the ticket, the tracking file, and the requirements, design, root-cause analysis and test plan when they exist. If they do not, state the gap and do the minimum analysis before you touch code.
2. **Write the problem statement.** One paragraph: the symptom or requested behavior, the verified cause or current gap, the correct behavior, and the component that owns the change.
3. **Pass the evidence gate.** Answer the gate questions from real code and data, not from memory. Use `defect-analysis` if the root cause is still unverified.
4. **Compare approaches.** Write two or three genuinely different approaches. For each, state how it covers the root cause, its trade-offs, and why it could fail. Choose the smallest complete one and justify it with a concrete criterion.
5. **Check the layer and the scope.** Confirm the change sits at the layer that owns the rule, not only where the error shows. State what you are not changing and why.
6. **Implement one focused change.** Follow the design, the existing conventions, the language level, data isolation, soft-delete rules, transaction boundaries, security checks and data-safety rules.
7. **Review every affected path.** Check callers, display and save paths, conversions in both directions, import and background paths, integrations, configuration and related workflows.
8. **Prepare validation.** Add or update tests where the environment allows. Otherwise write the exact unit and developer test scenarios, expected results and limits. Use the `unit-testing` and `dev-testing` skills for the details.
9. **Run the pre-merge gates.** Go through the gates reference: requirement completeness, root-cause coverage, standards, regression, side effects and reliability.
10. **Report accurately.** Summarize the changed files, why the change fixes the cause, what to test, the deploy action, what was not verified and the remaining risk. Never claim a build or test passed unless it was actually run.

If a fix fails twice, stop. Re-read the requirement and use the escalation steps in the defect-fix reference. Do not make a third attempt with the same approach.

## Stop conditions

Stop and ask the user when:

- The ticket does not say what the expected behavior is, or two sources conflict. Do not guess what the product owner meant.
- You cannot answer an evidence-gate question without guessing.
- The fix needs a schema change, a new dependency, a new file the environment forbids, or a change to shared code with many callers.
- The same approach has failed twice.
- The ticket scope is unclear (which save path, which fields). Ask before you fix everything you can find.
- You find extra bugs while you work. Report them and suggest separate tickets. Do not bundle them in.

## Completion standard

The change is ready for developer review only when all of these hold:

- The requirement or root cause is addressed at the correct layer.
- Every affected path has been assessed.
- The pre-merge gates are complete.
- The validation status is accurate, with what was run and what was not.
- The deploy action is stated.
- Out-of-scope items and remaining risk are explicit.
- Temporary debug logging is removed.
