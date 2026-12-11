# Lifecycle Routing Rules

| Request | Route |
|---|---|
| New feature or enhancement | Start at `feature-requirements`. |
| Clear defect with a verified root cause | Compact requirements, then `feature-design`. |
| Unclear or suspected defect | `defect-analysis`. Return to requirements if the expected behavior needs clarification. |
| Data correction, including one that needs the schema researched first | `datafix`. |
| Review of a PR, branch, commit or diff only | `pr-review`. |
| Attempt to break a finished design or change | `adversarial-review`. |
| Technical design code review document only | `feature-implementation` (see its change-record template). Confirm the requirements and design inputs first. |
| Test plan only | `feature-test-plan`. |
| Unit test work only | `unit-testing`. |
| Local validation or QA handoff only | `dev-testing`. |

Some of these skills may not be installed yet. If the target skill is missing, say so and continue the work in the current session, following the `engineering-principles` skill.
