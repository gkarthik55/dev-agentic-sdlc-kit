# Report Format and Examples

## Format

````markdown
# PROJ-123: [Summary]

| Field | Value |
|---|---|
| Type | Defect / Maintenance |
| Current priority | P3 |
| Recommended | P1 / P2 / P3 |
| Account | Account name or All |
| Reproducible | Yes / No / Not attempted |
| Support ticket | Linked support-desk ticket, if applicable |
| Confidence | High / Medium / Low |
| Confidence cap | (if capped, say why) |
| Ticket quality | Sufficient / Partial / Insufficient |
| Escalation | None / Highest-priority candidate / Release blocker / Systemic: [reason] |

**1. Issue Description**
[A clear summary of what is happening, who reported it and the impact.]

**2. Steps to Reproduce**
1. [Step 1]
2. [Step 2]
3. [Expected result versus actual result]

**3. Investigation and Root Cause**
- [What was searched: tracker, code, logs, database.]
- [Evidence: file paths, line numbers, related tickets.]
- [Root cause or hypothesis, with confidence.]
- [MANDATORY: at least one real code snippet from the repository.]
- [If framework behavior, lifecycle or cache could be involved, say so.]
- [Separate confirmed facts from hypotheses and unknowns.]

**4. Possible Resolution**
- [Recommended code, configuration or data fix.]
- [Which module and files need changes.]
- [Any migration or data fix needed.]
- [If a framework pitfall: the specific fix pattern.]

**5. Testing Considerations**
- [Which accounts to test.]
- [Regression areas to cover.]
- [Specific scenarios to validate.]
- [Environments to verify in.]

**6. Unknowns and Open Questions**
- [What could not be verified: production data, account configuration, runtime state.]
- [Business-rule clarifications needed from the product owner.]
- [Assumptions made. Label each one.]

**Verification Needed:**
- [ ] [Class.method() at line X: what to verify]
- [ ] [Another item: what to check]
- [ ] [Runtime state to check: cache, session, background job status]
````

Example of verification items:

- [ ] `OrderConverter.toEntity()` at line 87: verify the linked ID is preserved when only a comment is updated.
- [ ] `OrderController.save()` at line 142: confirm the linked ID is set in the transfer object before the conversion call.

## Example 1: Medium confidence (pattern match, code not yet pasted)

| Field | Value |
|---|---|
| Type | Defect |
| Current priority | P3 |
| Recommended | P2 |
| Account | All |
| Reproducible | Yes |
| Confidence | Medium |
| Confidence cap | Medium: a developer note identifies the area but no code snippet is pasted |
| Ticket quality | Sufficient |

**1. Issue Description.** After a user imports an order, links it to a customer, adds a comment and saves, the order disappears from the customer's page and from the order list. Data is lost silently, with no error message. A developer's note in the ticket identifies the root cause area.

**2. Steps to Reproduce.**
1. Import an order.
2. Link it by creating a new customer.
3. Open the customer's page and see the order.
4. Add a comment and click Save.
5. Click Back. The order has disappeared.
6. Open the list page. The order is no longer listed.

**3. Investigation and Root Cause.**
- The developer note says the customer ID is not set during the form save, and the conversion removes the customer link when the ID is null.
- This is a pre-existing bug, not a regression.
- Related tickets, same area: three others. They likely share a root cause.
- Probable root cause (Medium): the save conversion overwrites the customer link with null when the ID is not set during a comment-only save. This matches the known pattern of a conversion that overwrites relationships with null.
- To reach High: open the conversion class, find the save method, and paste the lines that set the customer unconditionally.

**4. Possible Resolution.** Preserve the customer ID during a comment save. Set the ID from the existing customer link before the conversion runs.

**Verification Needed:**
- [ ] The save conversion: does it keep the existing customer when the transfer object's ID is null?
- [ ] The controller save method: is the ID set before the conversion?
- [ ] The view: is the ID bound as a hidden field during a comment-only save?

## Example 2: Low confidence (area only)

| Field | Value |
|---|---|
| Type | Defect (regression) |
| Recommended | P2 |
| Account | Two named accounts |
| Reproducible | Yes (test and pre-production) |
| Confidence | Low |
| Confidence cap | Low: only a broad area is named, no file or method |

**3. Investigation and Root Cause.**
- Confirmed regression: it reproduces in pre-production, which holds the release candidate.
- It affects several accounts, so it is not account-specific.
- Hypothesis (Low): the cause is likely in how advanced filters are built or how session state is managed. No file, class or method has been verified in code.
- To reach Medium: open the filter controller, find the apply-filter method, and identify the failing path.

A report that names only a general area, without citing a file path, stays at Low.

## Example 3: High confidence (code pasted)

| Field | Value |
|---|---|
| Type | Defect |
| Recommended | P2 |
| Account | All |
| Reproducible | Yes (local) |
| Confidence | High |
| Confidence cap | None. Code read, pasted and directly explains the bug. |
| Escalation | None |

**1. Issue Description.** Selecting a preferred-language value on a customer's profile and saving does not persist it. Reopening the record shows the field blank. All accounts are affected. There is no error: the save appears to succeed.

**3. Investigation and Root Cause.** Traced: profile view, then the profile controller save, then the customer service save, then the customer conversion.

```text
// <module>/customer/converters/CustomerConverter, lines 142-145
if (dto.getPreferredLanguage() != null) {
    entity.setPreferredLanguage(reference(Language.class, dto.getPreferredLanguage().getId()));
}
// BUG: no else branch. When the transfer object's value is null (the user clears
// the field, or the object was built without populating it), the entity keeps
// whatever it had.
```

Setting a value works. Clearing a value silently fails. A new record built without the field never gets it set. History: no recent changes to this file, so this is a pre-existing bug.

**4. Possible Resolution.** Add the null branch so a cleared field is cleared in storage.

```text
if (dto.getPreferredLanguage() != null) { entity.setPreferredLanguage(reference(...)); }
else                                 { entity.setPreferredLanguage(null); }
```

No migration is needed. This is a code-only fix.

**6. Unknowns.** Other optional fields in the same conversion may lack the null branch. They were not audited here. A developer should search for every `if (dto.getXxx() != null)` block in that method with no else branch.

**Verification Needed:**
- [ ] The conversion lines 142 to 145: confirm the missing else branch.
- [ ] The view binding for the field: does it submit the value?
- [ ] Other optional lookup fields in the same conversion: audit for the same pattern.

## Summary table for several tickets

| # | Ticket | Type | Current | Recommended | Confidence | Key finding |
|---|---|---|---|---|---|---|
| 1 | PROJ-101 | Defect | P3 | P2 | Medium | Linked ID not set, data lost (pattern match, code not pasted) |
| 2 | PROJ-102 | Defect | P3 | P2 | Low | Regression in filters (area only) |
| 3 | PROJ-103 | Defect | P3 | P2 | High | Conversion missing the else branch (code pasted) |
