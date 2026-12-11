# Investigation Protocol

Run these steps in order. Do not skip a step. Do not conclude before step 8.

## Step 0: Ticket quality gate (before anything else)

Check that the ticket has the minimum information.

| Required information | If missing |
|---|---|
| Steps to reproduce, or at least a description of the action | Flag "Insufficient: needs reproduction steps" and continue with best effort. |
| Which account and environment | Assume "all" unless stated. Note the assumption. |
| An error message or observable behavior | If it only says "X does not work", search the feature's controller error handling first. |
| A stack trace (for error tickets) | Search the logs for the pattern. Note "no stack trace available". |

### Support-originated tickets

Tickets that come from a support desk or another system have a different structure from internal defects.

- Trace the path from the original support ticket to the tracker ticket. The original often has reproduction steps the tracker ticket lacks.
- They often involve production data, so confidence is often capped at Medium: you cannot query production directly.
- The reporter may be an agent relaying a user's report. The real symptom may be paraphrased.

### Enhancement mislabeled as a defect

If the ticket describes behavior that matches no documented requirement or existing implementation (for example "field X should be required" when it was never designed as required), flag it: "Possible enhancement, not a code defect. Current behavior matches the implementation. Verify with the product owner." Set confidence to N/A and skip the code investigation.

### Decision

- Steps, error and account present: proceed normally.
- Description only, no steps: proceed, but cap confidence at Medium. You are guessing the trigger.
- A title only: check the comments. If still nothing, output "Insufficient information for triage" and list what is needed.

### Reproduce locally when feasible

If the ticket has clear reproduction steps and the feature is available locally, try to reproduce before you read code. A reproduction gives you the real stack trace or log entry. Skip this for production-only data issues, account-specific configuration bugs, and cases that need data you do not have.

**Output:** "Ticket quality: [Sufficient / Partial / Insufficient]. [What is available and what is missing.]" Also classify the bug type with `rca-effectiveness.md`.

If the ticket has been through two or more fix cycles, read `multi-pass-failure-patterns.md` now and map the failure cycle before you read code.

## Step 1: Read the ticket

- Read the summary, the description and every comment.
- Extract the reporter, the account, the environment, and the feature area.
- Extract the version or release (fix version, affects version, or a mention in comments). Use it to narrow history searches in step 6.
- Extract file paths, class names or method names that developers mention. A developer's investigation notes are your highest-priority lead.
- Extract any stack traces and parse them at once (below).
- Write the problem statement: what is broken (symptom), why (cause, or hypothesis if unknown), the correct behavior, and the component that owns the fix.

**Output:** one paragraph with the issue, who reported it and the feature area.

### Stack trace decision tree

```text
1. Read bottom-up. Find the last frame in the application's own packages.
2. Name the class and method. That is the starting point for step 2. Do not guess.
3. Classify the exception:
   - Null failure: find what is null in that method.
   - Lazy-loading error: an entity was read outside its transaction.
   - Optimistic-lock error: a concurrent save. Check versioning.
   - Persistence constraint error: duplicate key, or a null in a required column.
   - Illegal-argument error: bad input to an argument check.
   - Wrapper exception: unwrap. The inner exception is the real cause.
   - UI framework exception: a lifecycle problem. Check the lifecycle phase.
4. Go to step 4 with the exact class and method.
```

## Step 2: Map to code

Priority order for choosing the search target. Use the first that applies.

1. A stack trace: the exact class and method. Stop here.
2. A developer comment that names a class: use it.
3. A UI bug (display, rendering, a field not showing): the view first, then the controller.
4. A save or data bug: the save conversion first, then the service.
5. An error on an action: the controller method, then the service.
6. An import bug: the import service and its mapping and matching methods.
7. A list or filter bug: the filter conversion and the query-building code.
8. A permission or access error: the role annotation on the controller method, then the permission model.
9. Data appeared, disappeared or changed without a user action: the scheduler or background job. See `environment-data-and-async-investigation.md`.
10. No clear indicator: use the project's feature-to-package map if there is one (a stack skill or the project's notes), or search the repository for the feature keyword in class and view names.

### Cross-feature tickets

When a ticket spans several features (for example an import creates a record that does not show in a list):

1. Trace the data flow across modules and find where the data crosses a module boundary when the bug appears.
2. The module that owns the bug is the one where correct input produces wrong output, not the one that supplied the input.
3. Search the receiving module first, then verify the sending module sends correct data.
4. If both look correct, the bug is at the integration boundary. Check the mapping between transfer objects and entities.

### View-first path for UI bugs

If the code does not explain a UI symptom, do not guess. Ask the user for: the browser console errors and warnings, the failing network request and response (or a HAR file), the DOM of the affected element, the rendered HTML, any partial-update (XHR) response body, and the exact field values at the time of the issue.

```text
1. Find the view: search for the feature name or page title in the view files.
2. Find the component: search for the field name or action method.
3. Read the binding (value="#{bean.property}" or action="#{bean.method}").
4. That bean and method are your controller target.
5. From the controller, trace to the service it calls.
```

This avoids the common mistake of searching the service first for a binding bug.

**Output:** "Primary search target: [package and class]. Source: [stack trace / developer comment / feature map / view trace]."

## Step 3: Search related tickets

Use the issue tracker (read) capability.

- **Exact match.** The exact error message or exception text, newest first.
- **Feature and symptom.** The feature name and a symptom keyword, for the last six months.
- **Code reference.** Any class or method name from the ticket.
- **Semantic search** for similar behavior in different words, if the tracker offers it.

Use keyword search for exact strings, error messages and class names. Use semantic search for symptom descriptions and duplicates with different wording. Run keyword search first, then semantic search if the first returns nothing useful.

After the search:

- If a related ticket is resolved, the fix may exist. Verify it is deployed: check the fix version and confirm it reached the affected environment. A fix merged to a development branch does not help a bug reported in production.
- If three or more related tickets are in the same area, flag a systemic or cluster issue.
- Check recently merged PRs that mention a related ticket key.
- Check open PRs that mention the ticket key. If one exists, note it and focus on whether it covers the full scope of the bug.

**Output:** a table of related tickets: key, summary, status, relation to this ticket. Or "No related tickets found after N searches."

## Step 4: Search code, first pass

### Step 4a: Check logs first, when it applies

Use the log search capability. It applies when:

- The ticket reports an error with no stack trace.
- The symptom is a generic UI message whose real exception is in the server logs.
- The issue was recently reproduced locally or in a test environment.

Follow `log-investigation.md`. Take the log locations from `diagnostics.logs` in the profile, and read only the environment the user names. If none is listed, ask where the logs are. Search by correlation ID if there is one. Otherwise search by feature keyword and error level for the relevant window. List the log directory first and search the current file and the latest rotated file. If a log search produces a stack trace, go to the decision tree and skip step 4b guessing.

### Step 4b: Search code

- Search the repository for the class and method from step 2.
- If the ticket names an operation (save, import, filter, display), search for that method inside the target class.
- **Read the relevant method in full,** not the whole file. Use a line range around the suspect area, typically 40 to 100 lines. For large files, search for the method name inside the file first.
- **Check for overrides.** If the class extends a base class, check whether a subclass overrides the method.
- **Check for interceptors and annotations** that change behavior: transaction attributes, role annotations, interceptors.
- **Output:** paste the real code with line numbers. If you find nothing, state exactly what you searched for and what came back.

### Navigating large files

| Bug type | Search for |
|---|---|
| Data disappears after save | The save conversion method in the feature's conversion class. |
| Wrong display value | The display conversion, or the controller method that loads the data. |
| Error on an action | The controller method bound to the action (search the view for the action name). |
| Import bug | The field-mapping, conversion and record-matching methods in the import services. |
| Filter or query bug | The find-by-criteria method or the native query construction in the service. |
| Permission issue | Role annotations and the permission model. |
| Lazy-load exception | The lazy relationship on the entity, and the method that reads it outside a transaction. |
| Partial UI update fails | The refresh attribute of the asynchronous component: does the target ID exist? |
| Form field not saving | The view binding. Does the setter exist, and is it called in the right lifecycle phase? |

### Multi-module trace

When one file is not enough, trace in this order:

```text
View → Controller → Service (interface and implementation, possibly in different modules)
  → Conversion → Entity mapping → Database (triggers, constraints)
```

Key rule: if a service interface is in one module and its implementation in another, the deployed implementation wins at run time.

## Step 5: Verify against the ticket (a gate)

You cannot go to step 7 without passing this step.

- Does the code from step 4 explain the reported behavior? If the ticket says "field X disappears after save", does the conversion actually overwrite X?
- If the ticket says "an error occurs", does the path have a condition that would throw?
- Check the framework's known pitfalls (a stack skill lists them, if you have one). Could lazy loading, a detached entity or a cache cause the bug and not explicit code?
- Check requirement alignment. If the code implements the behavior as designed and no requirement says otherwise, the ticket may be an enhancement.

**Decision:**

- Yes, the code clearly explains the bug: go to step 6 with High confidence.
- Partly, the area is right but the mechanism is unclear: continue with Medium.
- No: go back to step 4 with a different target, in this order:
  1. Another method in the same class.
  2. The view, looking at render, disabled and refresh attributes.
  3. The entity class, looking at lifecycle callbacks (pre-persist, pre-update, post-load).
  4. Database triggers on the affected table.
  5. Another class in the same package, such as the controller instead of the service.
- Each is a distinct hypothesis. After two hypotheses with no explaining code, continue with Low confidence and state "Unable to verify in code." Do not cycle through all five. Leave the rest for the developer.

### When the primary code looks correct

If the code looks right but the bug is clearly reproducible, check these non-code sources in order before you conclude:

1. Entity lifecycle callbacks that silently change values.
2. Database triggers on the affected table.
3. A second-level cache with stale data.
4. Another module writing to the same table. Read the audit field that records the last entry source.
5. Missing or misconfigured lookup (dictionary) data for the affected account. A missing entry returns null and causes null display values or failures.
6. Recent migrations that alter the table, constraints or triggers.
7. Inbound or outbound events from an integration that overwrite data or cause a rollback.
8. An enhancement mislabeled as a defect.

If none applies, report at Low confidence with: "Code logic appears correct. The bug may originate in [data state / account configuration / database trigger / cache behavior / external system]. Recommend checking: [specific items]." This is more useful than a generic "Unable to verify."

**Output:** "The code [does / does not / partly] explain the reported behavior because [reason, citing line numbers]."

## Step 6: Regression and recent changes

### Tier 1: quick history check (always)

For every ticket, run a history query on the files from step 4 for the last four weeks. Also check recent migrations on the affected table: search the migration history for the table name. A recent ALTER, a new constraint or a trigger change can cause the same symptoms as a code regression.

If there are recent commits, read the diff. If not, write "No recent changes to this area" and skip tier 2.

### Tier 2: full investigation (conditional)

Run it if any of these is true:

- Tier 1 found recent changes to the affected files.
- The ticket says "was working before" or "regression".
- The bug is reproducible in the pre-production environment (that environment holds the release candidate, so it implies a regression).
- Several accounts are affected, which suggests a code change and not configuration.

Actions: look for PRs merged in the last two to four weeks that touch the same files. Narrow the history to the release window if step 1 found one. Check whether the change modified method signatures, null handling or transaction boundaries.

**Output:** "Recent changes: [details]" or "No recent changes to this area."

## Step 7: Form the root cause

Use only the evidence from steps 4 to 6. Apply the confidence levels and caps from `evidence-and-confidence-rules.md`.

Rules:

- If you did not read code in step 4, confidence cannot be High.
- If you read only the ticket description, confidence is Low (hypothesis).
- Never state a root cause without a file path and a method.
- If several causes are equally likely, list them all with reasoning. Do not pick one arbitrarily.
- If the issue is account-specific, say whether it is likely configuration or code.
- If the cause could be framework behavior (lazy loading, cache, merge semantics), say so even when the code looks correct.
- If the code looks correct but the bug reproduces, do not default to "Unable to verify." State the non-code candidates and what to check. That is a valid Medium finding.

**Output:** the root cause statement with confidence and evidence.

## Step 8: Report

Use `report-format-and-examples.md`. Make sure:

- All evidence from steps 0 to 7 is included.
- The investigation section holds at least one real code snippet. Without one, the report says "Hypothesis" and confidence is Low.
- Confidence is prominent and the caps are respected.
- A "Verification Needed" section lists what a developer must confirm by hand.

### Escalation check

Before you finalize, evaluate the escalation triggers in `triage-checklist-and-priority.md`:

- Production data corruption: recommend the highest priority.
- A regression confirmed in the pre-production environment: at least high priority, and note the release-blocking risk.
- Three or more related tickets in the same area: flag as systemic and recommend a technical lead review.
- A recurring issue (fixed before and back again): flag for an architectural fix, not another patch.

State the recommendation in the report header table.

## Step 9: Save the analysis

Save the report to the single tracking file for the ticket, in `paths.tracking_dir`. Put all content, findings, progress and decisions in that one file. Do not create separate analysis files. For a batch, save one batch file named with the date. Update the file whenever an important finding or decision changes.

## Batch tips

When you analyse several tickets in one session:

- Group by feature area so code context carries over.
- Do the highest-priority tickets first, then those with data-loss indicators.
- Flag clusters: if three or more tickets trace to the same class or method, say so in each report and name the systemic issue.
