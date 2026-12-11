# Triage and RCA Checklist

A reference, not an always-on rule. Work through the sections that apply to the ticket.

## A. Impact assessment

- [ ] **Environment.** Production, pre-production, test or development?
- [ ] **Account scope.** One account or all? Which?
- [ ] **User and record impact.** How many users or records are affected?
- [ ] **Data integrity.** Is there data loss, corruption or overwrite? If yes, it is a top-priority candidate.
- [ ] **Safety.** Could incorrect data lead to a wrong decision about a person's health, money or safety? If yes, top priority.
- [ ] **Workaround.** Does one exist? Is it acceptable to the customer?
- [ ] **Blocking.** Does it block a release, a go-live or a customer workflow?

## B. Reproducibility

- [ ] **Consistent or intermittent.** Every time, or only sometimes?
- [ ] **Environment-specific.** Does it reproduce in test or pre-production? If in pre-production, it is a regression.
- [ ] **Account-specific.** Does it depend on account configuration, lookup values or settings?
- [ ] **Data-dependent.** Only with certain data patterns (a matching date, missing fields)?
- [ ] **Timing-dependent.** Related to background jobs, import schedules or concurrent users?

## C. Regression check

- [ ] Was this working before? When was the last known good state?
- [ ] Which release broke it? Compare pre-production and production behavior.
- [ ] Recent commits on the affected code area.
- [ ] Related PRs that touched the same files.

## D. Root-cause areas

| Area | What to check |
|---|---|
| Import, batch and ETL | Record-matching criteria (too loose?), processing order, mapping rules, duplicate detection, partial failure and restart. |
| Forms and input handling | Validation timing, field binding order, conversion logic, save lifecycle, required-field detection. |
| Lists, search and dashboards | Filter state, query construction, UI component state, pagination, sort stability. |
| Events, notifications and schedulers | Listeners, trigger conditions, the event processing chain, timer jobs, duplicate or missed firing. |
| Caching | Stale cache after a configuration change, invalidation on save, cache keys that omit the tenant or user. |
| Multi-account or multi-tenant behavior | Account-specific configuration, lookup values and settings, differences between accounts. |
| Concurrency | Races in background jobs, simultaneous saves, shared mutable state, session state conflicts. |
| Database | Missing indexes, trigger failures, schema drift between environments, procedure errors, transaction boundaries. |
| ORM or persistence framework | Lazy loading outside a transaction, second-level cache staleness, merge versus persist, detached entities, cascade settings. |
| UI lifecycle | Component and state initialization order, stale view state, partial updates, scope or lifetime of UI state. |
| UI component library | Table, filter and sort state, component ID conflicts, refresh targets. |
| Security and authorization | Role mismatch, missing permission grants, missing overrides, inheritance gaps, an access exception caught as a generic error. |

Use the project's own code and conventions to find the specific classes and pitfalls for each area.

## E. Historical context

- [ ] **Duplicates and related tickets.** Search the backlog for similar keywords, the same account, the same area.
- [ ] **Recurring issue.** Has this been reported and "fixed" before?
- [ ] **Known technical debt.** Is it a fragile area on the project's hot-zone list?
- [ ] **Previous investigator.** Who worked on this last? Check blame and tracker history.
- [ ] **Support-ticket chain.** For a ticket that came from a support desk, read the original ticket for full context.

## F. Cluster analysis

- [ ] **By feature area.** Several bugs in one feature often share one root cause.
- [ ] **By account.** Several tickets from one account may indicate configuration or data issues.
- [ ] **By timeline.** Tickets created around the same date may trace to one release.
- [ ] **The parent bug.** Which ticket is the root, and which are symptoms?

## G. Priority recommendation

| Priority | Criteria |
|---|---|
| P1, critical | Production data corruption, a safety risk, the system down, no workaround, or a recurring unfixed issue. |
| P2, high | Core functionality broken, a regression, data loss on save, or several accounts affected. |
| P3, medium | Functionality impaired but a workaround exists, one account, a non-critical path. |
| P4, low | Cosmetic, a minor UX issue, an edge case with a simple workaround. |

Map these to your tracker's own priority names if they differ.

### Escalation triggers

- Any data corruption in production: P1 at once.
- A regression found in pre-production: at least P2. Block the release if needed.
- Three or more related tickets in the same area: a systemic issue. Escalate to the technical lead.
- A recurring issue (fixed before, back again): it needs an architectural fix, not a patch.

## H. Fix complexity

- [ ] **Quick fix or architectural.** Is it a one-line fix or does it need design?
- [ ] **Blast radius.** What else could break? Which accounts need regression testing?
- [ ] **Migration needed?** A schema script required?
- [ ] **Data fix needed?** A script for affected records?
- [ ] **Multi-module impact.** Does the fix span several modules?

## I. Sensitive data and compliance

- [ ] **Sensitive data in the investigation?** Keep personal data out of the tracker and the report. Use the project's approved channel for it.
- [ ] **Audit trail.** Record what data was accessed and why.
- [ ] **Data fix approval.** Production data changes need approval before they run.
