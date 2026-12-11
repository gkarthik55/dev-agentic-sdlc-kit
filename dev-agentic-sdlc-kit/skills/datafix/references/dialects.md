# PostgreSQL and Oracle

Confirm which database the script targets, and which version, before you write it. If the project uses both, write a separate script for each. Do not try to write one script for both. Set `"dialect"` in the validator's rules file (`postgresql` or `oracle`).

## What changes in a data-fix script

| Concern | PostgreSQL | Oracle |
|---|---|---|
| Start of the transaction | `begin;` | None. A transaction starts with the first statement. Do not write a bare `begin`: it opens a PL/SQL block. |
| End | `commit;` or `rollback;` | `commit;` or `rollback;` |
| DDL in the script | Transactional, so it rolls back. Still not allowed in a data fix. | **Commits implicitly**, so the rollback no longer protects the script. Never put DDL in a data fix. |
| Client autocommit | Check the tool. Some clients commit after every statement. | Check the tool. In SQL*Plus or SQLcl, `set autocommit off`. JDBC-based tools often autocommit by default. |
| Current time | `now()` (the transaction start), `clock_timestamp()` (the actual time) | `sysdate` (second precision), `systimestamp` |
| Date literal | `date '2026-01-31'` | `date '2026-01-31'` (a `date` also holds a time, so compare with a range) |
| Row limit in a check | `limit 5` | `fetch first 5 rows only` (12c and later) or `where rownum <= 5` |
| Boolean column | `true` / `false` | No boolean column before 23c. A `number(1)` or `char(1)` holds the flag, so write `= 1` or `= 'Y'`. |
| Empty string | An empty string is not null. | **An empty string is null.** `where col = ''` matches nothing. |
| Concatenation with null | The result is null. | Null is treated as an empty string. |
| Select with no table | `select 1;` | `select 1 from dual;` |
| Sequences | `nextval('seq')` | `seq.nextval`. Never draw from a sequence in an undo script, in either database. |
| Return the affected rows | `... returning id` | `... returning id into :var` (inside PL/SQL) |
| Procedure call | `call proc(args);` | `begin proc(args); end;` or `exec proc(args)` in SQL*Plus |
| Plan check | `explain <statement>` shows the plan without running it. `explain analyze` **runs** the statement. | `explain plan for <statement>` and then `select * from table(dbms_xplan.display)` show the plan without running it. |
| Names | Lower case unless quoted. | Upper case unless quoted. |

## Rules that hold in both

- One verification query before and one after, with an expected result in a comment.
- Guard every update on the current value, so a changed row is left alone.
- Count the rows the statement should touch and compare it with the count it reports.
- Do not rely on an implicit conversion between text and number or date. Use a typed literal.
- The rollback note and the executor instructions are the same.
