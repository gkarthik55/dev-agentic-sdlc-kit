# Evidence and Confidence Rules

For the general discipline (understand first, compare approaches, root cause gate, convenient fixes) apply `00-engineering-discipline` in the `engineering-principles` skill. During analysis only, two of its gates are mandatory: understand before acting, and the root cause vs symptom check. The rest apply when you move from analysis to proposing a change.

## Absolute rules

1. Read the full ticket (description and every comment) before you search code.
2. Search for related and duplicate tickets before you conclude.
3. Read the actual source before you state any root cause.
4. Paste real code lines, with the file path and line numbers, in the root cause section.
5. If the report contains no real code from the repository, confidence cannot be High.
6. If you cannot find explaining code after two attempts, write "Unable to verify in code. Manual investigation needed." and set confidence to Low. An attempt is a search driven by a specific hypothesis (for example "the conversion nulls the field" or "an entity callback overwrites the data"). One grep command is not an attempt.
7. Never invent class names, method names, table names or line numbers.
8. Never state a root cause based only on the ticket description.
9. If a stack trace is given, start from the last application frame, not the first.
10. If the bug is in the UI, search the view first, then trace to the controller.

## Confidence levels

| Confidence | Criteria | Label in the report |
|---|---|---|
| High | You read the actual code, it directly explains the bug, and you can cite the file, method and line numbers. The ticket had enough information. | Root Cause |
| Medium | You found the right area and the pattern matches, but could not verify the exact execution path, or the ticket lacked reproduction steps. | Probable Root Cause |
| Low | You infer from patterns or the description without reading the specific code, or the bug type is one that cannot produce a reliable RCA. | Hypothesis |

## Confidence caps

Confidence cannot exceed these maximums. Check each condition individually.

| Condition | Maximum |
|---|---|
| No code snippet in the report | Medium |
| No steps to reproduce | Medium |
| Concurrency, timing or intermittent behavior | Low |
| Account-specific behavior and you cannot read the account's configuration | Low |
| Needs runtime state (cache, session, background job) | Low |
| No stack trace and no error message | Medium |
| A production issue with no log evidence reviewed | Medium |
| The root cause cites only the ticket description, no code | Low |
| Cross-environment bug that you can verify in only one environment | Medium |
| Cross-environment bug that you cannot verify in either environment | Low |
| A rules-engine bug where runtime facts cannot be verified | Medium |

## Search strategy (generic)

A stack skill or the project's notes, if any, add a map from feature names to packages. Without one, search from the symptom:

| Symptom | Where to search first |
|---|---|
| Data disappears after save | The save conversion in the feature's conversion class. |
| Wrong value displayed | The load or display conversion, or the controller method that loads the data. |
| Error on an action | The controller method bound to the action, then the service it calls. |
| Import bug | The import service and its field-mapping and matching methods. |
| Search, filter or work-list bug | The filter conversion and the query-building code. |
| UI not updating or partial render | The view's refresh and render attributes. |
| Lazy-load error | The lazy fetch mapping on the entity and the transaction boundary. |
| Permission denied or access error | The role annotations on the controller method, then the permission model. |
| Data changed without a user action | Scheduled and background methods and the job schedulers. |
| Large files (about 50 KB or more) | Search for the method name inside the file first, then read that section. |

## Log investigation

Before code search, when it applies:

- A generic UI error ("Error saving", "Error loading list"): the real exception is in the server logs.
- A production ticket with no stack trace: the logs may be the only source of the exception.
- Application servers rotate logs. List the log directory first and search the current file and the most recent rotated files.
- Search by correlation ID when the ticket gives one.
- Check how far back log retention goes before you claim an error signature is new.

## Stack trace parsing

- Read from the bottom up.
- Find the last frame in the application's own packages. That is the entry point.
- An exception in a conversion class: the bug is in data transformation.
- An exception in a service class: the bug is in business logic.
- A lazy-loading error: an entity was read outside its transaction.
- An optimistic-lock error: a concurrent modification.
- A persistence exception with a constraint violation: a duplicate or a null in a required column.
- A wrapper exception: unwrap it. The inner exception is the real cause.

## Self-review gate

Before you present the report, check every item:

- [ ] The root cause section contains real code read from the repository. If not, confidence is not High.
- [ ] Every code claim has a file path and a method.
- [ ] I referenced only the project's real schema location, not an obsolete or legacy one.
- [ ] I searched for related tickets.
- [ ] Confidence matches the evidence I gathered and respects every cap.
- [ ] Low confidence is labelled "Hypothesis".
- [ ] There is a "Verification Needed" section.
- [ ] Facts and assumptions are separate. Assumptions are labelled.
- [ ] I considered framework pitfalls if the bug involves save, load or display.
- [ ] I checked the view if the bug is in the UI.
- [ ] I checked entity lifecycle callbacks that could silently change data.
- [ ] I checked database triggers on the affected table.
- [ ] I checked recent migrations on the affected table.
- [ ] If the code looks correct but the bug is real, I worked through the non-code sources list.
- [ ] I checked logs if the bug is a generic error or a production issue.
- [ ] I evaluated the escalation triggers and stated the recommendation in the header.
- [ ] I separated confirmed facts, hypotheses and unknowns.
- [ ] I took enough time. Accuracy is the constraint, not speed.

If any item fails, fix it before you present.

## When to say "I don't know"

- You searched at least twice and found no explaining code.
- The bug needs production data, logs or manual reproduction.
- The bug depends on account configuration you cannot read.

Never fill a gap with a plausible-sounding guess. Silence is better than a wrong answer.
