# Deploy Action and Diagnostics

## Local update action

Use `conventions.deploy_actions` from the profile, or the generic levels in `deploy-actions.md` of the `engineering-principles` skill. If several change types apply, choose the most restrictive action.

## Logs

Application servers rotate logs. Before you search, list the log directory and check the current log and the recent rotated files. A user action may already have rotated out of the current file.

For an error, record the action time, the exception or message, the application frame and the outcome. Do not copy sensitive request values into the report.

## UI diagnostics

For a UI issue, check only what applies:

- Browser console errors or warnings.
- The network request and response of the affected asynchronous call.
- The rendered markup and the component binding.
- The refresh targets and the partial-update response.

## Database validation

Use approved read-only queries only. Validate the specific stored result that the test plan requires. Report safe identifiers, counts or masked values. Never report personal data.
