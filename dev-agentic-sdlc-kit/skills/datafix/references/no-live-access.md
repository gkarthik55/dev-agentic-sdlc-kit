# Writing a Script Without Live Database Access

Most of the datafix workflow needs no database: the ticket, the kind of fix, the clarification rules, the template, the header and the validator all work offline. Live access is needed only to resolve IDs and current values. If you have no read access to the live database, split the ID-resolution step into a round trip with the user.

## The round trip

1. **Write a lookup script instead of running queries.** Put every SELECT the fix needs into one read-only script: business identifier to primary key, the target rows (order, invoice, note and so on), the deleting user, the current value of each column the UPDATEs will guard on, and the audit-history check. Give each query the account filter and a comment saying what to paste back: `-- Paste back: customer_id`. No `begin`, no UPDATE or DELETE, nothing that writes.
2. **The user runs it** with whatever live access they have, or hands it to someone who has it. The profile's `datafix.id_lookup` says how.
3. **Ask for IDs, counts and the guarded values only.** Never ask for names, dates of birth, note text or whole rows. They are sensitive and the script does not need them. For audit history, ask only for the ticket keys found in the audit-source column.
4. **Hard deletes.** The full-row capture needed for an undo (see `undo-bulk-and-backfill.md`) is a SELECT in the lookup script. The user pastes its output straight into the script's comments, not into the chat.
5. **Generate the script** with the pasted values inlined, lint it and present it as usual. In the header, record that the IDs came from a lookup run, and when: `-- IDs resolved by lookup script run <date>`.
6. **If a value is still missing,** leave its placeholder (`<customer_id>`) and label the script **DRAFT, not runnable**. Never fill a gap with a guess.

The lookup script is also the re-check that the edge-cases reference calls for: run it again right before execution and compare.

## Schema questions

Questions about column names, foreign keys, and whether a table has the account column go to a copy or test database if one is connected. See the research steps in `SKILL.md` and `research-schema-queries.md`. A copy has the same tables, but it is a snapshot. It confirms the schema. It does not confirm that a particular record exists.

## Lookup script shape

```sql
-- LOOKUP ONLY. Read-only. Run it, paste back the values named in the comments.
-- Do not paste names, dates of birth, note text or whole rows.

-- Paste back: customer_id
select customer_id from customer
where account_number = <account_number> and tenant_id = <tenant_id>;

-- Paste back: subscription ids and their end_date values
select id, end_date from subscription
where customer_id = <customer_id> and tenant_id = <tenant_id>;

-- Paste back: the ticket keys found here (earlier fixes on this row)
select distinct modified_source from audit_subscription
where id = <subscription_id> and tenant_id = <tenant_id>;
```
