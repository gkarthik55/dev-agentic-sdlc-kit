# Test Derivation Protocol

Run these steps in order when you derive tests from a ticket and a change.

## Inputs

| Input | Purpose |
|---|---|
| Ticket key | What broke or what is requested, the expected behavior, the affected accounts and any developer notes. |
| Commit hash, branch or diff | The exact list of changed files and lines. It removes guessing about what was modified. |

| Available | Effect on the plan |
|---|---|
| Ticket and diff | Full analysis. High confidence. |
| Ticket only | Infer likely changed files from developer notes or PR links, then search the code. Coverage is at best Partial until the changed files are confirmed. |
| Diff only | You can find the changed files and the blast radius. You cannot confirm the intended behavior. Scenarios may miss the real failure condition. |
| Neither | Do not proceed. Ask for at least a ticket key or a file name. |

## Step 0: Read the ticket

- Read the summary, the description and every comment.
- Identify what was broken or requested, the expected behavior and which accounts are affected.
- Find developer notes or implementation comments. They are the highest-priority leads.
- Extract any changed files named in PR links, comments or review attachments.
- Output one line: "Ticket summary: [what broke] in [feature] for [account scope]. Fix approach: [what changed, per developer notes]."

## Step 1: Read the changed code

This step is mandatory. You cannot derive complete scenarios without reading the change.

- With a commit, read the exact diff (`git show <commit>`). It is the definitive list of changed files.
- Without a commit, locate the files from PR links and comments. If still unclear, search for the feature's class names.
- For each changed file, read the full method body, not only the diff context.
- Also read the private helpers that the changed method calls, even when the diff does not touch them. A wrong comparison, a missing null check or a wrong filter in a helper is invisible in the diff and still decides whether the fix works.
- Identify the old behavior, the new behavior, the other callers, the null-handling changes and the branches added or removed.
- Output: "Changed behavior: [old] → [new]. Callers found: [list]. Risk area: low, medium or high."

## Step 2: Identify all entry points

A plan that tests one entry point is incomplete when the changed code has several callers.

For each changed method, find every caller:

- Search for the method name across the codebase.
- For a conversion method, find which services call it.
- For a service method, find which controllers or other services call it.
- For a UI change, find which actions are bound to the changed components.
- For a shared utility, the scope is very broad. Flag it for manual review.

Build an entry point matrix:

| Changed method | Called from | Test entry point |
|---|---|---|
| `Converter.toEntity()` | `FeatureService.save()` | Save from the UI form |
| `Converter.toDto()` | `FeatureService.findById()` | Load and display the record |
| `FeatureService.save()` | `FeatureController.onSave()` | The Save button |
| `FeatureService.save()` | `ImportService` | The import pipeline, if it applies |
| `FeatureController.load()` | Page load action | Opening the page |

## Step 3: Derive scenarios

For each entry point, write scenarios with the template below. Choose the categories from `scenario-categories.md`.

```text
ID: TC-01
Entry point: [page, endpoint or import trigger]
Precondition: [required data state, account, user role]
Action: [exact steps]
Expected result: [specific and measurable: stored data, UI display, message]
Data required: [the kind of record needed]
Regression risk: [Low / Medium / High]
```

## Step 4: Set the regression scope

Use `regression-scope.md`.

## Step 5: Map related workflows

Related workflows do not call the changed code but use the same data or the same user journey. For each ticket, ask:

1. Does a downstream workflow consume data this code produces, such as a list, a dashboard or a report?
2. Does an import or background job write the same data and possibly overwrite what the fix preserves?
3. Does a print, export or reporting feature read the same data?
4. Does an alert or trigger fire on the same data?
5. Does an external system receive the same data?

Add a workflow scenario for each "yes".

## Step 6: Define test data

For each scenario, name the data needed by type and state:

- The record, its linked records and its status.
- The user and role.
- Any dictionary or lookup values needed.
- Any account configuration property and the value it needs.
- The shape of an import file, when one is needed.

Do not use real personal or customer data. Describe it generically, for example "an existing record with two linked items".

## Step 7: Produce the report

Use `test-report-format.md` for large or high-risk changes, and the minimum template for small ones. Make sure that:

- Every scenario has a specific, measurable expected result.
- Every regression scenario is labelled "Regression".
- Every workflow scenario is labelled "Workflow".
- The coverage level is stated.
- Gaps and risks are named.
