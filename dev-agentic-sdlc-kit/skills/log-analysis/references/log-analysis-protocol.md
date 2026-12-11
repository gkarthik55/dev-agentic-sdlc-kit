# Log Analysis Protocol

## Before you search

- Environment named by the user. `access` allows it.
- Time window: from the report time or a reproduction. Start narrow.
- An identifier: correlation ID, trace ID, record ID or request ID. If none, a feature keyword plus an error level.

## Search order

1. **By correlation ID** in the first log source.
2. **By the same ID** in each next source (another service, a platform log, a cloud log group).
3. **By keyword and level** when there is no ID: the feature name, the error text from the ticket, `ERROR` then `WARN`.
4. **By time** around the first error, for events that carry no ID (a restart, a deploy, a pool exhaustion message).

List the log folder first when logs are files. Search the current file and the latest rotated file.

## What to look for

| Pattern | What it often means |
|---|---|
| The same error many times in a burst | A retry loop or a failing dependency. Look for the first entry. |
| An error with no stack trace | Look for the real exception in another log or at a lower level. |
| A gap in time between two events of one request | A slow call, a lock wait, a queue delay. |
| A request that starts and never ends | A crash, a timeout, or a log line that was not written. |
| An error right after a restart or deploy | A configuration or startup problem. |
| An error on one account or tenant only | A data or configuration cause. See the environment and data reference of `defect-analysis`. |
| A warning that always appears | Noise. Do not blame it without a baseline. |

## Stack traces

Read from the bottom. Find the last frame in the project's own code. That is the entry point. The exception type narrows the cause: a data transformation, a business rule, a lazy-loading or transaction problem, a concurrent update, or a constraint violation.

## Baseline

Before you call an error new, search the same signature over a longer window or an earlier release. A signature that has always been there does not explain a new symptom.

## Timeline

Write events in time order with the log source, the time, the ID and a short description. Mark the first error. Mark gaps.

## Limits

- Logs can be incomplete, rotated away or sampled.
- Clock differences between sources can reorder events by small amounts.
- A log shows what the code chose to write, not everything that happened.
