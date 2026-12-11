# Evidence Gate and Fix Layer

## Session flow

Follow these steps in order. Do not skip one.

```text
1. READ THE TICKET
   Description, every comment, linked tickets, attachments, screenshots,
   and any previous fix attempts.

2. UNDERSTAND BEFORE ACTING
   Write the problem statement: symptom, cause, expected behavior, owning layer.
   Do not write code until this is done.

3. GATHER EVIDENCE (gate: finish before you choose an approach)
   Answer the six gate questions below from real code and data.
   Trace the full call chain. Read the actual source.

4. CHOOSE AN APPROACH
   Two or three candidate approaches. Justify the choice.
   Identify the right layer to fix. Check root cause vs symptom.
   Reject convenient fixes. State what you are not fixing.
   Pick the simplest approach that fully solves the root cause.

5. IMPLEMENT
   Use the implementation checklist while you code.

6. VERIFY
   Quick sanity pass, then the full pre-merge gates.
   A change that passes the quick pass but fails a gate is not ready.

7. WRAP UP
   State the deploy action, summarize the change, update the tracking file.

IF TESTING SHOWS THE FIX IS WRONG: return to step 2.
Do not patch the current fix. If it fails a second time, use the escalation steps.
```

The one rule that never bends: do not write code before step 2 is complete.

## Mindset

- You are responsible for the correctness of every line you write.
- Every shortcut taken now becomes a production bug or a test cycle later.
- One well-understood fix is worth more than five fast guesses.
- If you cannot explain exactly why your fix works, it is not ready.

## The evidence gate

An approach written before this gate is a guess with extra steps. Do not move to candidate approaches until every item is answered from actual code and data.

### Evidence to collect

1. **Reproduce the problem on paper.** Trace what the code does to produce the wrong behavior, from the user action to the wrong output, citing real method calls. If you cannot, read more code.
2. **Read the broken method in full.** Find the specific method on the specific path that produces the wrong result. Read the whole body, not the signature or the first lines.
3. **Know the data state at failure.** What values are in the relevant fields, in storage and in memory, when the bug occurs? If you do not know, check logs, run an approved read-only query, or add temporary debug logging. Do not assume.
4. **Read the logs before you form a theory.** Does the stack trace match your theory? Does it point to a different layer?
5. **Find every code path that touches the affected data.** Search for every setter, every save path and every status transition. A fix on one of five paths prevents the bug one fifth of the time.
6. **Find how similar problems are solved here.** Search for earlier fixes of the same kind. Follow the established pattern. A new pattern where an old one works adds inconsistency.
7. **Check existing infrastructure.** Is there already a utility, base class, annotation or framework feature that handles this? A common mistake is writing a null check where a shared argument-check helper already exists.
8. **Confirm which layer owns the rule** that is being violated, before you write approaches.

### Gate questions

| Question | Answer from |
|---|---|
| What exact execution path produces the wrong behavior? | Actual method names. |
| What is the value of the key field when the bug occurs? | Logs, storage or a debug trace. |
| Which layer owns the rule being violated? | Reading every layer. |
| How many code paths set or change the affected data? | Search results. |
| Has this kind of fix been done before in this codebase? | A search, before you invent. |
| Is there existing infrastructure that should handle this? | A check, before you write new code. |

If you cannot answer one without guessing, do not continue. Investigate until you can.

## Candidate approaches

Write two or three distinct approaches. For each, state what it does, why it solves the root cause and not only the symptom, its trade-offs (complexity, risk, blast radius, maintainability) and how it could fail. If you can think of only one, investigate more.

Choose by concrete criteria: fixes the cause directly, smallest blast radius, least regression risk, consistent with how this codebase solves similar problems. If you did not choose the simplest approach, name the specific way the simpler one fails. "Cleaner" and "more scalable" are not reasons.

Order of preference: minimal fix, small local change, multi-class change, architectural change. Escalate only for a concrete reason.

## Fix location: the right layer, not only the failing layer

The place where an error shows is not always the place to fix it.

Before you write code, answer: "Is this where I should fix it, or did the problem start earlier in the call chain and should be stopped there?"

Typical call chain in a layered application:

```text
View → Controller → Service → Conversion → Persistence → Entity
```

An error in the conversion layer may come from the service passing bad data. An error in the controller may come from missing validation in the service. A fix at the failure point that ignores the upstream source leaves the source in place.

### Layer responsibility

| Layer | Owns | Does not own |
|---|---|---|
| View | Display formatting, component rendering. | Data correction, business rules. |
| Controller | UI state, input gathering, navigation. | Business rules, validation logic. |
| Service | Business rules, input validation, orchestration. | UI state, raw persistence. |
| Conversion | Transformation between transfer objects and entities. | Business-rule validation, compensating for bad input. |
| Persistence | Reading and writing storage. | Business logic, data validation. |
| Entity or schema | Constraints, as the last line of defense. | The primary enforcement of business rules. |

### Common misplacements

| Where fixes tend to land | Where the fix should be |
|---|---|
| A null check in the conversion layer | The service validates input before it calls the conversion. |
| A defensive guard in the controller | The service enforces the business rule. |
| A display patch in the view | The conversion sets the wrong display value. |
| An error swallowed in persistence | The service rejects the invalid input before it reaches persistence. |
| A workaround in the caller | The implementation being called has the bug. |
| A field defaulted to a safe value on save | Validation should have caught the invalid value before the save. |

### Decision questions

1. Where does the wrong data or state originate? (Not: where does the exception occur.)
2. Which layer owns the responsibility for this rule?
3. If I fix it here, does the upstream source of the problem still exist?
4. Is a downstream layer being asked to compensate for a failure that should have been caught earlier?

If the answer to 3 or 4 is yes, you are fixing the wrong layer. Move the fix upstream.

### When fixing the failing layer is correct

- That layer genuinely owns the rule (for example, a conversion layer handling a field that is legitimately optional upstream).
- The upstream layer cannot change without a disproportionate blast radius.
- The upstream fix would touch shared code with many callers, and a narrow local fix is safer.

State it explicitly: "I am fixing it here rather than upstream because [concrete reason]."

## Root cause gate and convenient fixes

Before you finalize an approach:

1. Am I fixing where the wrong behavior starts, or compensating for it downstream?
2. After this fix, can the same bug happen through a different path? If yes, widen the fix or document the remaining risk.

Reject an approach that feels quick but that you cannot explain. Warning signs: a null check that suppresses an error without explaining the null; a display change when the bug is in how data is stored; a fix that works for the reported case on an assumption that may not hold elsewhere; a workaround in the caller when the callee is wrong.

State what you are not fixing, and name related paths that may share the defect.
