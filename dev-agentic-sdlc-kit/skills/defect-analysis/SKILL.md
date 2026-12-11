---
name: defect-analysis
description: Investigate a defect or prepare a code-backed root-cause analysis with an evidence-based confidence level. Use when asked to analyse, investigate, diagnose or find the RCA for a failure, or to assess a suspected code defect. Also use it to verify a root cause that a ticket already supplies, or to decide whether a log match is a proven cause or only a candidate.
---

# Defect Analysis

Investigate one ticket or reported defect thoroughly before you propose a fix. The deliverable is a code-backed analysis with an evidence-based confidence level. This skill does not change application code, and it does not edit, comment on, link or transition tickets.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read the ticket, comments, links and related tickets. | Ask the user for the ticket text. |
| `capabilities.code_host_read` | Read recent pull requests. | Use the local repository's history. |
| `capabilities.log_search` | Read application logs, by correlation ID or keyword. | Ask the user for the relevant log lines, and cap confidence (see the rules). |
| `access` | What you may do in each environment: `read-only`, `ask`, `human-run` or `none`, for databases and logs. | Databases in `capabilities.db_query_readonly.environments` are `read-only`, all others `human-run`. Logs only for the environment the user names. |
| `diagnostics.logs` | Where each log lives: a folder, a search index or a cloud log group, per environment, with a reading tip. | Ask the user where the logs are. |
| `policies.network_probing` | Whether you may run connectivity tests or port checks. | Treat as `forbidden`. Use logs, code and application-level tools. |
| `paths.reports_dir` | Where to save the analysis report. | Use `paths.tracking_dir`. |
| `capabilities.db_query_readonly` | Verify data and configuration with `SELECT` only. | Treat data and configuration as unverified. |
| `environments` | Which environments you may name or query. | Ask the user. |
| `conventions.stacks` | Stack skills with platform pitfalls and search maps, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Investigate from the code itself. |
| `policies.git`, `policies.tracker_write`, `policies.db_write` | What you may change or write. | Treat as `read-only`, `forbidden`, `forbidden`. |
| `policies.sensitive_data` | Treatment of personal data in evidence. | Treat as `redact`. |
| `paths.knowledge_dir` | Project index, topic notes and saved copies of tickets and pages. Look here before you fetch. | Use `.agentic-sdlc/knowledge`. If there is no index, say so. |
| `paths.tracking_dir` | Where the single tracking file lives. | Ask the user. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## References

| Reference | Read when |
|---|---|
| `references/evidence-and-confidence-rules.md` | Always. The absolute rules, confidence levels and caps, and the self-review gate. |
| `references/investigation-protocol.md` | Always. The steps 0 to 9, in order. |
| `references/report-format-and-examples.md` | Always, before you write the report. The format and worked examples. |
| `references/triage-checklist-and-priority.md` | When you assess impact, reproducibility, regression, historical context, priority and escalation. |
| `references/rca-effectiveness.md` | At step 0, to set expectations by bug type. |
| `references/log-investigation.md` | Whenever logs may explain the failure: choosing the environment, following a correlation ID, and what to record. |
| `references/environment-data-and-async-investigation.md` | For bugs that appear in one environment or account only, bugs after configuration changes, data that changed without a user action, or audit-trail questions. |
| `references/multi-pass-failure-patterns.md` | When the ticket has been fixed and failed testing again, or the same area has produced several tickets. |
| `references/verifying-a-supplied-cause.md` | When the ticket supplies a root cause, when a log signature matches but nothing ties it to the reported case, or when a release is blamed. |

## Process

1. **Classify the request.** This skill is for a specific defect. For a verified data correction, use `datafix`.
2. **Read the ticket completely.** Summary, description, comments, links, attachments, environment, account, reproduction steps, error text and stack trace. Do not diagnose from the title.
3. **Run the ticket quality gate.** Note missing reproduction steps, environment, account, observed behavior or stack trace. State the evidence limits and apply the confidence cap.
4. **Check logs before you form a theory,** when it applies: errors, generic failures, recent reproductions and production reports.
5. **Map the symptom to code.** For a UI issue start with the view and trace to the controller. For save and display issues trace the full path to storage. For a stack trace start from the last application frame.
6. **Search related tickets before you conclude.** Duplicates, past fixes, open PRs, clusters, release and deployment status.
7. **Read the relevant source.** Cite real file paths, methods and line numbers. Trace callers, overrides, base classes, transaction boundaries, lifecycle callbacks, database triggers and parallel paths.
8. **Verify the mechanism.** The code must directly explain the observed behavior. If it does not, test another hypothesis. After two failed searches for explaining code, say you could not verify the cause in code, and apply Low confidence.
9. **Check history and regression risk.** Inspect recent commits and migrations. Do not call it a regression without evidence from code history and, where an error signature exists, a baseline over the full log retention.
10. **Form the RCA from evidence only.** Separate proven facts, inferences, assumptions and unknowns. Apply the confidence rules and caps exactly.
11. **Write the report** in the required format with real source evidence. Report only permitted identifiers, counts and masked values.
12. **Record the analysis** in the single tracking file. Say what must be verified manually when evidence is incomplete.

## Rules

- Do not state a root cause from the ticket description alone.
- Do not claim High confidence without explaining source code and cited locations.
- Do not invent class names, methods, tables, columns, line numbers, query results or log findings.
- Do not treat a matching exception signature as proof until the reported record and the failure condition are verified at the relevant time.
- Do not put credentials or personal, customer or health data in the report.
- Do not start implementation here. Hand a verified defect to `feature-requirements` or `feature-design`.
- Do not write to the tracker. A later comment, attachment, field, transition or link needs separate approval under the profile.
- Time is not a constraint. Accuracy is. Use as many reads and searches as the investigation needs. "Unable to verify, manual investigation needed" at Low confidence beats a plausible guess at High.

## Stop conditions

Stop and ask the user when:

- The ticket has no description, no comments and no way to infer the symptom. Say what you need.
- The investigation needs production data, logs or account configuration you cannot access. State what to check and who can.
- Two hypotheses have failed. Report at Low confidence with specific checks for the developer. Do not keep guessing.
- The report would have to contain real personal data to be useful.
- The behavior looks like a missing requirement and not a defect. Flag it as a possible enhancement for the product owner.

## Completion standard

A complete analysis states the reported behavior, the evidence, the code path, the root-cause status, the confidence level with any cap, the regression context, the impact or the unknown scope, and the next action. If the evidence is insufficient, a clear investigation report is complete. A guess is not.
