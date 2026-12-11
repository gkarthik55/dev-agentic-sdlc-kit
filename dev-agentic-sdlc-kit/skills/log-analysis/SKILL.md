---
name: log-analysis
description: Analyse application or platform logs to explain a failure, rebuild a timeline or follow one request across services. Use when asked to read, search or analyse logs, find the first error, trace a correlation ID, check what happened in an environment at a given time, or say whether a log entry is evidence of a reported problem.
---

# Log Analysis

Read the logs before you form a theory. The deliverable is a log findings report: a timeline of what happened, the first error, and what the logs do and do not prove. This skill reads logs only. It does not change code, data or tickets, and it does not name a root cause by itself. Hand a code-level cause to `defect-analysis`.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.log_search` | Search the log platform. | Ask the user for the relevant log lines. |
| `diagnostics.logs` | Where each log lives, per environment, with a reading tip. | Ask the user where the logs are. |
| `diagnostics.correlation_id` | How one request is tagged across services. | Ask the user. Search by keyword and error level meanwhile. |
| `access` | What you may do in each environment: `read-only`, `ask`, `human-run` or `none`. | Logs only for the environment the user names. |
| `policies.network_probing` | Whether you may run connectivity tests or port checks. | Treat as `forbidden`. |
| `policies.sensitive_data` | Treatment of personal data in log lines. | Treat as `redact`. |
| `paths.reports_dir`, `paths.tracking_dir` | Where to save the report and the ticket notes. | Ask the user. |
| `paths.knowledge_dir` | Saved troubleshooting notes. Look here before you search. | Use `.agentic-sdlc/knowledge`. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the logs. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Use only the environment the user names. Follow `access` for it. With `ask` or `human-run`, write the exact search and wait.
- A log match is evidence, not proof. Tie it to the reported record and time before you rely on it.
- Report the first error, not only the last one.
- Say what you did not find: no matching entry, a gap in the logs, rotated files.
- Report only permitted identifiers, counts and masked values. Never copy personal, customer or health data, credentials or tokens into a report.
- Do not run network probes. Use `diagnostics.logs`, the log search capability and application tools.
- Do not guess a cause that the logs do not show. Label it a hypothesis and name the next check.

## References

| Reference | Read when |
|---|---|
| `references/log-analysis-protocol.md` | Always. The steps, the patterns to look for, and how to follow one request. |
| `references/log-report-format.md` | Always, before you write the report. |

## Process

1. **Fix the scope.** Which environment, which time window, which symptom, which identifier (ticket key, user-visible error, record ID).
2. **Check access.** Read `access` for that environment and act on it.
3. **Look locally first.** Check the knowledge folder and earlier tracking notes for the same signature.
4. **Find the log source** in `diagnostics.logs`. If none is listed, ask.
5. **Search.** Start with the correlation ID. If there is none, use the feature keyword and the error level inside the window. Widen the window only when needed.
6. **Follow the request** from the first service to the last, using the same ID. Note the order and the gaps.
7. **Classify what you find.** First error, repeated errors, a noisy but harmless message, a timing gap, a missing entry.
8. **Check for a baseline.** Is this error also present when nothing is wrong? Do not call it new without evidence.
9. **Write the report** in the required format. Separate facts, inferences and unknowns.
10. **Record it** in the tracking notes, and offer to save a lasting troubleshooting fact in the knowledge folder.

## Stop conditions

Stop and ask the user when:

- The environment is not named, or `access` is `none` for it.
- The logs are out of reach. Say what to check and who can.
- A log line holds data you must not copy. Describe it and mask it.
- The logs point to a code defect. Hand off to `defect-analysis` with the evidence.

## Completion standard

The analysis states the environment and window, the timeline, the first error, the identifiers that link the events, what the logs prove, what they do not prove, and the next step. If nothing relevant was found, a clear "no matching entry" report is complete. A guess is not.
