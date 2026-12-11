# Requirements Quality Checklist

## Problem and scope

- [ ] The problem statement describes current behavior, impact, expected behavior and the affected workflow.
- [ ] The request is classified correctly as feature, enhancement, defect, data correction, investigation or review.
- [ ] In-scope and out-of-scope work are explicit.
- [ ] Related tickets, dependencies and prerequisites are identified.

## Acceptance criteria

- [ ] Every criterion is testable and has a specific expected result.
- [ ] Positive behavior is covered.
- [ ] Validation, error and empty-data behavior are covered where relevant.
- [ ] Permissions and user roles are covered where relevant.
- [ ] Existing behavior that must stay unchanged is stated.
- [ ] Related workflows, imports, reports, exports and integrations are considered.

## Data and safety constraints

- [ ] Data isolation between accounts, tenants or organizations is considered for any change that reads or writes shared data.
- [ ] Soft-deleted, archived or inactive records are considered: are they included, excluded or restored?
- [ ] Personal and sensitive data, audit trail, access control and security requirements are considered.
- [ ] Impact on existing data, migrations, configuration and deployment is considered.
- [ ] Performance, accessibility and operational support needs are considered when relevant.

## Clarity and readiness

- [ ] Facts, assumptions, reported behavior and unknowns are clearly separated.
- [ ] Business terms and acronyms are explained for a mixed audience.
- [ ] No decision-blocking question is left unresolved.
- [ ] The record states Ready for Design, Needs Clarification or Not Applicable.
- [ ] The next owner and next action are clear.
