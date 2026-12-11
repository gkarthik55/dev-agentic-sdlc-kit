# Workflow Test Rules

## When one changed method has several callers

Add one regression case for every caller whose behavior can differ. Do not repeat identical cases when the caller, the data state and the expected result are the same.

## When the change saves data

Include:

1. Save the intended valid change.
2. Submit invalid, missing or cleared data when the changed behavior can affect validation or persistence.
3. Reload the record and confirm the saved state.

## When the change affects account isolation, permissions or soft-deleted records

Include the relevant boundary case:

- The correct account versus another account or an account-specific configuration.
- An allowed user versus a denied user.
- An active record versus a soft-deleted record.

## When the change affects an integration, an import or asynchronous processing

Include one input-to-output case and one safe-failure or invalid-input case. Verify the resulting data or downstream state where you can access it.

## Permission role checks

| Role test | What to verify |
|---|---|
| Minimum permitted role | Can reach the feature and the action completes. |
| One role below the minimum | Access is denied with the correct message, not a server error. |
| Administrator role | Full access is confirmed. |
| Read-only role, if one exists | Can view but cannot save or delete. |

## Configuration-driven behavior

1. Identify which accounts set the property explicitly and which use the default.
2. Test an account with the property enabled.
3. Test an account with the property disabled.
4. Test an account with no explicit value.
5. Check whether a change to the property takes effect immediately or needs a restart. Note which.
