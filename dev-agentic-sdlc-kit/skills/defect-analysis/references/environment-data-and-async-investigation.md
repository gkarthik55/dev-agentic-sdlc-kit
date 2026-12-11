# Environment, Data and Background-Job Investigation

## Configuration versus code

| Signal | Likely cause |
|---|---|
| The bug appears in one account only | Configuration or data. |
| The bug appears in all accounts | Code. |
| The bug appeared after a configuration change | Check the configuration store for recent changes. |
| It works in one environment but not another | Compare configuration and data between environments. |

Find where the project stores account configuration and how it reads it at run time. Ask the user, or read the project's notes or stack skill if there is one, when you cannot tell.

## Cross-environment data comparison

When a feature works in one environment or account and not in another, the cause is almost always a data or configuration difference.

**Step 1: decide what to compare.** Which accounts and environments work, and which do not? Does the feature depend on account configuration?

**Step 2: compare account configuration.** If you have read-only database access, compare the relevant properties between a working and a broken account:

```sql
SELECT account_id, property_key, property_value
FROM account_property
WHERE property_key LIKE '%<feature keyword>%'
  AND account_id IN (<working-account-id>, <broken-account-id>)
ORDER BY property_key, account_id;
```

If you cannot query the broken environment, list the properties to check in "Verification Needed".

**Step 3: compare lookup data.** Dropdown and status features fail when a lookup entry is missing for the affected account:

```sql
SELECT account_id, code, description, soft_deleted
FROM <lookup_table>
WHERE account_id IN (<working-account-id>, <broken-account-id>)
ORDER BY code, account_id;
```

A missing row for the broken account confirms a configuration issue, not a code bug.

**Step 4: compare entity state.** For corruption or unexpected values, read the audit fields:

```sql
SELECT id, last_entry_user, last_entry_time, last_entry_source, soft_deleted
FROM <table>
WHERE account_id = <account-id> AND id = <entity-id>;
```

`last_entry_source` shows which module last changed the record. `last_entry_user` shows whether it was a person or a system job.

**Step 5: compare migration state.** If the bug could be schema-related, check whether the same migrations were applied:

```sql
SELECT installed_rank, version, description, success
FROM <migration_history_table>
WHERE success = true
ORDER BY installed_rank DESC
LIMIT 20;
```

A migration present in the working environment and missing in the broken one explains a schema difference.

Table and column names above are placeholders. Confirm real names from the schema before you query. Queries are read-only.

Confidence cap: Medium when you can verify in one environment but not the broken one. Low when you cannot query either.

## Lookup (dictionary) investigation for account-specific bugs

- Each lookup entity stores values per account.
- A lookup method that returns nothing for an account because the entry is missing produces null display values or null failures downstream.
- Steps: identify the lookup entity involved (from the entity's relationship), verify the required entry exists for the affected account, compare against a working account.
- Confidence cap: Low for lookup-configuration bugs, unless you can read the data.

## Branch and environment mapping

Know which branch is deployed to which environment, so you can place a bug in time. A typical mapping:

| Branch | Environment | Purpose |
|---|---|---|
| Development branch | Test | Active development and merged PRs. |
| Main branch | Pre-production | The release candidate. |
| Release tags | Production | Tagged releases. |

Your project's mapping may differ. Ask or read the repository documentation. Then:

- A bug in pre-production but not in test was introduced between the development merge and the main merge.
- A bug in test was introduced by a recent PR. Check history on the affected files.
- Compare branches: `git log <dev>..<main> -- path/to/file`.

## Error propagation

```text
User action (view)
  → controller method
    → service call
      → the service throws
    → the controller catches it
      → logs the error
      → adds a user message
  → the user sees a generic message
```

A message like "Error loading list" means an exception was caught in the controller and a generic message was shown. The real error is in the server logs.

Silent data loss means no exception was thrown, but conversion or service logic silently nulled out fields. The user sees no error.

## Audit trail: tracing data changes

If entities carry audit fields (creation user and time, last-entry user, time and source):

1. Read the last-entry time. When was the bad change made?
2. Read the last-entry source. Which module made it (an import, a profile screen, a billing job)?
3. Read the last-entry user. A person, or a system account?
4. If the source is an import, an import likely overwrote the data.

## Background and scheduled jobs

When data appears, disappears or changes without a user action, the cause is usually a scheduled job or background processor. They run as a system user, so the last-entry user shows a system account.

Typical job kinds: scheduled imports, notification batches, retry queues for failed inbound records, rules that fire on a timer, and queued background executors. Find your project's list in the stack skill or by searching for schedule and asynchronous annotations.

Triage approach:

1. Read the entity's last-entry source and user. A system account or an "import" source points at a job.
2. Compare the last-entry time with known job windows (nightly imports, hourly jobs).
3. Search the background-worker logs for that time window.
4. If the change correlates with an import window, check the scheduler and the import service.
5. If it correlates with a rules run, check the rules service and the relevant rule file.

Common background-job bugs:

- **Silent failure.** An exception inside an asynchronous method is swallowed. The caller never sees it. Look for empty catch blocks.
- **Stale data overwrite.** An import reads data, processes slowly, and writes back, overwriting a user's concurrent edit. Check whether the entity is versioned.
- **Wrong context.** A job builds its own caller context with a system account or tenant. If it processes data for several accounts but uses the wrong account, data crosses accounts.
- **Partial processing.** A job processes 100 records, fails on record 50, and has already committed the first 49 (if each is in its own transaction). No user sees an error.

Confidence cap: Low for timing bugs. You can identify the job and its code path, but you cannot observe execution timing or a race without runtime logs.

## Rules-engine bugs

Rule bugs are opaque from code reading alone. You can find the rule area but cannot tell if the logic is right without understanding the rule file.

Suspect a rules issue when the ticket says a condition should trigger an action and does not, when notifications or triggers do not fire, or when "the rule used to work."

Where to look: the rule files, the rule-execution service, the condition (`when`) and action (`then`) clauses.

Confidence cap: Medium. You can find the rule file but cannot verify runtime facts without logs.
