---
name: datafix
description: Generate reviewable data-fix scripts for PostgreSQL or Oracle from a ticket and support case details, and research the schema and code behind an unfamiliar fix. Use when asked to write, build or review a data fix, correct production data for a record, soft-delete or delete a record, fix a date, reverse an earlier fix, or confirm tables, columns, foreign keys and cascade effects before scripting.
---

# Datafix Script Generator

Produce a ready-to-review data-fix script (PostgreSQL or Oracle) from a ticket plus the support case details. The script is written for a person to review and run. This skill never runs a write against a database.

When the fix does not match a known shape, or the schema is unfamiliar, the same skill researches the tables, columns, relationships and side effects first (see Research below).

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `datafix.header_fields` | The author name and the ticket prefix for the script header. | Ask the user for the author. Use the ticket key as given. |
| `datafix.environments` | Which environment is for research and which are valid targets. A copy of production may confirm schema but not that a live record exists. | Ask the user for the target environment. |
| `datafix.id_lookup` | How a person gets live IDs when you have no live access. | Write a lookup script and ask the user to run it. |
| `capabilities.db_query_readonly` | Resolve IDs and current values with `SELECT` and `EXPLAIN` only. | Use the lookup-script flow in the no-access reference. |
| `capabilities.issue_tracker_read` | Read the ticket. | Ask the user for the ticket text. |
| `capabilities.issue_tracker_write` | Attach the script and hand the ticket on. | Do not write. Give the user the text to post. |
| `policies.db_write` | Whether you may run a write. | Treat as `forbidden`. You write scripts. A person runs them. |
| `policies.tracker_write` | Whether you may attach, comment or transition. | Treat as `forbidden`. If `ask`, get approval per operation. |
| `policies.sensitive_data` | Treatment of personal data. | Treat as `redact`. |
| `capabilities.code_host_read` | Read entities, services and mappings during research. | Use the local repository. |
| `conventions.stacks` | Stack skills with schema facts and procedures, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Confirm schema facts with the research steps below. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the code. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## References

| Reference | Read when |
|---|---|
| `references/script-standards.md` | Always. The header, the narrative, the script shape block and the rules about extra statements. |
| `references/audit-and-safety-rules.md` | Always. The always-on safety rules, then the schema conventions (audit column, soft delete, account filter) that you switch on when your schema has them. |
| `references/script-templates.md` | When you pick a starting shape: update, soft delete, hard delete, undo, bulk. |
| `references/no-live-access.md` | When you cannot query the live database. |
| `references/undo-bulk-and-backfill.md` | For an undo script, a fix on many rows, or a backfill after a code fix. |
| `references/edge-cases-and-waiting.md` | Always before you present. Edge cases, stale drafts and scripts that wait. |
| `references/post-approval-and-feedback.md` | After the user approves the script. |
| `references/research-schema-queries.md` | When you research: columns, foreign keys, child tables, triggers, audit history. PostgreSQL and Oracle. |
| `references/research-codebase-and-output.md` | When you research: entity mappings, cascades, outbound events, permissions, and the research output format. |
| `references/dialects.md` | Always, to confirm the target database and set the validator's `dialect`. PostgreSQL and Oracle differences that affect a script. |

Validate every script with `scripts/validate_datafix.py`. See the standards reference for usage. Ask which schema conventions apply and put them in a rules file for the validator (`scripts/rules.example.json`).

## Process

1. **Read the ticket.** Extract the summary, description, environment and any SQL or table names already noted.
2. **Identify the database and the kind of fix.** Confirm PostgreSQL or Oracle (see the dialects reference). Match the fix to a shape in the templates reference, or follow the unmatched-fix rule below. Check whether research is needed.
3. **Ask for the support case details** that this kind of fix needs: the account, the affected records (usually a business identifier such as an account or order number), the exact values to correct and the target environment.
4. **Resolve IDs against the database.** Use read-only queries to turn business identifiers into primary keys, find the target rows and confirm the columns exist. Never guess an ID. With no live access, use the no-live-access reference instead. The other steps do not change.
5. **Clarify every ambiguity** before you write anything (see the clarification rules).
6. **Generate the script** from the matching shape, following the standards and the safety rules.
7. **Lint it.** Run the validator and fix every error before you show the user. A clean run means no rule violations were detected. It does not mean the fix is correct.
8. **Present the script** for review, with the header narrative.

## Research

Research the schema and the code before you generate the script when:

1. No known shape matches.
2. A shape matches, but the fix needs a table or column the shape does not mention (for example a history or snapshot table that mirrors the main table).
3. A check turns up something unexpected: a missing column, unexpected child rows, or a likely foreign-key or cascade problem.

For a routine match where every table you touch is in the template, skip it.

How:

1. **Inspect the schema.** Columns and types, the key account, audit and soft-delete columns, the foreign keys the target points at, and the child tables that point at it (`references/research-schema-queries.md`).
2. **Count the references.** For each child table, count the rows that reference the target ID. A child table can exist with zero referencing rows.
3. **Sample existing data** with a small row limit and the account filter, if the schema has one. Report no personal data.
4. **Investigate the code** (`references/research-codebase-and-output.md`): the entity mapping, the cascade rules, the services that change the entity, outbound events tied to it and the named queries. Which related records need coordinated updates?
5. **Write the research output** in the format in that reference, with a recommendation.

Research rules:

- Research queries are read-only: `SELECT` and `EXPLAIN` only.
- In PostgreSQL, read foreign keys from the system catalog, never from the information schema. The information-schema constraint views list only objects the current role owns. A read-only role owns none, so they return zero rows and every table looks unreferenced. An empty information-schema result means nothing.
- A copy or snapshot environment confirms the schema, not that a particular record exists in the live environment. Put queries about live rows into the lookup script for a person with live access.
- Report counts, identifiers and structure. Do not return names, dates of birth, note text or whole rows.
- If a column or table you expect is missing, report it as a finding. Do not assume an equivalent.
- Research findings are input, not permission. Anything they suggest adding to the script needs the user's confirmation.

## Unmatched fixes

1. Read the ticket.
2. Ask for the support case details as usual.
3. Research the affected tables and columns (see Research above).
4. Propose the script and get confirmation before you finalize.
5. Ask about anything uncertain.

**Critical rule.** Never include an operation in a script that is not either specified in these references or explicitly confirmed by the user. If research suggests more tables need updating, present the finding and ask first.

**Ticket-suggested SQL.** If the ticket contains suggested SQL that violates these conventions (no audit source, no account filter, quoted numbers, no transaction, no deleting-user resolution), do not use it as is. Point out the specific problems and propose a corrected version.

## Clarification rules

Always ask when:

- The ticket references several records and the affected set is unclear.
- The target environment is not specified.
- The account is missing or ambiguous.
- The desired corrected value is not stated.
- The fix could cascade to related records.
- There is a risk of data loss beyond a soft delete.
- It is unclear whether a table has the account, audit-source or soft-delete columns.

## Stop conditions

Stop and ask the user when:

- The ticket says "all records" with no bounded set.
- The fix touches more than ten records. Flag it and confirm the count.
- The fix touches a core table directly (accounts, users, people). Warn about outbound events that a direct fix will not raise.
- The change could be made in the application's own UI. A data fix may not be the right route.
- A needed ID or current value is missing. Leave the placeholder and label the script DRAFT, not runnable.
- You are asked to drop or truncate a table. Never generate such a script.
- You cannot reach any database and nobody can run the research queries for you, or the only environment is a snapshot and the question is about a specific live record.
- Research suggests the fix needs more tables than the ticket mentions. Present it. Do not widen the scope yourself.
- The intent (soft delete or hard delete) is ambiguous.

## Completion standard

The script is complete when it is wrapped in one transaction, has a reviewer-oriented header, has verification queries before and after, filters every write by the current value (and by account, where the schema has one), sets the audit-source column where the schema has one, passes the validator, and records for a hard delete the full column values needed for an undo. The user has the narrative, the shape counts and the list of what is deliberately not touched.
