# Multi-Path, Validation and State-Transition Review Patterns

These patterns come from multi-commit failure cycles in which structurally incomplete PRs passed review and caused cascading test failures. Apply them to any PR that involves validation, error reporting, state transitions or several code paths.

## 1. Parallel code paths: divergence check

**Trigger.** The PR adds a code path that must produce the same output as an existing path, for example a long-input path next to an existing short-input validation path.

**Check.**
1. Identify every path through the feature for the same class of input.
2. For each pair of paths: do they call the same validators (length, format, security)? Do they use the same limits and fallback defaults? Do they produce error messages in the same format?
3. Is there a test that asserts: same input, both paths, same output?

**Comment template (`[BLOCKER]`).**
> This PR adds Path B but Path A already existed. I see no cross-path consistency test showing that both paths produce identical error messages for the same field violation. Two paths built independently drift apart when either is patched. Please add a test that asserts equal messages for the same input.

## 2. Content-based filter versus identity-based filter

**Trigger.** Filter or de-duplication logic that matches on string content to decide whether to include an item, for example `if (!msg.contains("exceeds max length"))`.

**Check.**
1. Does the condition check the string content or the field identity (a key, an enum, an object)?
2. Can two different scenarios produce a string that matches by accident?
3. If the wording changes later, does the filter silently break?

**Pattern.**

```text
// Wrong: content-based, fragile
if (!msg.contains("exceeds max length")) { combined.append(msg); }

// Correct: identity-based, robust
boolean isDuplicate = msg.contains(LENGTH_ERROR_MARKER)
        && oversizedKeys.stream().anyMatch(key -> msg.contains("Field " + key + " "));
if (!isDuplicate) { combined.append(msg); }
```

**Comment template (`[MAJOR]`).**
> This filter uses substring matching as a proxy for field identity. It will drop messages for any field whose label contains that substring, and it breaks silently if the wording changes. Please replace it with a check against the set of field keys.

## 3. Validator interface symmetry

**Trigger.** The PR changes one validator in a family (adds a `maxLength` parameter to the text validator) but not its peers (email, phone, date).

**Check.**
1. Do all validators in the category accept the same parameters?
2. Do they all run the same kinds of checks (length, format, security)?
3. If one changed, were all peers updated?

**Comment template (`[MAJOR]`).**
> The text validator now accepts `maxLength` and checks length, but the email and phone validators have no `maxLength` parameter. Length violations for those fields are silently missed on any path that uses them. Please add `maxLength` to the peers.

## 4. Status field used as a technical discriminator

**Trigger.** A new or changed `isX()` method, or an `if (status == Y)` check, that gates a non-trivial path (enabling full edit, routing to a correction workflow).

**Check.**
1. Can a record reach this status through more than one actor or mechanism? For example, "invalid" can be set by the validation engine or by staff for a business reason.
2. If yes, should both actors trigger the same behavior?
3. If not, a secondary discriminator is needed: a technical field set only by the system.

**Pattern.**

```text
// Wrong: status alone is ambiguous
return record.getStatus().equals("Invalid");

// Correct: status plus the technical cause
return record.getStatus().equals("Invalid") && "FAILED".equals(record.getValidationStatus());
```

**Comment template (`[BLOCKER]`).**
> `isFailedRecord()` checks only the status, but that status can be set by the system and by staff for business reasons, and the two need different handling. The check must also verify the technical validation status so it identifies system-caused failures only.

## 5. Transition function completeness

**Trigger.** A method named like `transitionFromXToY()` or `markAs{Status}()`.

**Check.** After the call, does the record have everything a valid record in the new state needs?

- Is the status updated? (Usually yes.)
- Are all data fields written with the corrected values?
- Are technical flags from the old state cleared?
- Is metadata preserved (links, origin, external IDs)?
- Do the UI and list views show the corrected values, not only the new status?

**Comment template (`[BLOCKER]`).**
> `transitionFromFailedToNew()` updates only the status column. The record will show "New" in the list, but the field values stay null or stale because they were never written to the entity. This is a half-complete transition. Please replace it with a full save that writes the corrected data to every column.

## 6. Implicit preconditions on save paths

**Trigger.** A new or changed save path that writes directly to an entity.

**Check.**
1. What does this path assume? For example, "all values are within column limits".
2. Does the assumption hold for every caller, including correction workflows, partial saves and retries?
3. If a value is still invalid (21 characters in a 20-character column), what happens? A constraint failure that rolls back all fields in the transaction? Silent truncation? A skipped field?

**Pattern.**

```text
// Wrong: unconditional entity write fails if any field is still invalid
entityForm = true;  doSave();

// Correct: defer the entity write for invalid records
entityForm = !wasFailedRecord;  doSave();
// the entity write happens only after ALL validations pass
```

**Comment template (`[BLOCKER]`).**
> Setting `entityForm = true` unconditionally routes the save through the entity write path. For invalid records being corrected step by step, some values may still violate column limits. The whole transaction then rolls back and no field is saved. Please save only to the draft store until all validations pass.

## 7. Error message format as a contract

**Trigger.** New validation messages, or changed merging or de-duplication of messages from several validators.

**Check.**
1. Is the format a constant or a structured object, not an inline literal in several places?
2. If several paths produce messages that are merged or de-duplicated, do they use the same format?
3. If part of a message is used in filter logic elsewhere, is that part a named constant?

**Pattern.**

```text
// Wrong: the literal is repeated in the producer and the filter
validator.fail("Field X exceeds maximum length of 500");
if (!msg.contains("exceeds maximum length")) { ... }

// Correct: one constant
public static final String LENGTH_ERROR_MARKER = "exceeds max length";
validator.fail("Field X " + LENGTH_ERROR_MARKER + " 500 (actual: 600)");
if (!msg.contains(LENGTH_ERROR_MARKER)) { ... }
```

**Comment template (`[MAJOR]`).**
> The message text is inlined in both the validator and the filter. If the wording changes, the filter silently stops working. Please extract it to a shared constant.

## 8. The "after correction" paths

**Trigger.** A correction or edit workflow for records in a failed, invalid or error state.

Trace all four:

| Path | Scenario | What to verify |
|---|---|---|
| Happy correction | The user corrects all invalid fields and saves. | The entity is fully populated, the status becomes valid, and the lists show the correct data. |
| Partial correction | The user corrects some fields but not all. | The corrected fields are saved, remaining errors still show, the record stays invalid, no data is lost. |
| Re-fail | The user saves a value that still violates a constraint. | No unhandled exception. An error message shows. The record stays invalid. |
| Post-correction edit | The user opens a corrected (now valid) record and makes a routine edit. | The record stays valid. Correction and transition logic does not run again. The edit saves normally. |

Ask: "Walk me through what happens when the user opens this invalid record, corrects the phone number and leaves the first name too long. Is the phone number saved? Does the first name error still show? Does the record stay invalid?"

If any of the four paths is not handled, flag it as `[BLOCKER]`.

## 9. Tests for multi-path validation features

In addition to the standard test checklist:

- [ ] **Boundary tests** at N, N-1, N+1, null and empty on every length-limited field.
- [ ] **Cross-path consistency test:** the same input through both paths gives identical messages.
- [ ] **Filter isolation test:** an item that should be excluded is, an item that should be kept is, and an item with overlapping content but a different identity is not excluded by accident.
- [ ] **Error accumulation test:** a submission with violations across several fields and validator types produces all expected errors. None is dropped.
- [ ] **Partial correction test:** saving a record with some fields still invalid gives a save result, not a transaction rollback.

**Comment template (`[MAJOR]`).**
> This PR changes the error-merging logic but has no isolation test for the filter. I cannot verify correctness without a test that checks (1) a message for a field already in `oversizedKeys` is excluded, and (2) a message for a field not in `oversizedKeys` is kept, even if its text contains the same substring.
