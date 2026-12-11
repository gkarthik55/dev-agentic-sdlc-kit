---
name: project-setup
description: Guides a first-time setup of this kit for one project in conversation. Asks where the project is and which technologies it uses, detects the stack by reading project files, asks the user to confirm, and writes a local profile that stays out of Git. Use when no profile exists, when the user asks to set up or configure the kit for a project, or when the project path or technologies in the profile are wrong.
---

# Project Setup

This skill creates or updates the project profile through a short conversation. The profile records the project's location, its technologies, its commands and the user's preferences, so every other skill works on the right project in the right way. The shared rules in the `engineering-principles` skill apply, including its data-safety rules.

The same setup is available as a command. From your clone of the kit, run `python3 scripts/setup.py`. Use this skill when the user prefers to do it in chat, or the command is not at hand. The two produce the same profile.

## References

| Reference | Read when |
|---|---|
| `references/questions-and-profile.md` | Always. The questions to ask, the default stack, the safe defaults and the exact profile layout to write. |
| `references/detection-guide.md` | Before you detect the stack. How to read the project files safely and what each file means. |
| `assets/stacks.json` | To name technologies and for the detection rules. It is the single list of technologies. A technology's `skill` field is empty unless the user wrote a stack skill for it. |

## Process

1. **Look for an existing profile** as described in `project-context.md` of the `engineering-principles` skill. If one exists, show a short summary and ask whether to keep it, change it or replace it. Keep a copy of the old file before you replace it.
2. **Ask where the project is.** Suggest the current working folder. Check that the folder exists. Refuse the user's home folder and the folder of this kit as a project, and ask again.
3. **Detect the stack by reading files.** Follow `references/detection-guide.md`. Never run the project's code or build tools to detect anything.
4. **Ask the user to confirm the stack.** Show what you found and the evidence. Offer three choices: use what was detected, use the default stack, or type a custom list. Explain any technology that was added because another one needs it. Say which technologies have a stack skill and which do not.
5. **Ask for the commands and preferences.** Build, test and run commands (suggest from the files, and accept "none"), the language version where it matters, the branch and commit style, and notes about the project. Every answer is optional. Leave an unanswered value as a commented placeholder. Do not invent one.
6. **Keep the safe policies** unless the user chooses to loosen one. Explain each policy in plain words.
7. **Show the complete profile** and ask for approval. Then write it to `.agentic-sdlc/profile.yaml` under the project folder.
8. **Keep it out of Git.** If the project is a Git repository (a `.git` folder), ask to add `.agentic-sdlc/` to `.git/info/exclude`, which is a local file that is never committed. Do not edit the project's `.gitignore`. For a worktree or submodule (`.git` is a file), tell the user the line to add.
9. **Check the stack skills.** The kit ships none, so the list is usually empty and there is nothing to check. For each name in `conventions.stacks`, check whether the skill `stack-<name>` is installed. If one is missing, tell the user to run, from their clone of the kit, `python3 scripts/setup.py --project <path> --tool <tool>`, or the installer.
10. **Report** what was written and where, the stack skills that are present and missing, and what you did not verify.

## Stop conditions

Stop and ask the user when:

- The project folder is unclear, does not exist, or is the home folder or the kit's own folder.
- The user has not approved the profile text.
- An answer looks like a credential or a secret. Do not write it. Tell the user why.
- Detection found conflicting results (for example both Maven and Gradle files) and the user has not chosen.
- The existing profile cannot be read as YAML.

## Completion standard

The task is complete when a profile has been written with the user's approval, or the user chose to keep the existing one. The report names the file, the technologies and stack skills recorded, the Git exclusion status and every value left as a placeholder. Nothing was written without approval, and no credential is in the file.
