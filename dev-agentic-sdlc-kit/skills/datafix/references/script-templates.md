# Script Templates

Starting shapes. Prefer the closest earlier script for the same kind of fix, usually attached to its ticket, over these abstract templates. A reviewer who knows the earlier script reads your version against it.

Placeholders: `<tenant_id>`, `<record_id>`, `PROJ-123`. Replace every one with a real, verified value. A script with a placeholder left in it is a DRAFT and not runnable.

Table and column names are examples. Confirm the real schema first.

## Shape 1: correct a column value

```sql
-- ============================================================
-- Datafix: PROJ-123 - Correct <column> on <table> record
-- Date: YYYY-MM-DD
-- Author: <name>
-- Environment: <environment>
-- Support case: <case>
-- ============================================================
-- Record <business id> = <table>.id <record_id>.
-- <How the row was identified and why it is unambiguous.>
--
-- Rows the script will UPDATE:
--   <table>.<column>  before: <old value>   after: <new value>
-- Scope boundaries: <what is deliberately not touched>

begin;

-- Before: expect 1 row, <column> = <old value>
select id, <column> from <table>
where id = <record_id> and tenant_id = <tenant_id>;

update <table>
set <column> = <new value>,
    modified_source = 'PROJ-123'
where id = <record_id>
  and tenant_id = <tenant_id>
  and <column> = <old value>;      -- guard on the current value: updates 0 rows if it changed
-- Expect: 1 row updated

-- After: expect 1 row, <column> = <new value>
select id, <column>, modified_source from <table>
where id = <record_id> and tenant_id = <tenant_id>;

-- If the above verification queries return unexpected results, run rollback; instead of commit;
-- Only run commit; if the results are as expected.
commit;
```

## Shape 2: soft delete

```sql
begin;

-- Before: expect 1 row, deleted = false
select id, deleted from <table>
where id = <record_id> and tenant_id = <tenant_id>;

update <table>
set deleted = true,
    deleted_at = now(),
    deleted_by = <account_system_user_id>,
    delete_reason = '<reason>',
    modified_source = 'PROJ-123'
where id = <record_id>
  and tenant_id = <tenant_id>
  and deleted = false;
-- Expect: 1 row updated

-- After: expect deleted = true, deleted_by = <account_system_user_id>
select id, deleted, deleted_at, deleted_by from <table>
where id = <record_id> and tenant_id = <tenant_id>;

-- If the above verification queries return unexpected results, run rollback; instead of commit;
-- Only run commit; if the results are as expected.
commit;
```

## Shape 3: hard delete (last resort)

Before you write it, record the row's **full column values in the header comments**. Without them an undo script cannot be written.

```sql
-- Full row captured before delete (needed for UNDO):
--   id = <record_id>, <col1> = <v1>, <col2> = <v2>, ... creation_user = ..., creation_time = ...

begin;

-- Before: expect 1 row
select * from <table> where id = <record_id> and tenant_id = <tenant_id>;

-- Preserve the audit trail: stamp the ticket before the delete.
update <table>
set modified_source = 'PROJ-123'
where id = <record_id> and tenant_id = <tenant_id>;

delete from <table>
where id = <record_id>
  and tenant_id = <tenant_id>;
-- Expect: 1 row deleted

-- After: expect 0 rows
select count(*) from <table> where id = <record_id> and tenant_id = <tenant_id>;
-- Child tables: expect 0 rows still referencing <record_id>
select count(*) from <child_table> where <fk_column> = <record_id> and tenant_id = <tenant_id>;

-- If the above verification queries return unexpected results, run rollback; instead of commit;
-- Only run commit; if the results are as expected.
commit;
```

## Shape 4: call an existing procedure

When the application's database holds a tested procedure for the operation, call it. Do not reimplement it. Review the call arguments, and check the header shape block reports `0 direct writes`.

```sql
begin;
-- Before: <selects that show the current state>

call <procedure_name>(<arg1>, <arg2>, ...);
-- Expect: <what the procedure does, in one line>

-- After: <selects that show the new state and that child rows are gone>
commit;
```

## Shape 5: undo

See `undo-bulk-and-backfill.md`. An undo script is a separate file named `<TICKET>-UNDO.sql`.

## Shape 6: bulk or multi-row

See `undo-bulk-and-backfill.md`. It adds a row budget, tiered updates and a one-row pilot.

## Checks common to every shape

- Resolved IDs are inlined as integers, with a comment on how they were resolved.
- Every write has the account filter and a guard on the current value.
- The audit-source column is set to the ticket key on every update.
- Before and after selects bracket the writes.
- The executor note about `rollback` is present.
- No statement is there without a comment that says what it asserts, if the earlier script did not have it.
