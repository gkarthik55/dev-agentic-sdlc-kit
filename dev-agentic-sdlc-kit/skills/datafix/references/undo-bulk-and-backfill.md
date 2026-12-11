# Undo Scripts, Bulk Fixes and Backfills

## Authoring an undo script

When a fix must be reversible, write a **separate** script named `<TICKET>-UNDO.sql`. Set the audit-source column to `'<TICKET>-UNDO'` on every row it touches.

- **The before-verification asserts the state the original fix left behind,** not the original state. For example: `-- Expect the shipment record <id> does not exist`.
- **Re-insert deleted rows with their ORIGINAL primary key.** Never draw from a sequence. Preserve the original creation user, time, time zone and source columns. Only the last-modified columns reflect the undo.
- **Restore by nulling all the soft-delete columns together:** `deleted = false, deleted_at = null, delete_reason = null, deleted_by = null`.
- **Restore literal captured values** (`date '2025-12-31'`, `timestamp '2025-12-31 17:06:25.437 +00:00'`), not values derived at run time.

**Therefore, in any fix that hard-deletes a row, record the row's full column values in the script's comments before you delete it.** Without them an undo cannot be written. This step is mandatory.

To restore from audit tables instead, build the undo from the audit rows. The audit tables store the row after each change, so the row just before the bad change is the state to restore.

## Bulk and multi-row fixes

For anything beyond a handful of rows, require these elements:

1. **A row budget in the header.** Per-category counts and a per-step estimate that sums to the total, plus the count deliberately left untouched.
2. **The matching rationale in prose,** including which column you rejected and why. For example: match on the column recording when the import ran, not on a business date that may be backdated.
3. **A link to the code fix that prevents recurrence,** or an explicit note that none exists.
4. **Tiered updates, each re-filtering on the target predicate** (for example `and invoice_id is null`). That makes steps order-safe and idempotent, and a later tier cannot overwrite an earlier match.
5. **A deterministic tiebreaker** wherever you pick one row per group, so the result is reproducible: `distinct on (...) ... order by (coalesce(end_date,'9999-12-31'::date) - start_date) asc, id asc`.
6. **Explicit handling, or an explicit no-op, for soft-deleted rows.** For example: "There are 0 soft-deleted rows of this kind. No separate statements are needed."
7. **An after-verification that counts `where modified_source = '<ticket>'`** to confirm exactly what this script touched.
8. **Judgement-dependent heuristics presented as commented options with a loud guard,** not silently chosen:

   ```text
   -- >>> CHOOSE ONLY ONE OPTION. Comment out or delete the other. <<<
   ```

9. **A one-row pilot first.** Pick a row verified to match the full script's predicate and representative of the set (one row in each target table). The full script differs only in its WHERE clauses. Confirm the result in the database and in the UI before you run the rest.
10. **Know which direction is risky.** Moving a start date later can strand earlier activity. Check for status changes, movements and assignments that start before the new date.

## Backfill after a code fix

When a defect wrote bad data and a code fix has shipped, the data fix repairs the backlog.

- **Mirror the fixed code's expression exactly,** and cite its file and line. Stay byte-identical even where a simpler form gives the same result today.
- **Regression check.** Count affected rows created after the fix shipped. Zero proves it is a bounded backlog and not a live leak.
- **Temporal check.** Confirm the source rows were not edited after the target rows were generated, so today's value equals what the fixed code would have produced at the time.
- **Guard the deliberately excluded set.** Add an after-query that expects exactly N untouched rows. If it returns 0, the exclusion filter was dropped, so roll back.
- **Already transmitted?** If rows already carry a report or transmission identifier, the bad data has been sent to another system. The data fix corrects stored data. Whether to resend is a business decision. List it as an open question.
- **The undo addresses rows by primary key,** because after the fix they no longer match the original predicate. Restore the original audit-source value.
