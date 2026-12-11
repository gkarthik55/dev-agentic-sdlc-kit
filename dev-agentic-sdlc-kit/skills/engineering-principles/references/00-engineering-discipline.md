# Engineering Discipline

Rules for how to approach any change or investigation. They apply before you write code, a design, or a root-cause claim.

During triage or analysis only, sections 1 (understand) and 5 (root cause gate) are mandatory gates. The other sections apply when you move from analysis to proposing or writing a change.

## 1. Understand before acting

- The first output is a written problem statement, not code.
- State in one paragraph: what is broken, why, what the correct behavior is, and which component owns the fix.
- Keep the symptom (what the user sees) separate from the cause (why the system does it).
- If you cannot write that paragraph, you do not understand the problem yet. Investigate more.
- For a task with several steps, start with a short to-do list.

## 2. Compare two or three approaches

Before you pick a fix, write down two or three genuinely different approaches. For each one, state:

| Item | Content |
|---|---|
| Mechanism | What it does, in one sentence. |
| Root cause | Why it addresses the cause and not the symptom. |
| Trade-offs | Complexity, risk, blast radius, maintainability. |
| Weakness | How it could be wrong or fail. |

If you can only think of one approach, investigate more.

## 3. Justify the choice with a failure mode

- Choose by concrete criteria: fixes the cause directly, smallest blast radius, least regression risk, consistent with how the codebase solves similar problems.
- If you did not choose the simplest approach, name the specific way the simpler one fails.
- "Cleaner" and "more scalable" are not reasons. Name the failure.

## 4. Prefer the smallest change that works

Evaluate approaches in this order and pick the simplest one that fully solves the problem:

| Level | Approach | When it is enough |
|---|---|---|
| 1 | Minimal fix: change only the broken line, method or condition. | Default. |
| 2 | Small local change: add a helper or reorder logic in the same class. | The minimal fix cannot work, and you can say why. |
| 3 | Multi-class change. | A smaller fix would duplicate code across parallel paths or leave the code inconsistent. |
| 4 | Architectural change. | The existing design cannot support the requirement, or a smaller fix creates serious technical debt. |

- Present the simplest viable approach first, in reviews, reports, designs and comments.
- Escalate only when you can name the concrete reason the smaller approach fails, such as regression risk, drift between parallel paths or blast radius.
- If both a simple and a larger approach work, recommend the simple one and mention the larger one as an alternative.
- A fix that ships is better than a perfect fix that stalls in design.

Warning signs of over-engineering:

- A refactor proposed where a one-line fix works.
- A new class where a helper method is enough.
- An interface with a single caller.
- A rewrite of a working method to add a small feature, instead of extending it.
- A design pattern introduced without a concrete second use case.
- A "while I'm here" refactor bundled into a bug fix.

## 5. Root cause gate

Answer both questions in writing before you finalize a fix:

1. Am I fixing where the wrong behavior starts, or compensating for it downstream?
2. After this fix, can the same bug still happen through a different path?

If the second answer is yes, widen the fix or document the remaining risk.

## 6. Reject convenient fixes

Treat these as warning signs:

- A null check or condition that hides an error without explaining why it occurs.
- A display change when the bug is in how data is stored.
- A fix that works for the reported case but depends on an assumption that may not hold elsewhere.
- A workaround in the caller when the defect is in the callee.

## 7. State what you are not fixing

Every fix names what is out of scope and why. List related paths that may share the defect and that you did not touch. This prevents the false impression that the problem is fully solved.

## 8. Read before you claim

- Read the actual code, query or log before you describe it. Do not rely on names, memory or the ticket text.
- Trace the full path of the data, from the user action to storage and back, before you change anything.
- Check whether the behavior lives in a base class, a shared helper or a configuration, not only in the obvious place.
- Never invent identifiers, line numbers, results or records. If you could not verify something, say so.
- For an error, an exception or a failure that was just reproduced, read the logs before you form a theory. Logs may rotate, so check the current file and the recent rotated files that cover the time of the action.
- For a UI defect, inspect the browser console, the network response, the rendered markup and any partial-update response before you change server code.
- Say which statements are confirmed, which are inferred and which are unknown.

## 9. Change one thing at a time

- Make one change, then check its effect. Several simultaneous changes make a failure impossible to isolate.
- Keep bug fixes and refactoring in separate changes.

## 10. When you are stuck

- If the same fix fails twice, stop. Re-read the original requirement. The problem definition may be wrong.
- Do not try a third time with the same approach. Diagnose the cause and choose a fundamentally different approach.
- Say what you know, what you do not know, and what you need.
- If requirements conflict, report the conflict. Do not silently pick one.

## 11. Ask when it matters

Stop and ask the user when:

- A requirement is ambiguous and the choice affects behavior, data or security.
- The target (environment, branch, record set) differs from what the conversation assumed.
- An action is hard to reverse.
- Evidence is missing and the next step would be a guess.
