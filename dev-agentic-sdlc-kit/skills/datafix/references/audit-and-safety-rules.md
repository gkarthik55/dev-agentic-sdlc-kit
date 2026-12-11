# Audit and Safety Rules

## Always on

These apply to every data fix in every schema:

- Wrap the script in one transaction, with a rollback path.
- Run a verification query before and after, each with an expected result.
- Never run `UPDATE` or `DELETE` without a `WHERE` clause.
- Guard every update on the current value, so the statement changes the row only in the state you inspected.
- Resolve every identifier against the database. Never guess an ID.
- Do not quote numeric IDs.
- Never include `DROP` or `TRUNCATE`. Do not put DDL in a data fix.
- Soft-delete in preference to hard delete. For a hard delete, capture the full row for an undo.
- Re-insert rows in an undo script with their original keys. Never draw from a sequence.

## Schema conventions

Many schemas add conventions on top: an account (tenant) column, an audit-source column that records which ticket changed a row, and soft-delete columns. **Ask which of these your schema has.** The sections below describe them with these example names: `tenant_id`, `modified_source`, `deleted`, `deleted_at`, `deleted_by`. Your names will differ. Put the ones that apply in a rules file for the validator (see `script-standards.md`), so it enforces them. A convention your schema does not have does not apply.

## Audit-source column (if the schema has one)

Any row with an audit-source column (default `modified_source`) must have it set to the ticket key (for example `'PROJ-123'`) on every UPDATE.

If such a row is being **deleted**, UPDATE the audit-source column **before** the DELETE. The audit trail then records which ticket caused the delete.

```sql
update target_table
set modified_source = 'PROJ-123'
where id = <record_id> and tenant_id = <tenant_id>;

delete from target_table
where id = <record_id> and tenant_id = <tenant_id>;
```

## Soft delete (if the schema has soft-delete columns)

When you soft-delete a record, the deleting user must be the account's system user ID. Look it up first, as a separate query, and inline the integer. Do not use a CTE or subquery in the final script.

```sql
-- The lookup. Table and column names are project-specific.
select user_id from users where username = '<system-user-name-for-the-account>';
```

```sql
update target_table
set deleted = true,
    deleted_at = now(),
    deleted_by = <account_system_user_id>,
    delete_reason = '<reason>',
    modified_source = 'PROJ-123'
where id = <record_id> and tenant_id = <tenant_id>;
```

Check the exact column names in your schema. A common near-miss is `delete_date` where the real column is `deleted_at`.

When you **restore** a record (in an undo script), null all of the soft-delete columns together, not only the flag: `deleted = false, deleted_at = null, delete_reason = null, deleted_by = null`.

## Resolving a business identifier to a primary key

Support cases give a business identifier (an account number, an order number). Tables reference the primary key. Resolve it with a query:

```sql
select customer_id from customer
where account_number = <account_number> and tenant_id = <tenant_id>;
```

Inline the resolved ID in the final script. Do not leave a CTE or subquery that resolves at run time. It is simpler and avoids run-time resolution surprises.

If the database is unavailable or returns nothing, ask the user for the ID. Always ask for the business identifier when the ticket involves customer records and it was not provided.

## Account filter (if the schema has an account column)

Every UPDATE and DELETE must filter on the account column (example: `tenant_id`) when the table has it. No exceptions. That includes:

- Child-table statements keyed on a parent ID (`where parent_id = ...`). This is the recurring miss.
- Subqueries inside a write. A subquery without the filter can cross accounts.

## Tables without audit columns or without an account column

Some tables lack an account column or an audit-source column. The validator's rules file lists them so the rule does not fire on them. Confirm each against the real schema before you add it to the list. Do not guess.

Tables that have **no audit table** (so a change cannot be recovered) need extra care: never delete from them. Set an inactive flag instead, and say so in the header.

## Data that spans schemas

If a record's data lives in two schemas (for example a main table and a values table in another schema), a soft delete or delete touches both. Match across schemas with the same keys. If the second table has no audit table, never delete from it. Set its inactive flag. Prefix every table with its schema in such a script.

If the identifiers are binary, encode them (for example as hex) in one query, then paste the hex literal into the second statement.

## Other rules

- A fix affecting more than ten records: flag it and confirm the count.
- A fix touching a core table directly (accounts, people, staff): warn that the application would normally raise outbound events and a direct fix raises none.
- A ticket saying "all clients" or "all records" with no bounded set: require explicit confirmation.
- Never generate a script that drops or truncates tables.
- Confirm soft delete versus hard delete whenever the ticket is ambiguous.
