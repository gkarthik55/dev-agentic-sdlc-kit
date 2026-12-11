---
name: code-flow-tracing
description: Trace how a feature, field or workflow works through the code, from the screen or API entry point down to storage. Use when asked to explain how something works, find where a value is set or read, trace a call chain, find reusable code, or map the impact area of a change before design or implementation.
---

# Code Flow Tracing

Follow one flow through every layer and write down what the code actually does. The deliverable is a flow map with real file paths, method names and line numbers. This skill reads code only. It does not change code, run builds or write to trackers. It proposes no fix. Hand a defect to `defect-analysis` and a change to `feature-design`.

## Profile and policies

Read the active profile (see profile-contract.md and project-context.md in the `engineering-principles` skill). Read only these keys:

| Key | Use | If missing |
|---|---|---|
| `paths.project_root` | The project folder. Read and write project files there, and resolve relative paths against it. | Use the folder that holds `.agentic-sdlc`. Say which folder you used. |
| `repositories` | Other repositories that hold related code, such as database scripts. | Trace only inside the project root. |
| `conventions.technologies` | The technologies in use. This tells you which layers and files to expect. | Work from the code. Say that none were configured. |
| `conventions.stacks` | Stack skills with framework-specific search maps, if you wrote any. For each entry `<name>`, load `stack-<name>`. | Search from the code itself. |
| `capabilities.code_host_read` | Read pull requests and history for context. | Use the local repository's history. |
| `policies.git` | What you may do with source control. | Treat as `read-only`: log, diff, status, show. |
| `paths.knowledge_dir` | Saved architecture and workflow notes. Look here before you search. | Use `.agentic-sdlc/knowledge`. |
| `paths.tracking_dir` | Where the tracking notes live. | Ask the user. |
| `preferences` | The user's note preferences. They never override a safety rule. | Say that none were configured. |

Current user instructions and the profile take precedence over this skill.

## Rules

- Read the actual file before you describe it. Never assume a method does what its name says.
- Cite a file path and a line number for every claim. Do not invent class names, methods, tables or line numbers.
- Trace every layer, not only the one that looks relevant. Check base classes and overrides.
- Find every place that sets or reads the thing you trace, not only the first one.
- Separate what you read (confirmed) from what you infer (labelled) and what you could not find (unknown).
- Do not change files. Do not run builds, tests or the application.
- Do not put credentials or personal data in the map.

## References

| Reference | Read when |
|---|---|
| `references/tracing-protocol.md` | Always. Where to start by kind of question, how to follow each layer, and what to check on the way. |
| `references/flow-map-template.md` | Always, before you write the map. |

## Process

1. **State the question** in one line: what flow, value or behavior to trace, and why.
2. **Look locally first.** Check the knowledge folder for an existing note. Say if it is out of date.
3. **Pick the entry point** with the protocol: the screen, the API, the job, the message or the data.
4. **Follow the flow layer by layer** to storage. Read each method body.
5. **Find the parallel paths.** Other callers, other places that set the same state, imports, jobs, events.
6. **Check the data and transaction edges.** Where it is saved, loaded, converted, cached and committed.
7. **List reusable pieces** you saw: helpers, converters, validators, existing patterns to match.
8. **Map the impact area.** What else would be touched if this flow changed. Name tests that cover it.
9. **Write the map** in the template. Mark unknowns.
10. **Record it** in the tracking notes. Offer to save a lasting flow map in the knowledge folder, so the next task does not repeat the trace.

## Stop conditions

Stop and ask the user when:

- The question is too broad to trace. Offer two or three narrower flows.
- The entry point cannot be found after two searches. Say what you searched.
- The flow leaves the project root into code you cannot read. Say where the trace ends.
- The user asks you to change the code. Hand off to the right stage skill.

## Completion standard

The map states the question, the entry point, each layer with file path and line, the data it reads and writes, the parallel paths, the reusable pieces, the impact area and the unknowns. A partial map with clear unknowns is complete. A guess is not.
