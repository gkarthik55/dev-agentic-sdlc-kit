# Lifecycle Checkpoints

| Stage | Owning skill | Required output | Gate to move forward |
|---|---|---|---|
| Requirements | `feature-requirements` | Problem, scope, acceptance criteria, assumptions, open questions, readiness decision | No decision-blocking question remains. |
| Design | `feature-design` | Current flow, options, chosen approach, affected areas, risks, test handoff | The solution is complete, scoped and testable. |
| Test Plan | `feature-test-plan` | Minimum happy-path, negative and regression scenarios | Scenarios cover the changed behavior and the realistic risks. |
| Implementation | `feature-implementation` | Changed-file summary, root-cause link, validation plan, deploy action | Required quality gates and impact review are complete. |
| Unit Testing | `unit-testing` | Tests added or reviewed, limitations, execution status | Changed logic and meaningful failure behavior are covered. |
| Developer Testing | `dev-testing` | Local results, diagnostics, QA handoff, remaining gaps | Required scenarios have results or a clear reason they are pending. |
| PR Review | `pr-review` | Findings, checklist result, risk assessment, verdict | A verdict is recorded. Required changes are made or accepted. |

## Stage rules

- A clear defect may use a compact requirements stage after `defect-analysis` verifies the cause.
- If a new fact invalidates the requirements or the design, return to that stage and update the tracking file.
- Test planning comes before implementation. Unit testing and developer testing come after it.
- A Pending, Blocked or Not run result does not satisfy a gate.
- The gate is about evidence, not effort. "I wrote the code" does not pass the Implementation gate. The quality gates and impact review must be recorded.
