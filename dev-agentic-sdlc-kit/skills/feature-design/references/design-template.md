# Design Record: PROJ-123, [Short Summary]

## Design Goal

State the required behavior, the verified root cause or capability gap, and the component that owns the change.

## Current Flow

```text
UI action or external trigger
  → Controller or processor
    → Service
      → Conversion or query
        → Entity → Database
          → Integration or downstream workflow, if applicable
```

Name the actual entry point and the relevant existing files. Replace the layers above with the ones your stack uses.

## Design Problem

Explain why the current behavior cannot meet the requirement. For defects, separate the symptom from the origin.

## Candidate Approaches

| Approach | What it does | Why it addresses the problem | Trade-offs and risks | Why it may be insufficient |
|---|---|---|---|---|
| 1. Minimal fix | | | | |
| 2. Small local change | | | | |
| 3. Multi-class change, if needed | | | | |

## Chosen Approach

State the chosen approach and why it is the smallest complete solution. If you rejected a simpler option, name the exact behavior or risk it fails to cover.

## Affected Areas

| Area | Design impact |
|---|---|
| Entry points and callers | |
| UI, controllers and UI state | |
| Services, conversion and entities | |
| Database and migrations | |
| Data isolation, soft-deleted records, permissions and audit | |
| Transactions, caching, asynchronous jobs and integrations | |
| Existing tests and related workflows | |

Mark non-applicable rows as `N/A` with a reason.

## Flow After the Change

```text
Happy path
  → ...

Failure or validation path
  → ...
```

## Files Expected to Change

| File | Planned change | Reason |
|---|---|---|
| `path/to/file` | | |

Mark new files as **New**. If the current environment does not allow a needed new file, record it as a blocker.

## Test-Planning Handoff

| Acceptance criterion or risk | Required test scenario | Test type |
|---|---|---|
| AC-01 | | Unit / Developer / Regression / QA |

## Out of Scope and Remaining Risk

State the related paths that are not changing, why they are excluded, and what risk remains.

## Design Readiness Decision

**Status:** Ready for Test Planning / Needs Clarification / Needs Investigation

**Next Action:** Name the next skill or owner.
