# Change-Type Minimum Tests

Choose only the rows that apply. Layer names differ by stack. Match each row to the nearest layer in your code.

| Change type | Minimum required tests |
|---|---|
| Data conversion (transfer object to entity and back) | Save data. Reload and display it. Clear an optional field, save, reload and verify it stays cleared. |
| Service | The main operation, invalid or empty input, and one affected caller or related workflow. |
| Controller | Page load, the main action, and a validation or error response. |
| UI page or component | Component visibility, the changed binding or action, and the partial refresh if it changed. |
| Database migration | The migration applies. Existing data stays valid. The affected feature works after the migration. |
| Configuration | Enabled behavior, disabled behavior, and an account-level override or the default, when they apply. |
| Permission | A permitted user succeeds. A non-permitted user is denied safely. |
| Import | Valid input. Invalid or missing required value. The resulting data displays correctly. |
| Query or report | An expected match, a no-match result, and account isolation and soft-deleted-record behavior when they apply. |
| Date or time logic | A normal date, a boundary date or time, and one existing-data regression case. See the permutations below. |
| Shared utility or base class | The main changed behavior and one representative existing consumer. Flag broader coverage as a risk. |

## Data conversion: mandatory scenarios

1. Create a new record and verify every field persists.
2. Edit an existing record, change only the field involved in the fix, and verify all other fields are unchanged.
3. Edit an existing record, change an unrelated field, and verify the fixed field is still preserved.
4. Save a record without changing anything. Verify no data is lost.
5. Save with the fixed field left blank. Verify null handling.
6. Load a record that was saved before the fix. Verify the display is not broken.

## Service: operations to cover

| Operation | Test cases |
|---|---|
| Create or update | Create new. Update existing. Update with null optional fields. Concurrent update when optimistic locking is used. |
| Search by criteria | Matching data. No match returns an empty result. A null criteria parameter. |
| Find by ID | An existing ID. A non-existent ID, to verify the missing-record handling. |
| Delete or soft-delete | The record is flagged as deleted and no longer appears in active lists. |

## Controller and page: interactions to cover

| Category | What to test |
|---|---|
| Page load | The page loads without error and shows the correct data. |
| Form save | Fill the form and save. Verify the success message and the stored data. |
| Validation | Submit invalid or missing data. Verify the validation message. |
| Partial refresh | Every action that refreshes part of the page updates the right region. |
| Dialogs | Every dialog opens and closes without state corruption. |
| Navigation | Back and Cancel reach the right page with no data loss. |
| Concurrent tabs | Open the same record in two tabs and save in one. Verify the second tab's behavior. |

## UI-only changes

| Category | What to test |
|---|---|
| Visibility | Render conditions work for every user role and data state. |
| Binding | Every changed binding reads and writes correctly. |
| Refresh targets | Every refresh target exists and updates. |
| Required markers | Required fields trigger validation when empty. |
| Conditional required | Fields that become required based on another field's value. |

## Database migration: what to verify

| Step | What to verify |
|---|---|
| Before | The existing data state in the affected tables. |
| Schema change | The new column, table or index exists. |
| Data migration | Existing rows have correct default values. |
| After | The full feature flow (create, edit, display) works. |
| Rollback | Note whether a rollback is possible. |

## Configuration: what to verify

| Scenario | What to test |
|---|---|
| Property enabled | Behavior matches the "enabled" state. |
| Property disabled | Behavior matches the "disabled" state. |
| Explicit account override | The account-specific value is respected. |
| No explicit value | The global default applies. |

## Date and time comparison changes

When a change alters how dates are compared, test every combination of the data's time component and the comparison cutoff.

Questions to answer first:

1. Does the compared data have a time component, or is it always midnight? Check how the value is set.
2. What cutoff does each caller pass? Always midnight (for example from a date picker), the current timestamp, or both?
3. Do private helpers perform the comparison? Read them. The diff may not touch them even if they hold the root cause.

Permutations to test:

| Combination | Why |
|---|---|
| Data has a time component, cutoff is midnight | The most common bug scenario. Verify in the database that the data is not at midnight before you run it. |
| Data has a time component, cutoff is the current time | The default path when no cutoff is given. |
| Data is at midnight, cutoff is midnight | Normal regression. It worked before and must still work. |
| Data is at midnight, cutoff is the current time | The standard path. |
| Several records on the same day with mixed times, one cutoff | The most recent record before the cutoff is selected. Same-day records are not deleted. |
| A backdated cutoff on a past day | Records from a later day count as "future" and are handled as designed. |

Always include a data-loss check: after any scenario where a date comparison can delete records, confirm in the database that records with the same date were not deleted.
