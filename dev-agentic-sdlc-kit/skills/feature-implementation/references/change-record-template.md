# Technical Design Code Review Document

Use this when the user asks for a technical design code review, a code review document, an implementation assessment, a developer test report, a QA handoff document or a risk assessment for a ticket, planned change or finished change. It joins the outputs of the other stages (requirements, root cause, design, tests, risk) into one document for a mixed audience. It does not replace them. If an input does not exist yet, say so in the document.

## Rules

- Read the ticket and the real source (and, for finished work, the actual diff) before you describe anything. Trace the affected flow from the entry point to persistence or the integration boundary.
- Gather these inputs first: ticket text and acceptance criteria, the source files and diff, the call chain, test evidence actually collected and tests still pending, the deploy action and known risks. Do not invent source behavior, changed files, test results, data counts or requirements. State a missing input as a gap.
- For a defect, separate the observed symptom from the verified root cause. Label an unverified cause a hypothesis. For a feature, describe the required behavior and the current gap.
- When there is a design choice, compare approaches and choose the smallest solution that fully meets the requirement.
- Use tables for structured data and ASCII trees for code or data flow.
- Separate confirmed facts, assumptions, pending work and untested scenarios. Do not mark a test passed unless it ran and you have evidence.
- Use only approved identifiers and masked examples. No credentials or personal data.
- For a design that is not implemented yet, use the future tense and label all testing planned or pending.
- Follow `30-writing-style.md` in the `engineering-principles` skill. Also check: a non-developer can explain the issue and its impact after the first two sections, file names and line numbers appear only in the technical sections, and tables stay short.
- Title: `# Technical Design Code Review: PROJ-123`. Save it in `paths.tracking_dir`. Do not post it to the tracker unless `policies.tracker_write` allows it and the user approves.

## Template

````markdown
# Technical Design Code Review: PROJ-123

## Background

Use this section when readers need business or technical context before the issue makes sense.

- Define important terms, reports, integrations or business processes.
- Describe the current end-to-end flow in plain language.
- Explain related tickets or dependencies when they affect the change.
- Use small tables for business states, record types, field mappings or dependent tickets.

Do not repeat the full ticket. Focus on the context needed to understand the issue and the resolution.

---

## Issue Description

State what is broken or required, why it matters and the correct behavior.

Include:

- The affected feature, report, workflow or integration.
- The current behavior and the expected behavior.
- A concrete, safe example that shows the failure or the requirement.
- The data or business impact, when verified.

---

## Steps to Reproduce

1. List the required setup, role, account configuration and data state.
2. Describe the user or system action.
3. State what happens before the fix.
4. State the expected result after the fix.

Use exact, end-to-end steps. Mark unavailable environments, data or permissions as a test limitation.

---

## Technical Investigation and Root Cause

### Entry Point

Name the entry class, method, page, job or integration trigger.

### Current Flow

```text
Entry point
  → Controller or job
    → Service
      → Conversion or query
        → Entity / database / external integration
```

### Root Cause or Required Change

Explain why the existing code produces the wrong behavior, or why the current design cannot meet the new requirement.

Use verified code behavior. Include file paths and line numbers in this technical section when available.

### Existing Infrastructure

List reusable entities, services, queries, validations, permissions, table columns or patterns that support the solution.

---

## Resolution

### Summary

Explain the chosen solution and why it directly addresses the root cause or the requirement.

### Files Changed

| File | Change |
|---|---|
| `path/to/file` | Short description of the required or completed change. |

Mark new files as **New**.

### Key Design Decisions

1. State the decision.
2. Explain why it is needed.
3. Name the simpler alternative if there is one, and explain why it is not enough.

### Flow After the Change

Show the new happy path and, when it applies, the validation or failure path.

```text
Happy path
  → ...

Failure path
  → ...
```

### Reference Data

Use a compact table for relevant field limits, status values, report types, configuration mappings, permissions or migration details.

---

## Dev Testing

### Environment

State the local environment, the deploy action, the account or safe test data, and any environment limits.

### Unit Test Results

| # | Test case | Result |
|---|---|---|
| 1 | Scenario | Pass / Fail / Pending / Not run |

### Integration Test Scenarios

| # | Scenario | Expected | Result |
|---|---|---|---|
| 1 | End-to-end scenario | Specific expected outcome | Pass / Pending / Not run |

### Notes to QA

Give exact reproduction and verification steps. Include the expected outcomes and any special data, account, role or configuration needs.

State the tests that were not run, and why.

---

## Risk Assessment

| Aspect | Rating | Notes |
|---|---|---|
| Regression risk | Low / Medium / High | Affected callers, workflows or shared code. |
| Blast radius | Low / Medium / High | Files, modules, integrations, accounts or users affected. |
| Data safety | Low / Medium / High | Persistence, migration, audit, isolation and rollback considerations. |
| Performance | Low / Medium / High | Query, processing, memory or external-call impact. |
| Existing behavior | None / Low / Medium / High | Behavior intentionally preserved or changed. |

End with the remaining risk, the QA coverage needed, and the next action if any item is pending.
````
