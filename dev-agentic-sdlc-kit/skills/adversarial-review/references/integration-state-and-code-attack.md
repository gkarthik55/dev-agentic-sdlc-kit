# Integration, State Transition and Code-Path Attack

## Phase 6: Integration and failure attack

Where the changed code talks to an external system (an integration platform, a partner API, a file import), challenge every integration point. If the PR touches none, write "N/A: no integration code touched" and cite what you checked.

### Response attack

| Scenario | What to check |
|---|---|
| Null or empty response | The external system returns null, an empty body, an empty list or a no-content status. Does the code cope without a null failure or silent data loss? |
| Multiple matches | The query expected one result and got many. Does the code take the first silently, fail, or handle it? |
| Unexpected fields | The response has extra fields, missing fields or another format. Does parsing fail gracefully? |
| Wrong data | The system returns data for another entity or account. Is the response validated before use? |
| Stale data | The system returns cached or old information. Does the code compare timestamps or versions? |

### Failure attack

| Scenario | What to check |
|---|---|
| Timeout | The call hangs for 60 seconds. Is there an explicit timeout? Does the calling thread block the UI? |
| Connection refused | The system is down. Is the error a friendly message or a raw stack trace? |
| Error status | An unexpected 4xx or 5xx. Is it caught and handled? |
| Authentication failure | The token expired or the credentials are invalid. Does the code retry with a fresh token or fail permanently? |
| Partial failure | A batch of 10 is sent and 7 succeed. Are the 7 committed? Are the 3 retried? Is the user told? |

### Idempotency and ordering

- [ ] **Duplicate messages.** If an event arrives twice, does the handler create duplicates or process it idempotently?
- [ ] **Out-of-order messages.** If a create arrives after an update, does the code cope?
- [ ] **Retry safety.** If an outbound call is retried after a timeout and the first attempt actually succeeded, does the other system receive a duplicate?
- [ ] **Event timing.** If an outbound event fires inside a transaction that later rolls back, is a phantom event published?

## Phase 7: State transition and workflow attack

If the PR has no status or state transitions, write "N/A: no state transitions" and cite the methods you reviewed.

Map the whole affected workflow. The most common multi-pass test failures come from incomplete transitions and unhandled intermediate states.

### Transition completeness

For every transition in the changed code:

- [ ] **All fields populated.** After the transition, does the record have every field the new state needs, not only the status?
- [ ] **Old-state flags cleared.** Are technical flags from the old state reset (a validation flag when a record moves from invalid to new)?
- [ ] **Metadata preserved.** Fields that should not change (links, origin, external IDs) are intact.
- [ ] **UI shows the full new state**, not the new status over stale data.

### Transition attack matrix

For every valid transition (draft to active, invalid to new, open to closed):

| Scenario | What to check |
|---|---|
| Invalid source state | The transition is attempted from a state it was not designed for (closed to active when only draft to active is intended). |
| Repeated transition | The same transition fires twice. Does it succeed idempotently, fail cleanly or corrupt data? |
| Partial completion | The transition has three steps and step 2 fails. Is step 1 rolled back? Is the record left inconsistent? |
| Concurrent transition | Two users trigger different transitions on one record at once. Which wins? Is the loser told? |
| Reverse transition | After A to B, can the user go from B to A? Should they? What state is restored? |
| Cancellation | The user starts a multi-step workflow and abandons it. What state is the record left in? |

### Correction and recovery paths

For any workflow involving records in a failed, invalid or error state:

| Path | Scenario | Verify |
|---|---|---|
| Happy correction | The user corrects all invalid fields and saves. | The entity is fully populated, the status becomes valid and all displays update. |
| Partial correction | The user corrects some fields but not all. | The corrected fields are saved, remaining errors show, the record stays invalid, nothing corrected is lost. |
| Re-fail | The user saves a value that still violates a constraint. | No unhandled exception. An error shows. The record stays invalid. Earlier corrections are not rolled back. |
| Post-correction edit | A corrected, now valid record is opened for a routine edit. | The record stays valid. Correction logic does not run again. The edit saves normally. |

If any of the four is not handled in the code, it is the source of the next test failure.

## Phase 8: Code-path and logic attack

Do not review only the changed lines. The defect is often in the interaction between changed and unchanged code.

### Full path trace

For every user-facing action the PR changes, trace the whole path:

```text
View (binding or action)
  → Controller
    → Service
      → Data conversion
        → Entity mapping
          → Database (constraints, triggers, audit)
            → Outbound event (if any)
```

At each layer ask:
1. What does this layer assume about the data it receives?
2. Can the layer above violate those assumptions?
3. If this layer fails, does the layer above handle the failure correctly?

### Conditional branches

For every `if`, `switch`, conditional expression and ternary:

- [ ] **Missing else or default.** What happens when no condition matches? Does execution fall through silently?
- [ ] **Negation errors.** `!=` where `==` was meant. `!list.isEmpty()` where `list.isEmpty()` was meant.
- [ ] **Short-circuit order.** `a != null && a.field > 0` is safe. Reversed, it fails on null.
- [ ] **Condition completeness.** If the condition handles status A and B, what happens for C, D and E?
- [ ] **Boolean logic.** Is `!(a && b)` written as `!a || !b`, not `!a && !b`?

### Exception paths

- [ ] What exceptions can each called method throw? Trace into the callee. Are all of them handled?
- [ ] Does the catch block catch the right type? Does it catch too broadly and swallow exceptions that need different handling?
- [ ] After an exception is caught, is in-memory state (bean fields, controller state) consistent? Or does the user see a mix of before and after?
- [ ] If the exception is rethrown, is it wrapped in the right domain exception? Does the caller expect that type?

### Architectural layer

- [ ] **Wrong layer.** Is the fix where the error shows or where it starts? A null check in the conversion layer for input the service should validate is a band-aid.
- [ ] **Business logic in the wrong layer.** Is business logic in a controller or conversion class instead of the service?
- [ ] **Validation only in the UI.** Is input validated in the view or script but not on the server?
- [ ] **A simpler approach.** Would fewer changes, fewer files and less risk give the same result?
- [ ] **Error hidden, not handled.** Does the fix suppress an exception, return a default or log and continue when it should reject the input or tell the user?
