# Script Standards

## Comment header

```text
-- ============================================================
-- Datafix: PROJ-123 - Brief description
-- Date: YYYY-MM-DD
-- Author: [name]
-- Environment: [target environment]
-- Support case: [case number if available]
-- ============================================================
```

- The author is the current user's name. Ask if unknown. The profile's `datafix.header_fields` can supply it.
- The date is the generation date, `YYYY-MM-DD`.

## Statement rules

- Wrap all operations in one transaction: `begin; ... commit;` in PostgreSQL, and statements followed by `commit;` in Oracle (see `dialects.md`).
- Include a verification `select` **before** and **after** the fix.
- After the "after" verification queries, include:

  ```text
  -- If the above verification queries return unexpected results, run rollback; instead of commit;
  -- Only run commit; if the results are as expected.
  ```

- Lowercase SQL keywords, table names and column names.
- Do not quote numeric values (IDs, the account ID). They are numeric columns.
- Do not prefix tables with a schema unless the fix spans schemas. If it does, prefix every reference.
- Include the account filter in the WHERE clause of every UPDATE and DELETE where the schema has an account column and the table has it.
- Never UPDATE or DELETE without a WHERE clause.
- Respect soft-delete patterns. Do not hard-delete unless explicitly required.
- Note expected row counts in comments where possible.

## Header narrative

Reviewers read these scripts without database access. The header is the review artifact: a reviewer should be able to approve or reject without running a query. Include, in this order:

1. **ID resolution.** "Record <n> = id <n>." Then how the target was identified and why it is unambiguous ("the only invoice on the order with an attachment", "matched the ticket's wording; 1 of 55 candidates").
2. **Script shape.** The statement counts (below).
3. **Rows the script will delete.** Table and IDs, one line each. Include tables with `0 rows`, so a reviewer knows they were checked and not forgotten.
4. **Rows the script will update,** in a **separate block** from the deletes, **with each changed column's before and after value.** Audit triggers usually store the row *after* each change, so a value is recoverable only if an earlier audit row exists. If the erroneous save is the only audit row, the original value is lost. The header is then the only record an undo can rely on.
5. **Scope boundaries.** What is deliberately not touched, with IDs: older records, sibling rows, out-of-scope children.
6. **Deviations and judgement calls.** Why a procedure was used over a manual delete, a ticket versus database discrepancy, anything a reviewer would otherwise flag.
7. **Reversal.** Which audit tables carry the deleted rows.

### Script shape block

State how much of the script mutates data and how much only verifies it. Reviewers read a 180-line script very differently once they know that 12 of its statements are read-only.

```text
-- SCRIPT SHAPE (verified with validate_datafix.py --stats):
--   1 procedure call: <procedure_name> (the only mutation)
--   0 direct update/delete statements
--   12 verification selects (5 before, 7 after), all read-only
--   148 lines total, 85 of them comments
```

Generate these numbers. Never hand-count them:

```bash
python scripts/validate_datafix.py --stats <script.sql>
```

It reports writes by verb, procedure calls with line numbers, verification selects, tables written, and the comment and total line counts. Split the select count into before and after yourself. If the header disagrees with `--stats`, the header is wrong.

**Add the block first, then run `--stats` again and correct it.** The block is itself about nine comment lines, so adding it changes the line counts and the line numbers the tool reports. Statement counts are stable. Line numbers and line totals are not. Always finish by running `--stats` and reconciling.

A shape of `0 direct writes, N selects` is a strong signal for procedure-based fixes: every mutation is inside the procedure, so reviewing the script means reviewing the call arguments, not the SQL body.

### Never mix updates into the delete inventory

If one list is headed "Rows the procedure will remove" and contains a line such as:

```text
--   plan.attachment_id      <plan_id> -> set to null
```

a reader can take it as "set the plan's ID to null". That is reasonable, since every neighboring line names a row being deleted. The ID is the WHERE key. `attachment_id` is the column. Keep DELETE and UPDATE in separate blocks, and for a column-level update, spell out the statement:

```text
-- Rows the procedure will UPDATE (no plan row is deleted):
--   plan  -- the row WHERE id = <plan_id> keeps its id; only its
--            attachment_id COLUMN changes, from <attachment_id> to null.
--   In SQL terms:
--       update plan
--       set attachment_id = null, modified_source = 'PROJ-123'
--       where id = <plan_id> and tenant_id = <tenant_id>;
--   <plan_id> is the WHERE key that identifies the row. It is never
--   itself set to null.
```

Rule: whenever a header line reads `<table>.<column>  <id> -> <value>`, rewrite it. Name the row, the column and the value separately.

### Comments are free. Extra SQL statements are not.

A verbose header is wanted. Extra SQL statements are still not. They are different things, and conflating them confuses reviewers. When a reviewer sees a block of unexplained `union all` count queries that the earlier script did not have, they ask what they are for.

When you start from a prior or sibling script, which you always should, a reviewer reads your version against the one they already know. Every statement that was not there before is something they must account for. So:

- **Do not add a statement the prior script did not have** unless it asserts something specific and load-bearing.
- **When you do add one, say why in a comment directly above it.** For example: `-- Mandatory orphan check: must return 0 rows`. An unexplained new statement reads as padding. An explained one reads as diligence.
- **A `union all` count block across child tables is justified** when it proves child rows were actually removed, or that rows the client asked to keep survived. It is not justified as a general inventory dump.

Rule of thumb: if you cannot write the one-line comment explaining what a statement asserts, delete the statement.

### Cite evidence for load-bearing claims

Claims a reviewer cannot check themselves should say how you verified them. Examples of the right kind of statement:

- "Confirmed against the live database: the audit table shows earlier runs transitioning `attachment_id` to null, and no `plan` row has ever been deleted by any of the seven tickets that called this procedure."
- "The procedure selects `... where document_id is not null order by id desc limit 1`, which resolves to a single upload only. Confirmed by running that exact predicate against the live database."

Also record **expected but harmless follow-on behavior**, so a later reader does not mistake it for failure. For example, a customer re-uploading a corrected document regenerates the attachment and the upload report. That is expected after the fix.

## Validating a script

```bash
python scripts/validate_datafix.py <script.sql>            # one script
python scripts/validate_datafix.py --stats <script.sql>    # statement counts for the header
python scripts/validate_datafix.py --corpus <folder>       # a whole folder of past scripts
python scripts/validate_datafix.py --rules rules.json <script.sql>   # project-specific column and table names
```

The exit code is 1 on any error. It always checks: the transaction wrapper, before and after verification, a WHERE on every UPDATE and DELETE, no quoted numeric IDs, no DROP or TRUNCATE, and no sequence use in an undo script. Once you name the columns in a rules file, it also checks the schema conventions: the account filter on every UPDATE and DELETE (and in a subquery inside a write), the audit-source column set and matching the ticket, the deleting user and date on soft deletes, and an audit-source update before each DELETE.

The conventions are off until you switch them on, because column names differ in every schema. Set `dialect` to `oracle` for an Oracle script. The rules file is described in the script's docstring and in `scripts/rules.example.json`.

**A clean run does not mean the fix is correct.** It means no rule violation was detected. Logic, target-row selection and business intent still need review.

Run the validator over your past scripts (`--corpus`) when you adopt it. The failures it reports there are usually real. A common recurring miss, once the account column is configured: a child-table UPDATE keyed only on a parent ID with no account filter, even though the child table has the column.
