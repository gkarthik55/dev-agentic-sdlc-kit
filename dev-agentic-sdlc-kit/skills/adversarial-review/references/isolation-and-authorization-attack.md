# Isolation and Authorization Attack

## Phase 5: Multi-account and authorization attack

In a multi-tenant system, an isolation failure exposes one account's data to another. When the data is sensitive (personal, financial, health), the impact is severe. Treat every query, save and display as a possible cross-account leak.

### Account isolation

For every data access path in the changed code:

- [ ] **Query-level isolation.** Every select, update and delete filters by the account taken from the authenticated session, not from a request parameter or transfer-object field.
- [ ] **Lookup by ID is account-blind.** After a lookup by primary key, verify the entity's account against the session before use. A guessed or enumerated ID returns any account's data.
- [ ] **Lazy references are account-blind too.** A reference used for a key lookup has the same risk. If the referenced ID belongs to another account, the relationship crosses accounts.
- [ ] **Save path.** In the conversion to an entity, the account comes from the session, never from the transfer object. A crafted request could carry another account.
- [ ] **Delete path.** Before removal, the entity's account is verified against the session.
- [ ] **Background jobs.** A job carries and enforces the right account context. A job that processes several accounts in one batch is a cross-account risk.
- [ ] **Caches.** If the data is cached, is the cache keyed by account? Could one account's cached data be returned for another?

### Scope access inside an account

- [ ] **Scope filtering.** Queries that return user-visible records resolve the user's accessible scopes and filter by them. The user ID comes from the session, not a request parameter.
- [ ] **Record-access mode.** If users have modes (all, assigned only, none), every path enforces it: direct lookups, reports, exports and work lists, not only search.
- [ ] **Multi-scope user.** If a user belongs to scopes A and B, can the changed path return data from scope C?
- [ ] **Cross-scope relationships.** Can a record in scope A be linked to a record, program or staff member in scope B through the changed code? Should it be?

### Permission bypass

- [ ] **Server-side enforcement.** Action methods check the permission before they act. A render condition in the view is UI only and does not stop a crafted request.
- [ ] **Code consistency.** The permission code in the view matches the one checked in the controller action.
- [ ] **Dedicated permissions.** Soft delete and restore use their own permissions, not the general write permission.
- [ ] **New features have permission codes.** A feature without one is open to every authenticated user.
- [ ] **External users.** Features that expose records to external or partner users filter by consent.

### Data leakage

- [ ] **Error messages.** Do exception messages, validation errors or UI messages reveal data from another account, another record or the system's internals?
- [ ] **Log statements.** Do log messages include personal data or identifiers from other accounts?
- [ ] **Search results.** Could a search return results from another account because a filter is missing?
- [ ] **Exports and reports.** Does the output include data the current user should not see?
- [ ] **Integration payloads.** Do outbound payloads include data scoped to the wrong account?
