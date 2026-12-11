# Sources and Grouping

## Collect

| Source | How | Notes |
|---|---|---|
| Git history | `git log <from>..<to>` with a one-line format, merges included. Read only. | A range can be two tags, two commits or two dates. |
| Merged pull requests | The code host capability, if mapped. | PR titles often hold the ticket key. |
| Tickets | The tracker capability, by key or by fix version. | Read type, summary, status and any release note field. |
| Saved copies | The knowledge folder `sources/`. | Say when each was fetched. |

## Match

- Find ticket keys in commit messages and PR titles with the pattern the project uses (`preferences` or the tracker project key).
- A commit with no key goes in "Commits without a ticket". Do not guess a key.
- A ticket in the release with no commit goes in "Tickets without a commit". It may belong to another repository or may not be merged.
- A revert, or a change and its revert in the same range, cancels out. Say so.

## Group

| Group | What goes here |
|---|---|
| New features | Behavior users can now do |
| Improvements | Existing behavior that is faster, clearer or easier |
| Fixes | Defects that are corrected |
| Known issues | Open problems the readers should know about |
| Internal changes | Refactoring, build, tests, dependencies. Leave out of customer notes unless they affect users |
| Upgrade notes | Steps or checks needed on upgrade: configuration, data migration, downtime |

## Check before you finish

1. Every line has a ticket key or commit.
2. No line states more than the ticket supports.
3. No internal file path, class name, host name or stack trace in customer notes.
4. No personal, customer or health data.
5. Breaking changes and upgrade steps are in Upgrade notes.
6. The counts match: tickets read, commits read, lines written.
