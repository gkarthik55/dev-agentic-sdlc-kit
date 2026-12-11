# Regression Scope

## Blast radius by changed class

| Class changed | Blast radius | Regression scope |
|---|---|---|
| Shared data-conversion class used by three or more features | High | Test every consuming feature, in both save and display directions. |
| Data-conversion class used by one feature | Low to medium | Test that feature's create, edit, display and import. |
| Service used by one feature | Low | Test that feature. |
| Service used by three or more features | High | Test every consuming controller and operation (create, read, update, delete where they apply). |
| Base class or shared entity superclass | Critical | System-wide smoke test. |
| Shared utility | Critical | It cannot be fully covered. Define a smoke test for the five most-used consumers. |
| Controller (UI backing bean) | Low | Test that page, its dialogs and its partial refreshes. |
| UI page only | Low | Test every interactive component on the page: buttons, partial refreshes, dialogs. |
| Database migration | Medium to high | Test the affected feature and verify data integrity. |

## Decision rules

```text
IF the changed class is a data-conversion class:
    test ALL features that use it
    test both display and save paths

IF the changed class is a service:
    test all operations that apply
    test all features that use this service

IF the changed class is a shared utility:
    flag as HIGH regression risk
    define a smoke test for the top five consumers

IF the change is UI only:
    regression is limited to that page's interactions

IF the change includes a database migration:
    verify the schema change
    verify existing data is not corrupted
    verify the feature works after the migration
```

Output: a regression scope statement and a list of regression test cases.

## Always-required regression tests

For any code change, include these for the affected feature:

| # | Test |
|---|---|
| R-01 | Create a new record and verify all fields save. |
| R-02 | Edit an existing record. Verify the changes persist and other fields are unchanged. |
| R-03 | Load an existing record and verify all fields show correct values. |
| R-04 | Open the feature page and verify it loads without error. |
| R-05 | If an import exists for the feature, run one and verify the data. |
| R-06 | Clear a previously saved optional field, save, reload, and verify it is null in storage. This tests the null branch of the save conversion. |

## Smoke test for any change

Run these five scenarios for any change. They cover the most common regression paths.

| # | Smoke test | What it catches |
|---|---|---|
| S-01 | Open the affected feature page. | Page-load errors, null errors on initialization. |
| S-02 | Create a new record with all required fields. | Save regressions, conversion bugs. |
| S-03 | Edit an existing record, change one field and save. | Partial-save and null-overwrite regressions. |
| S-04 | Open a record, change nothing and save. | Data loss on a no-change save. |
| S-05 | Navigate away, return and check the saved data. | Display regressions in the load path. |

## Regression hot zones

Some areas break repeatedly when adjacent code changes. Keep a short list for your project with these columns: zone, what breaks, and when to check it. Keep the list with the profile or a stack skill, and update it after each regression found in QA or production.

Zone types that commonly belong on the list:

| Zone type | What usually breaks |
|---|---|
| A record with optional links and a partial-save path | Linked IDs are silently set to null on a save that only changes other fields. |
| A list or search page with advanced filters | Filter state is corrupted, or the page fails to load after a filter is cleared. |
| An import that matches existing records | The wrong record is matched, or duplicates are created on re-import. |
| An import that maps fields | Values shift to the wrong field, or lookup codes are not resolved. |
| A workflow with state transitions | A record is stuck in the wrong state, or child items vanish after a transition. |
| The permission model | A user loses access, or gains access they should not have. |
| View-scoped or session-scoped UI state | Form data is lost between partial updates, or the second action fails. |
| A second-level cache | Stale data is shown after direct SQL updates or triggers that bypass the entity layer. Two persistence contexts in one request may also return an uninitialized lazy collection. |

If the changed code is near a zone on the project's list, add that zone's regression tests to the plan.

## Related-workflow map

When a fix changes Feature A, other workflows that use A's data may also be affected. Build a map for your project in this form and keep it with the profile or a stack skill:

| Changed feature | After a save, also test |
|---|---|
| A record that appears in a list view | The list view and its filters and sort order. |
| A record shown on a dashboard | The dashboard counts and the detail view. |
| A record included in a report or export | The report output and a printed or exported copy. |
| A record that triggers an alert or notification | The alert fires and clears under the right conditions. |
| A record sent to an external system | The outbound message or sync contains the new values. |
| A record that is also written by an import | The import does not overwrite what the fix preserves. |

For a change in an import pipeline, always verify that the imported data also displays correctly in the UI screens that show it.

If your project has no such map, ask the user which downstream screens, reports and integrations read the changed data.
