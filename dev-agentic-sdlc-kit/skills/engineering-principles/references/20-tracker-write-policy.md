# Tracker and Wiki Write Policy

Applies to any shared, live record: issue tracker tickets, comments, wiki pages, attachments and links.

## Default

Read the active profile key `policies.tracker_write`. If it is missing, treat it as `forbidden`.

| Value | Meaning |
|---|---|
| `forbidden` | Never write. You may still draft text for the user to post. |
| `ask` | Draft the exact content, show it, and wait for approval of that operation. |
| `allowed` | Write when the stage calls for it. Still report each write. |

Reading is always allowed: fetch tickets, search, read comments, links, history and attachments, and read wiki pages.

Saving an attachment to a local file is a local write, not a tracker write.

## Guarded operations

- Create or edit an issue or its fields.
- Add a comment.
- Change status (transition).
- Upload an attachment.
- Link issues.
- Create or edit a wiki page, or attach a file to it.

## Workflow when the value is `ask`

1. Draft the exact change.
2. Show the exact content to the user.
3. Wait for explicit approval of that operation.
4. Perform only what was approved.

## Approval is per operation

Approval for one action does not cover another.

| Approved | Still needs its own approval |
|---|---|
| Update fields | Comment, status change, attachment, link |
| Add a comment | Field update, status change, attachment, link |
| Upload an attachment | Comment, field update, status change, link |
| Edit a wiki page | Attachment, another page edit |

## Why

These writes change shared records that other people rely on. A wrong field update can move a ticket out of a work queue. Comments often cannot be edited or deleted through an API, so a mistake may need manual cleanup.

## Local tracking notes

Keeping private notes about a ticket in a local file is allowed. Put them in `paths.tracking_dir` from the profile. If the profile has no such path, ask where to save them. Never put credentials or personal data in them.

Keep one tracking file per ticket. Do not create separate tracking, triage or report files for the same ticket. Add new decisions, evidence, changes, blockers, test status and next actions to the one file.
