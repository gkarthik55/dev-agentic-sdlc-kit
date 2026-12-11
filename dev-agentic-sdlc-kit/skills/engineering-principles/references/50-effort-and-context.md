# Effort and Context

Match the thinking effort to the task. Too little effort gives wrong answers on hard problems. Too much wastes time and cost on simple ones.

The kit cannot set effort for you. Set it in your AI tool's own settings, or ask the tool to think harder when the task needs it. The levels below are a guide.

| Task | Effort | Examples |
|---|---|---|
| Simple and mechanical | Low | Rename a variable, fix a typo, format a file, write a commit message. |
| Routine development | Medium | A change in one file, a unit test, a small bug with a clear cause, a PR summary. |
| Multi-file or cross-layer work | High | A feature across layers, a refactor, an investigation that spans UI, service and database. |
| Hard or high-stakes | Highest available | Root cause of an unclear failure, an architecture decision, a data fix, a security-sensitive change. |

## Rules

1. **Raise effort when the first attempt fails twice.** Do not retry the same approach. Re-read the problem and choose a different approach.
2. **Lower effort for follow-up work.** Once the design is approved, mechanical steps need less.
3. **Keep the main working context focused.** Do not load unrelated files or notes. Use the index (see `40-local-knowledge.md`).
4. **Do not reload what you have.** Reuse saved notes and sources. Do not fetch or re-read the same thing in one task without a reason.
5. **Big research can use a separate session.** If `policies.subagents` is `allowed`, a separate session can do heavy research and return a short summary with file paths and evidence. If it is `forbidden`, do the research in the current session and keep the summary short.
6. **Say what you did not check.** Lower effort never excuses an unverified claim.
