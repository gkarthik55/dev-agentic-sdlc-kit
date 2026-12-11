# Log Investigation

Use this when logs can help explain a failure. Logs come before code theories. For a full log investigation with a timeline and report, use the `log-analysis` skill.

## Before you read

1. **Pick the environment.** Use the one the user names. Check `access` in the profile: `read-only` means search yourself, `ask` means draft the search and wait, `human-run` means write the search for a person to run, `none` means do not use it.
2. **Find the log.** Take the location from `diagnostics.logs` for that environment. If none is listed, ask where the logs are.
3. **Set a time window.** From the ticket, the report time or a recent reproduction. Keep it narrow, then widen it if needed.

## Follow one request

1. Find the correlation ID or trace ID from the ticket, the user, or the first error line. `diagnostics.correlation_id` says how requests are tagged.
2. Search for that ID in the first log. Note the order of events and the first error, not only the last one.
3. Search for the same ID in the next service or log source. Continue until the request ends or fails.
4. If there is no ID, search by feature keyword and error level inside the time window.
5. Read the stack trace from the bottom. Start from the last application frame.

## What to write down

- The environment, the log source and the time window.
- The first error, the exact message and the ID that links the events.
- What you did not find (no matching entry, a gap in the logs, logs rotated away).

## Rules

- A log match is evidence, not proof. Tie it to the reported record and time before you call it the cause.
- Report only permitted identifiers, counts and masked values. Follow `policies.sensitive_data`.
- Never open a log from an environment the user did not name.
- Do not run network probes to find a log or a service. Use `diagnostics.logs`, application tools and code.
- If the logs are out of reach, say so and ask the user for the relevant lines. Cap confidence as the rules require.
