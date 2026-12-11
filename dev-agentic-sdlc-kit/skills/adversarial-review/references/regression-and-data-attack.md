# Regression and Data Attack

## Phase 3: Existing functionality and regression

The most dangerous defects are often not in the new code. They are in existing code that now behaves differently because of the new code.

### Callers and consumers

For every modified method, class, service and database operation:

- [ ] Search for all callers. List every call site.
- [ ] For each caller: does it still work with the changed behavior?
- [ ] If the signature changed (parameters, return type, exceptions): are all callers updated?
- [ ] If the return value changed (now nullable, an empty list instead of null, an exception instead of null): does every caller handle it?
- [ ] If a default or fallback changed: do callers depend on the old default?

### Shared component impact

| Shared component | Attack question |
|---|---|
| Data conversion class | Does a change in the save or display conversion affect other features that use the same class? |
| Service | Does a change in a shared service method break a feature that calls it with other parameters or in another context? |
| Entity or mapping | Does a changed annotation, new column or altered relationship break existing named queries, other entities that reference it, or cache behavior? |
| Utility or helper | Does the change break callers that depend on the previous behavior? How many callers are there? |
| Base class | Does a change in a base controller or base service affect every subclass? |
| View template or include | Does a change in a shared fragment affect every page that includes it? |
| Lookup or configuration | Does the change assume a lookup entry or setting exists for every account? |

### Behavioral change detection

- [ ] Read the pre-change version of each changed file (from the parent commit or a diff against the target branch).
- [ ] For each changed line: what behavior existed before, and does any other feature depend on it?
- [ ] For changed conditions: does the else branch still fire when it should?
- [ ] For changed exception handling: does the new handling affect callers that expected the old type or behavior?

### Operation coverage

If the PR changes one operation, check the related ones.

| Changed operation | Also check |
|---|---|
| Create | Update, delete, soft-delete, search, list, export, import, duplicate detection. |
| Update | Create, delete, soft-delete, search results, list display, audit trail. |
| Delete or soft-delete | Restore, search (are deleted records excluded?), referential integrity, cascade behavior, audit. |
| Search or filter | Sort, pagination, export, count, performance on large data sets. |
| Display | Save (does the displayed value round-trip?), print, export. |
| Import | Manual create (same validation?), export (round trip?), duplicate handling. |
| Permission change | All protected operations still enforce the new permission. |

### Regression scenario template

```text
REGRESSION RISK: [title]
Existing feature affected: [feature]
Call site: [file:line of the caller that may break]
Previous behavior: [what the caller expected]
New behavior: [what the caller now gets]
Scenario: [step-by-step conditions that trigger the regression]
Impact: [what the user sees, what data is affected]
Evidence: [code showing the dependency]
```

## Phase 4: Data and database attack

Challenge the change from a data-integrity view. Real systems hold years of accumulated data: records created under old schemas, old code versions and old business rules.

### Data assumptions

For every query, save, update or delete in the changed code:

- [ ] **Nullability.** Does the code assume a column is not null? Check the entity mapping and the actual schema. Production may hold nulls in columns the current UI requires.
- [ ] **Uniqueness.** Does the code assume a value is unique? Is there a database constraint, or only application logic? Production may hold duplicates from before the constraint.
- [ ] **Referential integrity.** Does the code assume a referenced record exists? What if it was soft-deleted, deleted or never created?
- [ ] **Format.** Does the code assume a valid email, phone or date? Legacy data may hold free text in structured fields.
- [ ] **Volume.** Does the code assume a small result set? A query that returns 10 rows in test may return 100,000 in production.

### Transactions and persistence

| Attack vector | What to check |
|---|---|
| Transaction boundary | Is the whole operation atomic? If two saves must succeed together, are they in one transaction? If they are in separate transactions, what happens when the second fails after the first committed? |
| Partial commit | If a loop processes 10 items and item 5 fails, are items 1 to 4 committed or rolled back? Is the user told which succeeded? |
| Rollback side effects | After a rollback, does in-memory state (view or session state, controller fields) still show the rolled-back data? Will the user see "saved" data that was discarded? |
| Concurrent modification | If the entity is versioned, what happens when two users save at once? If not, the last write wins silently. Is that acceptable? |
| Orphan creation | Does the change create child records without linking them to a parent? If the parent save fails, do the children stay as orphans? |
| Cascade behavior | Does a cascade-all or orphan-removal setting cause unintended deletes when a collection is replaced instead of modified in place? |
| Duplicate creation | If the save is retried (double click, refresh, background retry), does it create a duplicate? Is there a uniqueness check or an idempotency guard? |

### Queries

For every query and lookup in the changed code:

- [ ] **Missing account filter.** A lookup by primary key is account-blind. A guessed ID returns any account's data.
- [ ] **Missing soft-delete filter.** Does the query exclude soft-deleted records where it should, and include them where it should (audit views)?
- [ ] **Missing scope filter.** For user-facing queries, are results limited to the user's accessible scopes?
- [ ] **Join correctness.** Is an inner join used where an outer join is needed, silently dropping records with no matching key?
- [ ] **Pagination.** Could the query return an unbounded number of rows?
- [ ] **N+1.** Is a query executed in a loop? Is a lazy collection read outside its transaction?
- [ ] **Repeated execution.** Does the same query with the same parameters return the same result? Could another thread's uncommitted write affect it?

### Migrations and schema

If the PR includes migration scripts:

- [ ] **Existing data compatibility.** Does the script assume columns are not null when production has nulls, or values are unique when production has duplicates?
- [ ] **Large table impact.** On tables with millions of rows, does the change lock the table? Should an index be built without blocking?
- [ ] **No rollback.** Schema changes are hard to undo in production. What is the recovery plan?
- [ ] **Ordering.** Must the script run before the new code is deployed? What happens if the code deploys first?
- [ ] **Objects outside the repository.** Does the change break audit triggers or similar objects that live only in the database?
