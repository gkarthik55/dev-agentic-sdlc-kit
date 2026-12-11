# Release Notes Template

```markdown
# Release notes: <product> <version>

Date: <release date, or "not set">
Range: <from> to <to>
Audience: <customers | support and QA | developers>
Status: Draft for review

## Summary
<two or three sentences on what this release is about>

## New features
- <what users can now do> (<TICKET-KEY>)

## Improvements
- <what is better for users> (<TICKET-KEY>)

## Fixes
- <what was wrong, and that it is now corrected> (<TICKET-KEY>)

## Known issues
- <open problem and any workaround> (<TICKET-KEY>)

## Upgrade notes
- <steps or checks, or "None">

## Internal changes (omit for customers)
- <refactoring, build, tests, dependencies> (<TICKET-KEY>)

---
## For the reviewer (remove before publishing)
- Commits without a ticket: <list or "none">
- Tickets without a commit: <list or "none">
- Unconfirmed items: <list or "none">
- Sources read: <N tickets, N commits, range, date>
```

Writing rules:

- One sentence per item. Start with the effect for the reader.
- Use the same tense in every line: "Fixed", "Added", "Improved".
- Avoid words that promise more than the ticket says.
- Keep ticket keys in brackets at the end of the line.
