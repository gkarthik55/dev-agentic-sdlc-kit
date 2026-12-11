# Research: Schema Queries (PostgreSQL and Oracle)

The queries are PostgreSQL unless a section says Oracle. All queries are read-only. Replace `<schema>` and `<table_name>` with real names. Table and column names in these examples are placeholders. Confirm the real ones before you rely on a result.

If a copy of the live database is available (a test or snapshot environment), the tables are usually the same but may sit in another schema name. Write the schema name explicitly in the queries below. A copy answers schema questions. It does not tell you whether a given live record exists.

## Column names and types

```sql
select column_name, data_type, is_nullable
from information_schema.columns
where table_name = '<table_name>'
order by ordinal_position;
```

## Check for the key audit, account and soft-delete columns

Adjust the column names to your project's conventions. Skip the ones your schema does not have.

```sql
select column_name
from information_schema.columns
where table_name = '<table_name>'
  and column_name in ('<account_column>', '<audit_source_column>', '<soft_delete_flag>', '<soft_delete_user>', '<soft_delete_date>');
```

## Foreign keys: use the catalog, never the information schema

The information-schema views for constraints (`constraint_column_usage` and its relatives) list only tables owned by the current role. A read-only role owns none, so they return **zero rows**, and every table looks unreferenced. They can report zero foreign keys to a table that the catalog shows 21. An empty result from the information schema means nothing.

Foreign keys the target table points at:

```sql
select c.conname, a.attname as column_name,
       fcl.relname as foreign_table, fa.attname as foreign_column
from pg_constraint c
join pg_attribute a  on a.attrelid  = c.conrelid  and a.attnum  = c.conkey[1]
join pg_class fcl    on fcl.oid     = c.confrelid
join pg_attribute fa on fa.attrelid = c.confrelid and fa.attnum = c.confkey[1]
where c.contype = 'f' and c.conrelid = '<schema>.<table_name>'::regclass;
```

This lists the first column of each key. For composite keys, inspect `conkey` and `confkey` in full.

Child tables that point at the target (what a delete would break):

```sql
select cl.relname as child_table, a.attname as child_column, c.conname
from pg_constraint c
join pg_class cl    on cl.oid = c.conrelid
join pg_attribute a on a.attrelid = c.conrelid and a.attnum = c.conkey[1]
where c.contype = 'f' and c.confrelid = '<schema>.<table_name>'::regclass;
```

Then count the rows in each child table that reference the target ID. A child table can exist with zero referencing rows: several foreign keys can point at a table while none references the row being removed.

```sql
select count(*) from <child_table> where <child_column> = <target_id>;
```

## Sample existing data

```sql
select * from <table_name> where <relevant_filters> limit 5;
```

Always include the account filter. Do not copy personal data from the result into your report.

## Audit history of a row

If the project keeps audit tables that store the row after each change, read the history of the target row. Look for earlier values of the audit-source column. They show every ticket that already touched the row, and catch a duplicate fix.

```sql
select * from <audit_table>
where <primary_key_column> = <target_id> and <account_column> = <account_id>
order by <audit_time_column>;
```

## Triggers and generated values

```sql
select tgname, pg_get_triggerdef(oid)
from pg_trigger
where tgrelid = '<schema>.<table_name>'::regclass and not tgisinternal;
```

Triggers can set audit columns, copy rows to audit tables or modify data on write. Know what fires before you write a script.

## Sequences and defaults

```sql
select column_name, column_default
from information_schema.columns
where table_name = '<table_name>' and column_default is not null;
```

An undo script re-inserts rows with their original keys. It never draws from a sequence.

## Oracle equivalents

Use the `ALL_` views. The `USER_` views show only the connected schema, and the `DBA_` views need privileges a read-only account lacks. Oracle stores unquoted names in upper case.

Columns and types:

```sql
select column_name, data_type, nullable
from all_tab_columns
where owner = '<SCHEMA>' and table_name = '<TABLE_NAME>'
order by column_id;
```

Foreign keys the target points at, and child tables that point at it:

```sql
-- the target's foreign keys
select c.constraint_name, cc.column_name, r.table_name as foreign_table
from all_constraints c
join all_cons_columns cc on cc.owner = c.owner and cc.constraint_name = c.constraint_name
join all_constraints r   on r.owner = c.r_owner and r.constraint_name = c.r_constraint_name
where c.constraint_type = 'R' and c.owner = '<SCHEMA>' and c.table_name = '<TABLE_NAME>';

-- child tables that reference the target
select c.table_name as child_table, cc.column_name as child_column, c.constraint_name
from all_constraints c
join all_cons_columns cc on cc.owner = c.owner and cc.constraint_name = c.constraint_name
join all_constraints r   on r.owner = c.r_owner and r.constraint_name = c.r_constraint_name
where c.constraint_type = 'R' and r.owner = '<SCHEMA>' and r.table_name = '<TABLE_NAME>';
```

Triggers on the table:

```sql
select trigger_name, triggering_event, status
from all_triggers
where table_owner = '<SCHEMA>' and table_name = '<TABLE_NAME>';
```

Sample with a row limit: `select * from <table> where <filters> fetch first 5 rows only;` (12c and later) or `where rownum <= 5` (earlier).
