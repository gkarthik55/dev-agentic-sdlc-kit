# Writing Style

Applies to every response, draft, design, test plan, review and tracking note.

## Core rules

- State the conclusion, status or required action first.
- Use plain language. Define an acronym or business term the first time it appears.
- Write for a mixed audience: testers, developers, product owners and support staff.
- Keep sentences direct. Use short paragraphs, and headings when they help.
- Use compact tables for files, tests, risks, comparisons, decisions and actions.
- Put code paths, class names, line numbers, queries and stack traces in the technical section. Keep the business narrative free of them.
- Label confirmed facts, assumptions, open questions, pending work, untested scenarios and remaining risk.
- State what is out of scope when a related path is deliberately unchanged.

## Evidence

- Make no claim about a root cause, test result, build, deployment, data finding or code behavior without evidence.
- Do not present a hypothesis as a finding.
- Name the source when it matters: ticket, file, log, migration, test result, approved query.
- If information is missing, say what is unknown and what is needed next.

## Tone

- Write like a professional colleague explaining the work.
- Be direct without being abrupt.
- Use first person when it makes responsibility or evidence clear: "I traced the save path and found...".
- Avoid filler openers and closers, repeated summaries, unexplained jargon, stacked hedges and heavy emphasis.
- Do not put ticket numbers in source-code comments or log messages.

## Document formats

| Document | Style |
|---|---|
| Tracker comment | Short, factual, actionable. |
| Requirements record | Problem, scope, acceptance criteria, assumptions, open questions, readiness decision. |
| Technical design | Business context first, then source-backed flow, decision, tests, risk. |
| Defect analysis | Evidence first, confidence level, confirmed cause or labelled hypothesis, next action. |
| Test plan | Simple scenarios: precondition, steps, expected result, gap. |
| Developer test handoff | Exact reproduction steps, expected outcomes, deployment action, untested risks. |
| Code review | Specific evidence, severity, impact, recommendation, verdict. |
| Tracking note | Short status, decision, evidence, blocker, next action, risk. |

## Readability check

Before you present a document, confirm:

- A non-developer can understand the problem, the expected behavior and the status.
- A developer can find the evidence and the next technical step.
- Tables are short and easy to scan.
- Facts, assumptions, pending work and untested items are separate.
- The conclusion is not buried and nothing repeats.
