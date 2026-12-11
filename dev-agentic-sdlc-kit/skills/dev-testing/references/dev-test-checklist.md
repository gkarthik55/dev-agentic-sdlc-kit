# Developer Test Checklist

## Before testing

- [ ] Read the ticket, the implementation summary, the changed files, the unit-test status and the test plan.
- [ ] Identify the required local update action.
- [ ] Confirm the test user, role, account, configuration and a safe data state.
- [ ] Identify the expected log, UI, database, import, report or integration evidence.

## Minimum scenarios

- [ ] Happy path: the changed user or system workflow succeeds.
- [ ] Negative path: the changed validation, permission, null, empty or error behavior is safe and clear.
- [ ] Regression path: one related existing workflow still works.

## Extra checks, only when they apply

- [ ] UI: the changed binding, visibility, dialog, navigation or partial update works.
- [ ] Save or query: the visible result matches approved read-only database evidence.
- [ ] Import, background job or integration: the input produces the expected output, or the failure is handled safely.
- [ ] Account, configuration or permission: the boundary behavior is verified.
- [ ] Migration: the migration and the affected workflow are verified by the developer or explicitly handed off.

## Record results

- [ ] Each scenario has a status: Pass, Fail, Pending, Not run or Blocked.
- [ ] Failed or blocked scenarios include the observed result and the evidence.
- [ ] Untested scenarios and remaining risk are explicit.
- [ ] QA notes include exact steps and expected outcomes.
