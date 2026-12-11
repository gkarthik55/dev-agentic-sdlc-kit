---
name: release-notes
description: Draft release notes or a change summary from tickets and Git history between two versions, tags or dates. Use when asked to write release notes, summarise what changed in a release, list fixes and features for a version, or prepare a change log for QA, support or customers.
---

# Release Notes

Turn the tickets and commits of one release into clear notes that match the facts. The deliverable is a draft for a person to review and publish. This skill reads tickets and Git history. It does not tag, merge, push, publish or write to the tracker.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `capabilities.issue_tracker_read` | Read each ticket's summary, type, status and fix version. | Ask the user for the ticket list or the ticket text. |
| `capabilities.code_host_read` | Read merged pull requests and tags. | Use the local repository's history. |
| `policies.git` | What you may do with source control. | Treat as `read-only`: log, diff, status, show. |
| `policies.tracker_write` | Whether you may comment or edit. | Treat as `forbidden`. Draft text for the user instead. |
| `policies.sensitive_data` | Treatment of personal data in tickets and commits. | Treat as `redact`. |
| `paths.reports_dir`, `paths.tracking_dir` | Where to save the draft. | Ask the user. |
| `paths.knowledge_dir` | Saved ticket copies. Look here before you fetch. | Use `.agentic-sdlc/knowledge`. |
| `repositories` | Which repositories belong to the release. | Use the project root only. |
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `conventions.technologies`, `preferences` | The technologies in use, and the user's branch, commit and note preferences. They never override a safety rule. | Work from the sources. Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Write only what the tickets and the history support. Do not invent a feature, a fix or a version.
- Every line points to a ticket key or a commit. A change with no ticket goes in a separate list for the user to decide.
- Describe the effect for the reader, not the implementation. Keep internal names, file paths and stack traces out of customer notes.
- Do not copy personal, customer or health data, credentials or internal URLs.
- Do not promise dates, performance gains or "fixes all cases" unless the ticket says so.
- Mark items you could not confirm as "unconfirmed". Do not drop them silently.
- Read only. Do not tag, push or publish.

## References

| Reference | Read when |
|---|---|
| `references/sources-and-grouping.md` | Always. How to collect the changes, group them and check them. |
| `references/release-notes-template.md` | Always, before you write the draft. |

## Process

1. **Fix the scope.** The version, the two tags or dates, the repositories, and the audience: customers, support, QA or developers.
2. **Collect the changes.** Read the Git history for the range, and the tickets named in it or in the release.
3. **Match commits to tickets.** List commits with no ticket and tickets with no commit.
4. **Read each ticket** for its type, summary and result. Use saved copies when they exist.
5. **Group the changes** by kind: new features, improvements, fixes, known issues, internal changes.
6. **Write each line** for the audience, in one sentence, with its ticket key.
7. **Check the draft** against the sources: nothing added, nothing missing, no restricted data.
8. **List open points** for the user: unclear items, commits with no ticket, tickets with no commit, anything unconfirmed.
9. **Save the draft** where the profile says. Offer to save a short summary in the knowledge folder.

## Stop conditions

Stop and ask the user when:

- The range or version is not clear.
- Tickets cannot be read and the user has not given their text.
- A ticket is unclear and a wrong summary could mislead customers.
- The audience is not stated. The wording for customers and for developers is very different.

## Completion standard

The draft states the version and range, the audience, the grouped changes with ticket keys, the open points and the sources used. A draft with clear open points is complete. A polished draft with invented content is not.
