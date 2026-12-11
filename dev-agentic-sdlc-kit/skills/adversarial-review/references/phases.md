# Adversarial Review Phases

The phases, in order. The goal is a deliberate, methodical attempt to break every affected workflow, not a quick scan.

## Rules of execution

1. **One phase at a time.** Finish phase 1 before phase 2. Do not skip ahead or skim a phase.
2. **Build the checklist first, then execute it.** At the start of each phase, read the matching reference and make a concrete checklist for this change. Work through every item. Do not mark an item N/A without reading the relevant code.
3. **Read the actual source for every item.** Do not reason from memory. Open the file, read the method, trace the path. Every claim cites a file and a line.
4. **Do not rush to the verdict.** It is the last thing you produce.
5. **Do not fabricate findings, and do not skip a check because it is "probably fine".** Read the code and confirm.
6. **If you are unsure, investigate.** Read the callers, the entity, the migration scripts, the view, until you can state a conclusion with evidence.
7. **Quality over completeness.** If context runs short, fewer phases done thoroughly beat all phases done superficially. State which phases remain and what they should cover.

## Phase 0: Preparation

1. Read the full ticket: description, every comment, acceptance criteria, attachments, screenshots, owner clarifications and test discussions.
2. Read linked specification pages.
3. Read the conventional review results, if completed, and note what was already found so you do not duplicate it.
4. Confirm the target branch. List the changed files (`git diff <target> --stat`).
5. Read every changed file in full from the checked-out branch.
6. Read the pre-change version of every changed file (a diff against the target branch) to see what existed before.
7. Find all callers and consumers of every changed method, class and service. List them. You will use the list in several phases.
8. Classify the PR: defect fix, feature, refactor, database change or several. Note whether it touches fragile areas from the project's hot-zone list.

**Output:** a preparation summary with the changed files and purposes, the before and after behavior of each, all callers and consumers, the PR category and fragile-area flags, and the conventional-review findings already identified.

## Phase 1: Requirement gap analysis

Read `references/requirements-and-scenarios.md`, then build a checklist for this PR.

9. List every acceptance criterion, every behavior stated in comments or clarifications, and every implicit expectation (failure, empty input, concurrent access).
10. For each: is it addressed by the code (read the method)? Completely, or only for the reported example? Are there conditions where it would not work? Did the developer make unapproved assumptions?
11. Answer the five attack questions, one by one, citing evidence.
12. Document every gap in a table: description, impact, whether it blocks the PR, and the exact question for the owner.

**Output:** the gap table, or "No requirement gaps identified. All N acceptance criteria are addressed and unambiguous, verified against [evidence]."

Checkpoint: phase 1 is complete before you start phase 2.

## Phase 2: Break-the-scenario analysis

13. For every changed method, build an attack list from the input, state and timing, and user and environment matrices.
14. Generate the five mandatory scenarios for every changed method: garbage input, unexpected state, runs twice, partial success, wrong user.
15. Trace each scenario through the actual source. Is it handled? Correctly? What does the user see? What is the data state afterward? If not handled, what happens?
16. Generate further scenarios from this PR's own business logic.
17. Document every unhandled or wrongly handled scenario with the finding template.

**Output:** the scenarios, their trace results and the findings for unhandled cases.

Checkpoint: every method attacked and every scenario traced.

## Phase 3: Regression attack

Read `references/regression-and-data-attack.md`.

18. Take the caller list from phase 0. For each caller, read its code. Does it still work with the changed behavior, signature, return semantics and defaults?
19. Check the shared components. Read at least one other consumer of each.
20. Run the operation coverage check for related operations.
21. Compare before and after behavior for every changed code path.
22. Document each regression risk with the regression template.

**Output:** the regression findings, or "No regression risks identified. All N callers verified, all shared components checked."

## Phase 4: Data and database attack

23. Data assumptions: nullability, uniqueness, referential integrity, format, volume. Verify against the entity mapping and the schema.
24. Transactions: atomicity, partial commit in loops, rollback and UI state, optimistic locking, duplicate creation, cascades.
25. Queries: account filter, soft-delete filter, scope filter, join type, pagination, N+1, repeated execution.
26. Migrations, if present: existing data compatibility, table locking, ordering with the deployment, objects outside the repository.

**Output:** data and database findings, or an explicit statement with evidence.

## Phase 5: Isolation and authorization attack

Read `references/isolation-and-authorization-attack.md`.

27. Account isolation on every data access path.
28. Scope access and the record-access mode, including the multi-scope user.
29. Permission bypass: server-side checks, dedicated soft-delete permission, permission codes on new features, external-user consent.
30. Data leakage: error messages, logs, search results, exports, integration payloads.

**Output:** the findings, or an explicit statement with evidence.

## Phase 6: Integration and failure attack

If the PR touches no integration code, write "N/A: no integration code touched" and go on.

31. Response attack: null, empty, multiple matches, unexpected fields, wrong data, stale data.
32. Failure attack: timeout, connection refused, error status, authentication failure, partial failure.
33. Idempotency and ordering: duplicate, out-of-order and retried messages, phantom events from rolled-back transactions.

## Phase 7: State-transition and workflow attack

If the PR has no state transitions, write "N/A: no state transitions" and cite the methods you reviewed.

34. Transition completeness: all fields, old-state flags, metadata, UI.
35. The transition attack matrix: invalid source, repeated, partial, concurrent, reverse, cancelled.
36. The four correction paths: happy, partial, re-fail, post-correction edit. Trace all four through the code.

## Phase 8: Code-path and logic attack

37. Trace the full path of every changed user action. At each layer: its assumptions, whether the layer above can violate them, and whether failure is handled above.
38. Conditional branches: missing else, negation errors, short-circuit order, condition completeness, boolean logic.
39. Exception paths: what each callee can throw, whether the catch is right, whether state stays consistent.
40. Architectural layer: the wrong layer, logic in the wrong layer, validation only in the UI, a simpler approach, an error hidden instead of handled.

## Phase 9: Test coverage attack

Read `references/tests-and-dependencies-attack.md`.

41. Answer the twelve test-gap questions for every changed method. Read the actual test files.
42. Detect false-positive tests.
43. Write a concrete scenario for every gap.

## Phase 10: Cross-requirement and hidden dependencies

44. Related tickets: same area, open changes to the same code, recent fixes nearby.
45. Hidden contracts: UI and back end, service and conversion, code and database, code and configuration, code and integration, module and module.
46. Deployment and migration dependencies.

## Phase 11: Compile and report

Read `references/findings-and-report.md`.

47. Classify every finding: Critical, High, Medium, Low, Requirement Gap, Test Gap or Potential Risk.
48. Check every finding has all template fields: ID, severity, category, affected location, requirement, scenario, expected and actual behavior, root cause, impact, correction, regression test.
49. Separate confirmed defects, potential risks and requirement gaps.
50. Remove duplicates. Reference the conventional review's findings by ID.
51. Produce the report in the fixed format.
52. Self-check before you present it:
    - [ ] Every finding cites a file, a method and a line.
    - [ ] Every finding has a concrete scenario.
    - [ ] Every finding has a correction and a regression test.
    - [ ] Confirmed defects are separate from potential risks and requirement gaps.
    - [ ] No duplicates of the conventional review.
    - [ ] No fabricated findings. Every claim traces to real code.
    - [ ] No speculative warnings without technical reasoning.
    - [ ] Every N/A section cites what was checked.
    - [ ] The verdict matches the findings: no more lenient and no more severe.

## Reminders

- Do not rush. A defect found here saves days of test cycles and production incidents.
- Do not skip. If it feels tedious, that is where defects hide.
- Do not assume. Read the code, every time.
- Do not inflate. Report only what you can connect to code, requirements or data.
- Do not deflate. Report a real issue at its real severity.

## Safety

- Do not change application code, Git history, tracker records or PR comments.
- Database access is read-only.
- Do not scan ports or test connectivity.
- Do not expose credentials or personal, customer or health data.
