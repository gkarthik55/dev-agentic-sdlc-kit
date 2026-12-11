---
name: engineering-principles
description: Shared engineering rules and the project profile contract that every other skill in this kit relies on. Use when starting any delivery task, when a skill asks you to read the profile, or when you need the rules for discipline, implementation quality, safety, tracker writes or writing style.
---

# Engineering Principles

The shared rules for every skill in this set. Every stage skill (requirements, design, implementation, testing, review, analysis, data fixes) applies these rules and reads the project profile described here. This skill does not do a delivery task itself. It tells you how to behave while you do one.

## References

| Reference | Read when |
|---|---|
| `references/profile-contract.md` | Always at the start of a task. It defines the profile keys, the capability names and the safe defaults. |
| `references/project-context.md` | Always at the start of a task. It tells you how to find the project, its root folder and its technologies, and how to load stack skills. |
| `assets/profile.template.yaml` | When the user wants to write a profile by hand. A blank template to copy to `.agentic-sdlc/profile.yaml`. The `project-setup` skill is the easier route. |
| `assets/profile.example.yaml` | When the user wants to see a filled-in profile. Fictional. |
| `references/00-engineering-discipline.md` | Before you propose or write any change or root-cause claim. |
| `references/05-implementation-principles.md` | Before you write code, a design or a review of code. |
| `references/deploy-actions.md` | When you state, confirm or review how a change is applied locally: the deploy action. |
| `references/10-safety-and-data.md` | Whenever the task touches data, credentials, databases, tools with side effects or external content. |
| `references/20-tracker-write-policy.md` | Before you write to an issue tracker or wiki, or keep local ticket notes. |
| `references/30-writing-style.md` | Before you write a response, a document, a draft comment or a tracking note. |
| `references/40-local-knowledge.md` | At the start of a task, before you fetch a ticket or page, and when you save or reuse notes. |
| `references/50-effort-and-context.md` | When you choose how much effort a task needs, or when the context is getting large. |

## Process

1. **Find the active profile.** Look for `.agentic-sdlc/profile.yaml` in the working folder and then in each parent folder, then `~/.agentic-sdlc/profile.yaml`. If none exists, use the safe defaults in the contract, tell the user no profile was found and offer the `project-setup` skill.
2. **Establish the project context.** Resolve the project root, state the project and its technologies in one line, and load the stack skills the profile lists. See `references/project-context.md`.
3. **Read only the keys you need.** Each stage skill lists the keys it uses. Do not load or print the whole profile.
4. **Resolve gaps.** For a missing capability, ask the user. Do not guess a tool name. For a missing policy, apply the safe default from the contract.
5. **Apply the rules for the task.** Use the reference table above. The discipline, safety and writing rules apply to every task.
6. **Report what you did not do.** State anything you did not test, run or verify, and every assumption you made.

## Precedence

1. The user's current instruction.
2. The active profile.
3. These principles and the stage skill.

If a user instruction would break a safety rule in `10-safety-and-data.md`, say so and ask before you continue.

## Stop conditions

Stop and ask the user when:

- A profile policy and a user instruction conflict.
- A required capability is not mapped and the task cannot continue without it.
- The action is hard to reverse, or its target differs from what the conversation assumed.
- You found a credential or personal data where it should not be.
- Evidence is missing and the next step would be a guess.

## Completion standard

The task is complete when the stage skill's completion standard is met, the answer separates confirmed facts from assumptions, and everything that was not run or verified is stated.
