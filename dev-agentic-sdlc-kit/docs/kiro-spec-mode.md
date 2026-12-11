# Using the kit with Kiro Specs

Kiro Specs and this kit solve the same problem from two sides. A Kiro Spec gives a feature a structure (requirements, design, tasks). The kit's skills give each step a discipline (evidence, safety gates, root-cause rules). You can use them together.

This page is about Kiro only. The kit does not depend on it. The Spec file names below come from [Kiro's specs documentation](https://kiro.dev/docs/specs/) (checked when this page was written).

## What a Kiro Spec contains

| File | Holds |
|---|---|
| `requirements.md` (a feature) or `bugfix.md` (a bug) | User stories and acceptance criteria, or the bug analysis |
| `design.md` | Architecture, sequence diagrams, implementation considerations |
| `tasks.md` | Discrete, trackable implementation tasks |

Kiro offers a Feature Spec (Requirements-First or Design-First), a Bugfix Spec and a Quick Spec.

## How the kit maps to a Spec

| Spec phase | Kit skill that helps | What it adds |
|---|---|---|
| Requirements, or Bug analysis | `feature-requirements`, `defect-analysis`, `log-analysis`, `code-flow-tracing` | Testable requirements and a ready decision. For bugs, a root cause backed by real code and a confidence level |
| Design | `feature-design` | Two or three approaches compared, a small design, and a test plan from `feature-test-plan` |
| Tasks | `feature-implementation`, `unit-testing` | Small changes behind an evidence gate, with tests |
| Review | `pr-review`, `adversarial-review`, `dev-testing` | Review with severity labels, an attempt to break the change, and a QA handoff |

A practical way to work: ask the kit's skill to draft the content, then put the approved result in the Spec file. Review the Spec yourself before the tasks run.

## When to use Spec, and when to use chat

| Use | For |
|---|---|
| A Feature Spec | A new feature, a change that touches several files or layers, or work you want to review in steps |
| A Bugfix Spec | A defect where you want the root cause, the fix design and "what must not change" written down |
| Quick Spec | A well-understood feature where you do not need approval gates |
| Plain chat (vibe mode) | A quick question, a brainstorm, an exploration, or a small bounded change |

## Make the project facts available to Kiro

1. Run `python3 scripts/setup.py --instructions --steering --project <folder>`. It writes `.kiro/steering/project-instructions.md` with `inclusion: always`, so Kiro loads the repositories, log locations and safety rules on every task.
2. The file holds local paths. Do not commit it.
3. Custom Kiro agents do not load steering files by default. Add the file to the agent's resources, for example `"resources": ["file://.kiro/steering/**/*.md"]`.
4. The index stays out of always-on steering on purpose. The AI reads `project-index.md` first and opens topic notes only when needed. That keeps context small.

See also `skills/engineering-principles/references/40-local-knowledge.md` and `50-effort-and-context.md`.
