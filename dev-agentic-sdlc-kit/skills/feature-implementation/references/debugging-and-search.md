# Debugging and Search

## Log reading

Application servers rotate their logs. When you look for one action:

1. List the log directory first, to see every rotated file and its timestamp.
2. Work out which file covers the time of the action. The rotated file name usually holds the rotation time.
3. Search the current log and the most recent rotated files. The action may already have been rotated out.
4. If the action was more than a minute ago and the current log is small, the entries are almost certainly in the latest rotated file.
5. Search with all relevant keywords at once. Do not search only the current file and assume it is complete.

Use the log search capability from the profile (`capabilities.log_search`) when one exists. If not, ask the user where logs live.

Before you claim an error signature is new, check how far back the log retention goes.

## Debugging strategy

1. Check the logs first, before you read code. The real error is almost always there.
2. Tell the failure kind, because each has a different fix path:
   - Compile error: fix the syntax or type.
   - Runtime exception: read the stack trace from the bottom up and find the last application frame.
   - Wrong behavior: trace the data flow from end to end and check the conversions.
   - UI not updating: check the refresh targets in the view and the asynchronous response.
3. If a fix works in isolation but not in the application, suspect transaction boundaries, session state or caching.
4. If the logs show a different error than you expected, trust the logs over your theory.
5. For UI issues, do not guess. Ask for:
   - Browser console errors and warnings.
   - The network request and response.
   - The DOM structure of the affected element.
   - The rendered markup of the component.
   - The partial-update response body.
   - The exact field values or state when the issue occurred.

### Stack traces

- Read from the bottom up.
- Find the last frame that belongs to the application's own packages. That is your entry point.
- A lazy-loading error: an entity was accessed outside its transaction.
- An optimistic-lock error: a concurrent modification.
- A constraint violation: a duplicate or a null in a required column.
- An exception in a conversion class: the bug is in data transformation.
- An exception in a service class: the bug is in business logic.

## When the code looks correct but the bug reproduces

If the code on the expected path looks right and no exception is thrown, check these non-code sources in order:

1. Entity lifecycle callbacks (pre-persist, pre-update, post-load) that change values silently.
2. Database triggers on the affected table that modify data on insert or update.
3. A second-level cache. Stale cached data can hide recent writes. If you refresh an entity, check it happens before modifications, not after unflushed changes.
4. Another module writing to the same table. Query the audit field that records the last entry source.
5. Missing or misconfigured lookup (dictionary) data for the affected account. A missing entry returns null and causes null display values or errors.
6. A distributed cache that is stale after a configuration or data change. Check that invalidation fires after the write.
7. Recent migrations that alter the affected table, constraints or triggers.
8. Inbound events from an integration that overwrite the data.
9. Scheduled or asynchronous jobs that touch the entity, when the data changed without a user action.

If none applies but the bug reproduces, write: "Code logic appears correct. The bug may originate in [data state / account configuration / database trigger / cache behavior / external system]. Recommend checking: [list]."

## Code search strategy

Build a table like this for your project and keep it in the project's notes, a stack skill or the profile. The generic shape:

| Looking for | Where to search |
|---|---|
| Feature-specific classes | The feature's own package or folder. |
| "Data disappears on save" | The save conversion in the feature's conversion class. |
| "Wrong value displayed" | The load or display conversion. |
| "Error on an action button" | The controller method, then the service it calls. |
| "Import bug" | The import service and its conversion classes. |
| "Search or filter bug" | The filter and saved-view classes. |
| "UI not updating or partial render" | The view's refresh and render attributes. |
| "Lazy load error" | The lazy fetch mapping on the entity, and the transaction boundary. |
| "Permission denied" | The role annotations on the controller method, then the permission model. |
| "Data changed without user action" | Scheduled and asynchronous methods, and the job schedulers. |
| "Sync issue with another system" | The base integration service, and the outbound and inbound handlers. |
| Large files (about 50 KB or more) | Search for the method name inside the file first, then read that section. |

## Null handling quick reference

| Scenario | Correct pattern | Severity if missing |
|---|---|---|
| Required parameter of a public service or repository method | Check at the top with the argument-check helper | Major |
| A method that can return null | Mark it with the nullable convention | Minor |
| A nullable parameter used in the body | Early return at the top | Major |
| Optional reference field in the transfer-to-entity conversion | Both null and non-null branches | Blocker |
| Optional reference field in the entity-to-transfer conversion | Inline conditional: field present, then wrap, else null | Major |
| Collection before iteration or streaming | Emptiness helper | Major |
| String null or empty check | Blank-check helper | Minor |
| A repository "find one" | Return an optional type | Minor |
| After a lookup by ID | Null-check before access | Blocker |
| Nested chained access | Inline guard | Blocker |
| Unexpected null on a success path | Log at error with context. Do not swallow. | Blocker |

Conversion rule, both branches required:

```text
if (dto.getOptionalRef() == null)  { entity.setOptionalRef(null); }       // clears the field on save
else                               { entity.setOptionalRef(lookup(dto.getOptionalRef().getId())); }

dto.setOptionalRef(entity.getOptionalRef() != null ? wrap(entity.getOptionalRef()) : null);
```

## Logging reference

```text
LOGGER.debug("Entering findByCustomerId: customerId={}", customerId);
LOGGER.info("Saved review: reviewId={} customerId={}", review.getId(), customerId);
LOGGER.warn("Review not found for customerId={}. Returning null.", customerId);
LOGGER.error("Failed to persist record id={}", dto.getId(), e);
```

| Level | Use |
|---|---|
| Trace | Very low-level loop tracing. Remove before merge. |
| Debug | Method entry and exit and key values. Remove before merge. |
| Info | Key lifecycle events: save, delete, status change. |
| Warn | A recoverable problem. Processing continues. |
| Error | A failure. The action could not complete. Always include the exception. |
