# Design Patterns

General design rules for layered business applications. Framework-specific rules live in the stack skills named by `conventions.stacks` in the profile, if any. Read those too.

## Layer ownership

```text
Presentation:   display, bindings, rendering and refresh behavior
Controller:     UI state, action orchestration, user-facing validation outcome
Service:        business rules, transaction boundary, authorization-aware workflow
Conversion:     transformation between transfer objects and entities,
                including explicit clearing of optional fields
Entity:         persistence mapping and lifecycle behavior
Migration:      schema changes and controlled data changes
```

The names differ by stack. The rule does not: fix behavior at the layer that owns the rule. Do not compensate downstream when the origin can be corrected safely.

## Data and security

- Every query and write path on shared, multi-tenant or multi-account data must keep the data isolated per tenant or account.
- Decide for each query how soft-deleted, archived or inactive records are treated: excluded, included, or valid historical data.
- Take the identity and tenant from the authenticated session, not from a value in a request or transfer object.
- Plan server-side permission checks for sensitive actions. Hiding a control in the UI is not a check.

## Persistence and transactions

- Look a record up with a method that returns nothing when it is missing if its existence is uncertain. Use a lazy reference only when the key is guaranteed to exist.
- A schema change needs a migration plan, compatibility with existing data and a rollback consideration. Also consider nullability, defaults, audit behavior and sequence or identity alignment.
- Never modify a migration that has already been applied. Add a new one.
- Put each migration in the correct environment folder or location for your project's convention.
- Confirm table names, column names and foreign keys from the entity mappings or the migration scripts. Do not infer them from code names.
- A change to a save flow can affect outbound events, imports, audit records, caches and transaction rollback behavior. Check each.
- For optional foreign-key fields, design both the set path and the clear path. A missing null branch leaves stale data behind.

## UI and workflow

- Trace the binding, the action, the service call, the conversion and the persistence together.
- If server-side state is reloaded, identify which parts of the page must refresh.
- Treat validation and error messages as a contract when several paths merge or de-duplicate them. Define the format up front.
- Audit every parallel path that does the same work: UI save, import, asynchronous job, correction and re-save.

## External systems

- Do not assume an outside system enforces a rule your data depends on. If your system needs a constraint, your system enforces it.
- Define what happens when the outside system is slow, unavailable or returns unexpected data.
