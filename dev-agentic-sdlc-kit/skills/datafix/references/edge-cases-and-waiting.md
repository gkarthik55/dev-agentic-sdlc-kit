# Edge Cases, Safety and Scripts That Wait

## Before you write

- **Check whether the row was already fixed.** Read its audit history for earlier ticket keys in the audit-source column. It catches the same row fixed under two tickets.
- **Precedent.** Prior data fixes are visible in the database: every script stamps the audit-source column, and audit tables store the row after each change. The closest earlier script, usually attached to its ticket, is a better starting point than an abstract template. If you keep a local folder of past scripts, search it too.
- **Check whether the UI can do it.** If the customer can make the change in the application, it is not a data fix. When the application would handle it differently (voiding instead of end-dating, say), offer the application-consistent option and record what the team decided.

## Guard every UPDATE on the current value

Add `and end_date = date '<current>'`, `and deleted = false`, `and status_id = <current>` and similar conditions. The statement then changes the row only in the state you inspected. If something changed it in the meantime, it updates 0 rows, and the expected-count comment catches it.

Read the target row's audit history before you write and again before you run. A history may show the same change was already applied under the wrong ticket key and reverted minutes later. Apply it once, under the right key, and say so in the header.

## Dates and time zones

- A date-like timestamp column often stores local midnight as UTC: `04:00+00` in daylight time and `05:00+00` in standard time. Match the account's existing values.
- A literal like `timestamp '<day before> 23:00:00 -0500'` looks like the wrong day but resolves to the right one. Say so in the header so a reviewer does not "fix" it.
- When you mirror application SQL, keep its exact form (`date_trunc('day', ...)` rather than a cast to date). The two can differ by a day at a UTC boundary.

## Updates that populate a null

Say when an update fills a null instead of correcting a value. It is a broader change than the ticket may intend. If thousands of rows had a null in the column, ask the customer to confirm.

## Account filter on child tables

Every `update` and `delete` on an account-scoped table carries the account filter, including child-table statements keyed on a parent ID and subqueries. A first version that omits it on two child statements and one subquery is the recurring miss.

## Scripts that wait before running

Drafts go stale. A script often waits days for a confirmation or a hold.

- **Before you run it, run every ID-gathering query again and list the affected rows again** (the order's invoices, the invoice's attachments). A new amendment or upload that appeared between draft and run invalidates the script. Some background processes keep creating rows.
- **Re-date the header when you revise:** `-- Date: <run date> (revised from the <draft date> draft; re-checked <date>)`
- **When a script replaces another, say so in the new one:** `-- Supersedes: <folder>/<TICKET>.sql (<why>; do NOT run it)`
- **When the right action depends on an answer you do not have yet, write one script per option.** Each states the condition for running it, and both say "Never run both." For a choice inside a single script, use the commented-options pattern in the bulk reference.
- **If the ticket asked to hold, record who cleared it and when:** `CLEARED TO RUN`, with the requester's comment and timestamp.
