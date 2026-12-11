# Change Summary, Comments, Deploy Action and Tracking

## Inline comment standard

- No ticket IDs in code comments or doc comments. Ticket IDs belong in commit messages.
- Comment only where it helps: complex logic, business rules, non-obvious choices.
- Do not write comments that restate the code.
- Keep a comment to one short line. Put design reasoning and edge-case notes in the ticket and the tracking file, not in code.

```text
// Comments are stored in a separate table, so no size limit applies to failed records.
```

## Deploy action

State the exact action the developer must take after your change. Use `conventions.deploy_actions` from the profile, or the generic levels in `deploy-actions.md` of the `engineering-principles` skill, and say which level you chose and why. If you are unsure, choose the larger action.

## Change summary

Provide this after every change:

1. **What changed.** Files and lines touched.
2. **Why.** Which root cause it addresses.
3. **What to test.** Specific scenarios, including edge cases and regression scenarios.
4. **What was not tested.** Say which scenarios were not verified.
5. **Risk.** Regression risk, blast radius and uncertainty.

## Tracking file

Keep one tracking file per ticket, in `paths.tracking_dir`. Do not create separate files for different phases. Update it when an important decision or finding changes, so context survives across sessions. Record:

- The root cause finding.
- The approach chosen and why.
- The files changed.
- The testing instructions.
- Remaining risk and out-of-scope items.
