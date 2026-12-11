# Security Checks for Code Review

Use these checks to confirm that a change does not introduce a security flaw. Match each changed file to the categories below, run the checks that apply, and flag a failure as `[BLOCKER]` or `[MAJOR]` with the file and line.

Terms used here:

- **Account** means the unit of data isolation in the system: a tenant, customer, organization or workspace. If the system has a single account, skip category 1 and say so.
- **Scope** means a finer boundary inside an account: a team, a business unit, a project, an owner. If the system has no such boundary, skip category 2 and say so.

| If the change touches | Run |
|---|---|
| Services, repositories, queries on account-scoped data | Data isolation (D-1 to D-10) |
| Search, list, report or export features; record lookups | Record and scope access (S-1 to S-9) |
| Controllers, views, API endpoints, permission or role code | Permissions (P-1 to P-9) |
| Native queries, log statements, upload handlers, input validators | Input and data protection (I-1 to I-4) |
| Login flow, web configuration, session handling, cross-origin settings | Session and authentication (A-1 to A-3) |

One file can match several categories. Run all of them.

## 1. Data isolation between accounts

Every account-scoped record carries an account identifier. These checks make sure data never leaks across accounts.

First establish how the project enforces isolation: an automatic filter at the persistence layer, a database policy, or a predicate written by hand in every query. If isolation is not automatic, every query must carry the predicate. Find out how the authenticated account reaches the code.

| ID | Check | What to look for |
|---|---|---|
| D-1 | Queries include the account predicate | Every new or changed query on account-scoped data filters by account. Exceptions are reference tables that are genuinely shared across accounts. |
| D-2 | Lookups by ID validate the account | A lookup by primary key returns any account's data if you have the ID. After the lookup, check the entity's account against the session account before use. |
| D-3 | Save operations validate the account | Before persisting, the entity's account matches the session. Pay extra attention to update paths that load by ID, modify, then save. |
| D-4 | Conversion uses the session account | The entity's account is set from the authenticated session, never from a field in the transfer object. A crafted request can send another value. |
| D-5 | Search criteria use the session | Code reads the account from the session-backed source, not from a request-supplied value. |
| D-6 | No string-built SQL | New native queries do not build SQL by concatenation or string formatting with values that could come from user input. Helpers that expand server-resolved IDs into an `IN` clause are acceptable. |
| D-7 | Delete validates the account | Before removal, the entity's account is checked against the session. A delete by ID without that check can remove another account's data. |
| D-8 | Cross-account access is documented | If code intentionally reads across accounts (admin tools, integration processors, scheduled jobs), a comment gives the business reason. |
| D-9 | The session account cannot be changed | The session attribute that holds the account is written only at login or account selection. |
| D-10 | Background jobs scope to one account | Jobs and scheduled processors carry the correct account context and do not mix several accounts in one batch. |

Common mistakes:

- A query filters by record ID and forgets the account. It passes on a single-account test database and leaks across accounts in production.
- A conversion uses the transfer object's account because "it already has the right one". It does in the normal flow. A crafted request can send another value.
- A new finder copies the pattern of a method that is safe only because its callers always pass account-scoped input.

## 2. Record and scope access

Users can be limited to certain records: those they own, those of their team, those of their organization. These checks make sure users cannot see or change records outside what they are allowed.

| ID | Check | What to look for |
|---|---|---|
| S-1 | Search and list queries filter by access | Queries that return lists resolve what the user may access and use it as a filter. New list features follow the pattern of the existing ones. |
| S-2 | Single-record views verify access | When one record is loaded by ID for view or edit, the code verifies the user may access it. The check may be in the controller, the service or the query. Trace the full path. |
| S-3 | Save validates ownership | Before a save or update, the record is within what the user may change. Without it, a user can change another user's record by submitting a known ID. |
| S-4 | An access mode is enforced everywhere | If users have modes such as all, assigned only or none, every path that returns records checks it, not only search: reports, exports, dashboards and direct lookups. |
| S-5 | Access lookups use the session identity | The user ID passed to the access lookup comes from the session, not from a request parameter or transfer object. |
| S-6 | Access flags from other systems are checked | Data that arrives from an integration and carries a per-record access flag is checked before display or change. |
| S-7 | Wider-than-default traversal is justified | Calls that include inactive, archived or other normally hidden scopes have a documented reason. |
| S-8 | Report queries apply access rules | Report builders apply both account filtering and the record or scope filtering. |
| S-9 | Access enforcement is not disabled silently | Any code that turns off enforcement (for an integration processor, a migration, an admin tool) has a documented business reason. |

Common mistakes:

- A new report filters by account but forgets scope. The data is account-correct and scope-unrestricted.
- The access lookup takes its user ID from a form field or a URL parameter.
- Assuming the search layer already filtered. Each data path verifies on its own.

## 3. User permissions

Permissions are usually role-based, sometimes with per-user overrides.

| ID | Check | What to look for |
|---|---|---|
| P-1 | Action methods check permission on the server | Endpoints and controller methods that save or delete check permission before they act. A hidden button or render condition protects the standard page flow only. Read the method body. |
| P-2 | Administrator overrides are justified | New uses of a super-administrator flag are for legitimate overrides only. That flag typically bypasses every permission check. |
| P-3 | The view and the server agree | The permission checked in the view's render condition matches the one checked in the action method. A mismatch means the back end allows a different set of users than the UI suggests. |
| P-4 | New features have permissions | New pages, endpoints or tabs have a permission enforced on the server. A feature without one is open to every authenticated user. |
| P-5 | Permission checks are consistent | Inside a feature area that wraps permission checks in helpers, use the helpers, not direct calls. |
| P-6 | Destructive actions have their own permission | Delete, restore and similar actions use their dedicated permission, not the general write permission. A user can have write access without delete access. |
| P-7 | External users see only permitted data | Users of an external or partner type see only records they are entitled to (for example where consent was given). New features that expose records to them apply the same filtering as the existing ones. |
| P-8 | Overrides are respected | Code calls the central permission method, which handles per-user overrides. It does not read the role's permission fields directly. |
| P-9 | Service write methods know the caller | New public service methods that change data receive the caller context (account, user, permissions). A method that bypasses the pattern gives the service no way to verify who is calling. |

Common mistakes:

- A save button is hidden by a render condition, but the server method has no permission check.
- The general write check is used for a delete operation.
- Role permission objects are read directly, bypassing the override logic.

## 4. Input validation and data protection

| ID | Check | What to look for |
|---|---|---|
| I-1 | No sensitive data in logs | Log statements do not output passwords, national IDs, tokens, API keys or credentials. Look for variable names such as `password`, `ssn`, `token`, `secret`, `apiKey`, `credential` in log parameters. |
| I-2 | A sanitizer is not mistaken for enforcement | If the project's sanitizer or validation library only logs and returns the input (audit mode), new callers must not rely on it as a barrier. Note the limit in the review. |
| I-3 | User input is parameterized in queries | User-supplied values (search terms, filter values, request IDs) go through parameter bindings in both JPQL and native SQL, not string concatenation. |
| I-4 | File uploads are validated | Upload handlers validate content type, size and file name before processing. New handlers follow the validation approach of existing ones. |

Common mistakes:

- A debug log such as `log.debug("user={}, pass={}", user, pass)` added during development and not removed.
- A native query built with `"WHERE name LIKE '%" + term + "%'"`.
- An upload saved directly with no content-type or size check.

## 5. Session and authentication

| ID | Check | What to look for |
|---|---|---|
| A-1 | Login flow replaces the old session | If the change touches the login flow, the pre-login session is invalidated and a new one is created before the authenticated state is stored. Reusing it allows session fixation. |
| A-2 | Cross-origin settings have an explicit allow-list | If the change touches the cross-origin filter or its configuration, the allowed origins are listed explicitly. A filter with no configuration may allow every origin, depending on the library. |
| A-3 | Security response headers are present | If the change adds or edits response headers or filters, check that clickjacking protection, content-type sniffing protection and transport-security headers are set, in the application or at the infrastructure layer. If a PR says the infrastructure handles it, ask for confirmation. |

## Quick-reference checklist

Copy into your review notes and tick the items that apply.

- [ ] D-1 to D-10: account predicate, ID lookups, saves, conversion, search criteria, no string-built SQL, deletes, documented cross-account access, fixed session account, single-account jobs.
- [ ] S-1 to S-9: list queries, single-record views, saves, access mode, session identity, external flags, wider traversal, reports, enforcement not disabled.
- [ ] P-1 to P-9: server-side checks, justified overrides, view and server agree, new features have permissions, consistent helpers, separate delete permission, external users, overrides respected, caller identity.
- [ ] I-1 to I-4: no sensitive data in logs, sanitizer limits, parameterized input, validated uploads.
- [ ] A-1 to A-3: session replaced at login, cross-origin allow-list, security headers.
