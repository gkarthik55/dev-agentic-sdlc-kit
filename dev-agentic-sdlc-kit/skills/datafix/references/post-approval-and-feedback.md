# After the User Approves the Script

Once the user approves the script, ask whether they want the ticket updated. If yes, and the profile allows it:

1. **Save the script** to your local data-fix folder as `<M-DD-YYYY>/<TICKET>.sql`, for example `~/datafixes/8-17-2026/PROJ-123.sql`. **Keep that folder outside every git repository.** Scripts contain customer identifiers and must never be committed. Create the date folder if needed.
2. **Attach it** to the ticket, then add a plain-text line to the ticket: `Datafix script: <filename>`. Many trackers cannot take an attachment link programmatically.
3. **Comment:** "Datafix script ready for review and execution."
4. **Transition** the ticket to the "design" or "ready for review" state your workflow uses. If the ticket is in any other state, skip the transition and tell the user the current state.
   - This step is what hands the ticket on. Do not stop after the attachment. If the reviewers' queue requires a status, an attachment and a category value together, a ticket that is attached but still in the earlier status stays in the data-fix queue and never reaches reviewers.
   - A transition may require an assignee. On an unassigned ticket it can fail with a "field required" error. Check the assignee first. If it is empty, ask who should own it (usually the script author) and set it before you transition. Setting the assignee is its own write and needs its own approval.
5. **Verify the handoff.** Query the reviewers' queue for the ticket and confirm it appears. Report it. Do not assume.

Each of these is a tracker write. The tracker write policy applies: present the exact content and get explicit approval per operation. With `policies.tracker_write` at `forbidden`, give the user the text to post.

## Feeding back into the templates

After a script is approved, check whether it taught something the templates do not already cover. If it did, propose an update to the templates reference (or the relevant reference) and show the diff before you write it.

Triggers:

1. **No shape matched.** Propose a new shape built from the approved script: when to use it, what is needed from the support case, the investigation steps and the template.
2. **A follow-up script was needed.** The template was not enough. Add a known-issue entry explaining what would have prevented it, citing both tickets.
3. **The template changed while you did the work** (an extra table, an extra pre-check, a different procedure). Propose that change.
4. **Research found a schema fact,** such as a table with no account column or an unexpected cascade. Record it where the next script will see it: the template, or the validator's rules file if it affects linting.

Rules for every update:

- Cite the ticket that taught it. No rule without a reference.
- Use placeholders (`<plan_id>`, `<tenant_id>`), never the real record IDs from the ticket.
- Keep counts and lists accurate. If you add a shape, update anything that lists or counts them.
- Propose, do not silently edit. Show the change and get approval.

If nothing new was learned, say so and skip this step. Most routine data fixes need no update.
