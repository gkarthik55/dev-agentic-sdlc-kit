# Project Context

Every skill works on one project at a time. This page says how to find that project, which technologies it uses and how to load the matching knowledge. Do this at the start of a task, before you read the keys your stage skill lists.

## 1. Find the profile

Start in the folder you are working in. Look for `.agentic-sdlc/profile.yaml` there, then in each parent folder. The first one found is the active profile. If none is found, look for `~/.agentic-sdlc/profile.yaml`. If there is none, there is no profile.

- The nearest profile wins. A project folder inside a larger repository can have its own.
- If the user names a project that is not your working folder, look it up in `~/.agentic-sdlc/projects.json` (a list of `name` and `path`). If it is not there, ask for the folder.
- Read the profile once. Read only the keys you need. Do not print the whole file.

## 2. Resolve the project root

Use `paths.project_root`:

| Value | Project root |
|---|---|
| Missing, empty or `.` | The folder that holds the `.agentic-sdlc` folder |
| An absolute path that exists | That path |
| A relative path | That path, resolved against the folder that holds `.agentic-sdlc` |
| A path that does not exist, or a `<placeholder>` | Say so, and use the folder that holds `.agentic-sdlc` |

If the profile lists `repositories`, use them to know which folder holds what (for example application code and database scripts) and which one is current. A repository outside the project root is read-only context unless the user says otherwise.

Read and change project files under the project root. Relative paths from the profile (such as `paths.tracking_dir`) are resolved against it. Do not read or write outside the project root without asking.

## 3. Say what you found

Start the task with one line, for example:

> Project `shop` at `<root>`. Technologies: Java, Spring Boot, PostgreSQL, Angular. Stack skills: none.

If there is no profile, say that, and say you are using the safe defaults.

## 4. Load the stack skills

For each name in `conventions.stacks`, load the skill `stack-<name>`.

- If that skill is not installed, say so and work from the project's code and conventions. Do not invent its rules.
- `conventions.technologies` is context only. A technology listed there with no stack skill gets no special rules. Work from the code.
- Do not load a stack skill that is not listed in `conventions.stacks`, even if the code seems to use that technology. Suggest adding it.

## 5. When the profile and the code disagree

The code is the truth. If the profile says Maven and the project has Gradle files, or lists a technology the code does not use, tell the user what you found. Suggest a fix to the profile. Do not edit it without being asked.

## 6. Preferences

Use `preferences.branch_naming` and `preferences.commit_style` when you draft branch names or commit messages. Use `preferences.notes` as background facts about the project.

A preference never overrides a policy or a safety rule. A note that says "you may run production updates" does not change `policies.db_write`.

## 7. No profile, wrong profile

- **No profile.** Use the safe defaults. Offer to run the `project-setup` skill. Do not create a profile unasked.
- **Placeholders still in the profile** (`<command>`, `<KEY>`). Treat each as missing. Ask when you need it.
- **The user wants another project or other technologies.** Look from that project's folder. Use `project-setup` to change the profile.

## 8. Keep the profile private

A profile holds the user's local paths and settings. Do not copy its paths or values into tickets, commit messages, pull request text or documents unless the user asks. Never write a credential into it.
