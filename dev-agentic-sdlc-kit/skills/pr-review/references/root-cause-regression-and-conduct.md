# Root Cause, Regression and Review Conduct

## Root cause verification: defect-fix PRs

```text
TICKET ROOT CAUSE (what the ticket says):
[Read from the ticket]

ACTUAL FIX IN CODE (what the PR does):
[Read from the changed files]

VERDICT:
[ ] The fix addresses the stated root cause.
[ ] The fix addresses symptoms but not the root cause. [BLOCKER]
[ ] The fix introduces a new problem while solving the original. [BLOCKER]
[ ] The root cause in the ticket was wrong. Flag it and record the correct one.
```

Also for defect PRs:

- [ ] If the ticket has related or cluster tickets, does this fix resolve all of them or only the reported one? If only one, note the remaining scope.
- [ ] Did the author check parallel code paths that may have the same bug? (See the multi-path reference.)

## Enhancement PRs in fragile areas

For enhancements in areas on the project's regression hot-zone list:

- [ ] The change does not alter existing save or load behavior for unchanged fields.
- [ ] The change does not add a new code path that diverges from existing parallel paths.
- [ ] If a field is added to a data conversion, both null and non-null branches are handled on save.
- [ ] Existing tests still pass. No regression.

## Regression risk assessment: every PR

| Check | Answer |
|---|---|
| Which other features call the changed code? | List the callers. Are any affected? |
| If a service method signature changed, are all callers updated? | Yes / No / N/A |
| If a data conversion method changed, does it affect all save paths that use it? | Yes / No / N/A |
| If an entity annotation changed, does it affect named queries or other entities? | Yes / No / N/A |
| If a shared utility changed, search for all usages. | Count of usages. All verified? |
| Blast radius | Low (single feature) / Medium (several features) / High (cross-module) |
| Which accounts or configurations need regression testing? | All / Specific / None |
| Deploy action needed | From `conventions.deploy_actions`, or the generic levels in `deploy-actions.md`. |
| Deployment dependencies (migration before new code? configuration? infrastructure?) | Yes, document the sequence / No |

The generic deploy action levels are in `deploy-actions.md` of the `engineering-principles` skill. Check that the action the author stated matches the kind of change.

Example, filled in:

| Check | Answer |
|---|---|
| Which other features call the changed code? | The list page and the search page both call `RecordService.findByGroupId()`. Neither is affected. The signature and return type are unchanged. |
| Service signature changed? | N/A, no signature change. |
| Data conversion changed? | Yes. `RecordConverter.toEntity()` is called from both `save()` and `importRecord()`. Both paths verified. |
| Entity annotation changed? | N/A |
| Shared utility changed? | N/A |
| Blast radius | Low. Changes are confined to one feature. |
| Accounts needing regression testing | All. The conversion change applies to every account. |
| Deploy action | Reload classes in place. Method-body changes only. |

## Communication standards for review feedback

- **Be specific.** "This causes a null error when `itemList` is null at line 47" is good. "Fix null handling" is not.
- **Explain why.** "This uses a framework-specific annotation that the project's persistence provider does not support. Use the provider's equivalent."
- **Be constructive.** Review the code, not the developer.
- **Show the correct pattern.** Do not only say what is wrong.
- **Acknowledge good work.** If the author handled edge cases well or followed a complex pattern correctly, say so.

## What a reviewer must never do

- Approve code without reading every changed file.
- Assume unchanged files are unaffected. Read callers and dependents.
- Skip the ticket alignment check. Correctness means solving the right problem.
- Give vague feedback such as "this could be improved".
- Miss a migration risk. Always flag schema changes as high risk.
- Ignore logging of personal data. Exposure of personal or health data is a compliance issue.
- Skip the test coverage check.
- Give only negative feedback. Always include what was done well.
- Approve without checking language-level compatibility.
- Skip the regression risk assessment. Every PR needs a blast-radius evaluation.
- Approve a query that lacks an account or tenant filter. A cross-account leak is the most serious defect in a multi-tenant system.
- Fabricate findings. If a check does not apply or finds nothing, say so.
- Present assumptions as verified facts. If you did not read a caller or trace a query, say that.
- Approve a change only because it follows an existing pattern. Check that the pattern suits the current requirement and does not carry forward known weaknesses.
