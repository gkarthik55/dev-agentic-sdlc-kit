# Runtime Diagnostics During Testing

Watch the system while you run a scenario. Silent failures never reach the UI.

## Pre-test setup

| Check | Action |
|---|---|
| Correct deploy applied | Confirm the deploy action matches the change type. If unsure, ask the developer. A wrong deploy means the change is not loaded and the results are meaningless. |
| Browser cache cleared | Hard-refresh or clear the cache before you test any template, style or script change. |
| Clean session | Log out and in again when you test role or permission changes. A stale session gives misleading results. |
| Migration applied | If the ticket includes a schema migration, confirm it was applied before you test. |

## Application log monitoring

Keep the application log open and following new lines for the whole session.

| Log signal | What it means |
|---|---|
| An error after a save action | A silent exception occurred. The UI may say "saved" while the data did not persist correctly. |
| A lazy-loading error | An entity was accessed outside its transaction. Data may be null or incomplete. |
| An optimistic-lock error | A concurrent modification conflict. |
| A constraint violation | A duplicate key or a null in a required column. |
| A null-pointer error in application code | An unhandled null. Data may have been dropped silently. |
| Any new warning or error that was not there before the change | An unintended side effect. |

**Rule:** if a log error appears during a scenario, even when the UI shows success, the scenario has not passed. Investigate the log error first.

## Browser console

Open the developer console before the session and keep it visible.

| When | What to look for |
|---|---|
| On page load | Script errors during initialization. |
| After every save or asynchronous action | Script errors from partial page updates. |
| After a dialog opens or closes | Errors in dialog setup or teardown. |

**Rule:** any red error in the console during a scenario means the run is not clean, even if the page seems to work.

## Network inspection

For every save or asynchronous action, inspect the response to see what the server returned.

| Check | What to verify |
|---|---|
| Response status | Success. A server error or client error is a failure. |
| Response body | The expected regions are in the partial-update response. |
| No error block in the response | A validation or server error can arrive as a partial response and not show in the UI. |
| Request payload | The right field values were submitted. This catches fields that do not bind correctly. |

How to inspect a partial-update response:

1. Open the network tab of the browser's developer tools.
2. Perform the save or asynchronous action.
3. Find the request (same page URL, POST method).
4. Open its response.
5. Look for error or redirect elements. They indicate failures that may be invisible in the UI.

## Troubleshooting

| Problem | Action |
|---|---|
| Behavior is unchanged although the fix is present | Confirm with the developer which deploy action was applied. If it was wrong, apply the right one and retest. |
| You cannot tell the blast radius | Read the changed file and search for every caller of the changed method. |
| A test fails unexpectedly | Read the logs first. The real error is almost always there, not in the UI message. |
| Data does not save | Query storage (read-only) to verify the state. Do not trust the UI display. |
| A display shows the wrong value | Check the load or display conversion, not the save path. |
| The fix works alone but not in the full flow | Suspect transaction boundaries, view state or session state. Check the logs. |
| A regression in an unrelated feature | A shared service or conversion class was changed. Widen the regression scope. |
| It passes locally but fails in QA | Compare account configuration between the two environments. |
