# Log Findings Report

Keep it short. Use plain words. Do not include personal data.

```markdown
# Log findings: <ticket key or short title>

## Scope
- Environment: <name>
- Window: <start> to <end> (<time zone>)
- Sources: <log names from the profile>
- Identifier: <correlation ID, or "none: searched by keyword and level">
- Access used: <read-only | ask | human-run>

## Timeline
| Time | Source | ID | Event |
|---|---|---|---|
| <time> | <log> | <id> | <what happened> |

## First error
<exact message, source, time, ID>

## What the logs show
- <fact 1>
- <fact 2>

## What the logs do not show
- <gap, missing entry, rotated logs>

## Baseline
<Is this signature present when nothing is wrong? Searched: <window>.>

## Assessment
- Proven by the logs: <...>
- Inferred: <...>
- Unknown: <...>

## Next step
<hand off to defect-analysis with this evidence | ask the user for X | no action>
```

Rules for the report:

- Quote only the lines you need. Mask identifiers that are not permitted.
- State the confidence in one word: High, Medium or Low (hypothesis).
- If nothing relevant was found, say "No matching entry in <source> for <window>" and list what you searched.
