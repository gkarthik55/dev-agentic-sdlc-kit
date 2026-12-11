# RCA Effectiveness by Bug Type

Knowing where analysis from code reading works, and where it needs human support, sets realistic expectations and prevents false confidence. Classify the bug at step 0.

## Will produce a correct RCA (high single-pass accuracy)

| Bug type | Why it works | First search target |
|---|---|---|
| A conversion nulls a field (data disappears after save) | A clear pattern: find the null overwrite and cite the line. | The feature's save conversion. |
| A lookup code is not resolved (the raw code is displayed) | One method to find: the display conversion lacks the lookup. | The display conversion. |
| A missing null check causes a null failure | The stack trace points at the line. | The class and method from the trace. |
| A regression (a recent PR broke it) | History plus a diff on the affected file gives a deterministic answer. | The history of the affected file for the last two weeks. |
| Duplicate and related-ticket clustering | A keyword search is deterministic. | Tracker queries. |
| A field is not set on save | Trace controller, service, conversion and find where the field is dropped. | The save conversion. |
| An import field-mapping bug | Import services are usually well structured. | The field-generation and mapping methods. |
| A named query returns wrong data | Read the query and check the WHERE clause. | The entity's named queries. |
| Permission denied unexpectedly | Role annotations and permission models are searchable. | The security annotations on the controller. |

For these, you must find and paste the actual code before you conclude. Take as many tool calls as needed. Do not settle for "probably this area." If two targeted searches fail, something is wrong with your search target. Re-evaluate step 2.

## Will produce a hypothesis only (medium confidence)

| Bug type | Why it is limited | What to do | Cap |
|---|---|---|---|
| Production data corruption | You cannot query production to verify. | Identify the likely code path and say "requires production data verification." | Medium |
| Account-specific configuration | You cannot read per-account configuration. | Note it is account-specific and list the properties to check. | Low |
| A multi-step workflow bug | It needs tracing across many files and may exceed context. | Identify the workflow chain and flag which step needs manual tracing. | Medium |
| Cache staleness | You cannot verify cache state. | Identify the cache usage and recommend an invalidation check. | Low |
| View-state corruption in a UI framework | You cannot reproduce the UI state. | Identify the scoped bean and its state fields. | Medium |
| A UI component's state bug | Component state exists only at run time. | Find the component configuration and check for identifier conflicts. | Medium |
| Second-level cache issue | You cannot see cache contents. | Identify cache annotations on the entity and recommend a cache-clear test. | Low |
| An integration event failure | You cannot observe delivery or the other system's response. | Identify the handler and state "requires integration log verification." | Medium |

For these: find the code area (file, class, likely method), state what you can and cannot verify, list the runtime checks a developer should do, and do not inflate confidence because you found related code.

## Cannot produce a reliable RCA (low confidence)

| Bug type | Why it fails | What to do |
|---|---|---|
| A race condition or concurrency | You cannot reproduce the timing. | State "suspected concurrency issue" with the code area. Recommend a thread-safety review. |
| A visual UI rendering bug | You cannot see it. | Find the view and the controller. Label it "needs visual verification." |
| Performance or slow queries | No query plans, no performance logs. | Identify the query. State "requires query plan analysis." |
| Intermittent failures | You cannot reproduce them. They may depend on environment or timing. | Identify possible causes. Label all as hypotheses. |
| Background job timing | You cannot observe scheduler order. | Identify the job method. Recommend log analysis. |
| Browser-specific rendering | You cannot test in a browser. | Identify the view and styles. State "requires browser testing." |
| A memory leak or out-of-memory error | It needs heap analysis. | Identify large collections or unclosed resources in code. |

## Rules by category

```text
IF the bug is in "cannot produce a reliable RCA":
  - Set confidence to Low.
  - Label it "Hypothesis: requires manual investigation".
  - Spend at most two targeted code searches to identify the code area (file, class, method).
  - Do not spend more iterations on exact execution paths or timing. That needs runtime analysis.
  - Report the code area at Low confidence with specific runtime checks for the developer.

IF the bug is in "will produce a correct RCA":
  - You must find and paste the actual code before you conclude.
  - Take as many tool calls as needed. Accuracy is the priority.
  - If two targeted searches fail, re-evaluate your search target.

IF the bug is in "hypothesis only":
  - Find the code area.
  - State what you can verify and what you cannot.
  - List the runtime checks a developer should perform.
  - Do not inflate confidence.
```
