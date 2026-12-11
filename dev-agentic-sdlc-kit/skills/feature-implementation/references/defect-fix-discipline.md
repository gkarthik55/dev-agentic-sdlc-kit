# Defect Fix Discipline for Complex Applications

These principles apply to every defect fix in a large, layered application. They address the failure modes that make fixes incomplete, regressive or misplaced. The procedure itself is in `evidence-gate-and-fix-layer.md`. Validation and state-transition patterns are in the `engineering-principles` skill.

## Before you touch any code

**Understand the whole problem.** The ticket says what a user saw, not necessarily what is broken. "Data disappeared" could mean a save failed, a reload returned stale data, or a display bug hides existing data. Each has a different fix. Know which one before you write anything.

**Trace the full call chain.** In a layered application the bug is rarely in the layer where it crashes. The symptom and the cause are often two layers apart.

**Find where the wrong state originates, not where it shows.** A null failure in a conversion class may come from the service passing unvalidated input. Fix at the layer that owns the rule.

**Read every path that touches the state.** If a field is set in four places and you fix one, the bug returns from the other three. Search for every setter, save path and status change.

## Before you choose a fix

**Write the problem statement first.** What is broken, why, what is correct, and which component owns the fix. If you cannot, investigate more.

**Generate multiple approaches.** The first one is usually a patch on the symptom. The second or third is often the real fix.

**Apply the simplest fix that fully solves the root cause.** In complex code the instinct is to over-engineer for fear of edge cases. Resist it. A small, targeted change with a clear reason is safer than a broad refactor. You can expand a small fix. You cannot easily shrink a large one after it merges.

**Ask whether the same bug can occur through another path.** If yes, the fix is incomplete. Widen it or document the remaining risk.

## During implementation

- **One change at a time.** Several simultaneous changes make a regression impossible to isolate.
- **Separate fixes from refactoring.** Mixing them makes review harder, regression tracking impossible and a simple fix risky.
- **Handle every null case.** Applications accumulate data over years. A field that is mandatory today may be null in old records. Never assume a field is populated because the current UI requires it.
- **Think about state that outlives a request.** Session-level and view-level state objects hold in-memory state that can drift from storage. A common bug: an action updates storage, the in-memory state is not refreshed, and the next action reads stale data. Verify the reload happens after every write.
- **Consider transaction boundaries.** A bug may only appear when two operations share a transaction, or when they span two. If a fix works alone but not in the application, transaction scope is the first suspect.

## Broader risks

- **Blast radius.** A utility, service or conversion class may have many callers. A change that is right for your case may break another. Check every call site before you change shared code.
- **Regression in related features.** Features share infrastructure: conversions, services, entities, base classes. A fix in one feature may break another that shares the code.
- **Schema changes are hard to undo in production.** A migration that adds or alters a column cannot be undone once applied. Treat it as the highest-risk part of a change. Verify types, nullability, defaults and effects on existing data.
- **External systems.** Never assume an outside system enforces a constraint your system needs. If your code needs a value to be valid, your code validates it.
- **Partial correction and invalid-state records.** Applications accumulate records in intermediate or invalid states. An edit flow must handle a user who corrects some fields and not others. A save path that assumes all fields are valid will fail or corrupt such a record.

## After the fix

- **State what you are not fixing.** Name related paths you chose not to touch, and why.
- **Check the temporary logging.** Before you remove debug logs, check they show the execution path you expected. If the output surprises you, stop and re-examine your assumption.
- **Say exactly what to test.** "Test the fix" is not enough. Give the steps that reproduce the original bug, the boundary cases, the related features that share the touched code, and the edge cases the fix assumes.
- **Say what you did not verify.** If you only tested with local data, say so. If a scenario needs data you cannot reproduce, say so. Honest uncertainty helps testers more than false confidence.

## Escalation when stuck

1. **First failure.** Re-read the original requirement. Confirm the problem definition is right.
2. **Second failure.** Stop. Do not try a third time with the same approach. State what you know, what you do not know and what you need. Diagnose the cause and try a fundamentally different approach.
3. **No explaining code after two searches.** State: "Unable to verify in code. Manual investigation needed."
4. **Conflicting requirements.** Flag the conflict. Do not pick one silently.
5. **The bug needs production data, logs or manual reproduction.** Say so.
6. **The behavior depends on account configuration you cannot read.** Say it cannot be verified without that access.

### Self-check before you declare done

- Did I quote the actual code that justifies my analysis?
- Did I cite a file path for every code claim?
- Did I check the change against the whole call chain?
- Are my statements facts or assumptions? Assumptions are labelled.
- Did I state the deploy action?
- Did I update the tracking file?

The full final check is the declaration checklist in `pre-merge-quality-gates.md`.

## The principle behind all of it

Understand before you act. In a complex application a fast wrong fix does more damage than a slow correct one. Precision matters more than speed.
