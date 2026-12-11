# Requirement Gaps and Break-the-Scenario Analysis

## Phase 1: Requirement gap analysis

Read the complete ticket before any code. The most dangerous defects are correct implementations of the wrong requirement.

### Completeness probe

- [ ] Read the description, the acceptance criteria, every comment, the attachments and the screenshots.
- [ ] Read linked specification pages.
- [ ] Read clarifications from the solution owner. They override the original description when they conflict.
- [ ] Read tester comments. They often reveal edge cases and expectations that the ticket omits.

### Gap types

| Gap type | What to look for |
|---|---|
| Missing requirements | The ticket says "save should work" but not what happens on validation failure, concurrent edit, missing data or a partial save. |
| Ambiguous requirements | "Show the customer's active orders." Does active mean not-deleted, not-closed, not-discharged, or a combination? Who defined it? |
| Contradictory requirements | The description says one thing, a comment another, and the acceptance criteria imply a third. Which wins? |
| Incomplete requirements | The ticket covers create and edit but not delete, archive, or what happens when the record is referenced elsewhere. |
| Assumed requirements | The developer implemented behavior the ticket does not state. Is it a valid inference or an unapproved assumption? |
| Partially implemented | The ticket lists five criteria and the PR addresses three. Are the other two deferred or forgotten? |
| Example versus problem | The ticket describes one failing scenario. Does the fix solve only that one, or the underlying class of problem? |

### Attack questions for every acceptance criterion

1. What is the exact expected behavior when the input is valid? Confirm the happy path is defined.
2. What is the expected behavior when the input is invalid, missing or unexpected? If it is not defined, that is a gap.
3. Does this requirement conflict with existing behavior documented elsewhere (related tickets, pages, code)?
4. Has the developer made assumptions that the solution owner has not approved? List every one and flag the unapproved ones.
5. Does the implementation solve only the reported example, or the whole business problem? A fix for "customer X can't save" that does not fix "customer Y can't save for the same reason" is incomplete.

**Output:** a table of gaps. For each: the gap, the impact if unaddressed, whether it blocks the PR or needs a follow-up ticket, and the exact question the owner must answer.

## Phase 2: Break-the-scenario analysis

For every changed behavior, generate failure scenarios. Do not stop at these categories. Derive more from the actual business logic.

### Input attack matrix

Apply to every user-supplied value, transfer-object field, query parameter and form input the change touches.

| Category | Scenarios |
|---|---|
| Null or missing | The field is null, absent from the request, an empty string, or whitespace only. |
| Empty collections | The list is null, empty, has one item, has thousands of items. |
| Boundary values | Exactly at the limit (500 characters for a 500 limit), one below (499), one above (501), zero, negative, the maximum integer and long values. |
| Invalid types | A string where a number is expected, a number where a date is expected, special characters, Unicode, markup or script injection. |
| Duplicates | The same record submitted twice, the same ID in two list items, a duplicate key in a map. |
| Unexpected formats | A date in the wrong format, a phone number with a country code, a name with diacritics, an address with line breaks. |
| Large payloads | A field at the column maximum, ten thousand list items, a deeply nested object graph. |

### State and timing attack matrix

| Category | Scenarios |
|---|---|
| Status combinations | The record is soft-deleted, a draft, closed or completed, in an error or failed state, or in a transitional state. |
| Stale data | The user opened the form 30 minutes ago and another user changed the record since. |
| Concurrent operations | Two users save the same record at once. A background job changes the record while a user edits it. |
| Retry and resubmission | The user clicks Save twice, refreshes after a save, or goes back and resubmits. |
| Partial failure | The parent saves and a child fails. What state is left? |
| Interrupted operation | The network drops mid-save, the tab closes during a background operation, or the session expires during a multi-step workflow. |
| Repeated execution | The same operation runs twice. Does it create duplicate records, duplicate events or inconsistent state? |

### User and environment attack matrix

| Category | Scenarios |
|---|---|
| Roles and permissions | The user has read-only access, no access to the organization, access to the parent record but not the child, or is an external user with consent limits. |
| Multi-scope users | The user belongs to several scopes. Which scope's data is returned? Can they see a scope they should not? |
| Accounts | The account has the feature enabled or disabled, has custom lookup values, or has a setting that changes the behavior. |
| Legacy data | Records created before the feature existed, records with nulls in now-mandatory columns, records from an older import format. |
| Environment differences | Test has 100 records and production has 100,000. Does the query still perform? Does configuration differ between environments? |

### Mandatory scenarios for every changed method

1. **Garbage input.** Null, empty, wrong type, too large.
2. **Unexpected state.** A soft-deleted record, a closed record, a record edited by someone else.
3. **Runs twice.** A duplicate save, a duplicate event, a retry after failure.
4. **Partial success.** The parent saves and the child fails, or the first item succeeds and the third fails.
5. **Wrong user.** The wrong role, the wrong account, the wrong scope.

Trace each scenario through the real source. Decide whether it is handled correctly. If not, determine the impact.
