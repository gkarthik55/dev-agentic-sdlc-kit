# First-time setup

Setup connects the kit to **your** project. It asks a few questions, detects your technology stack, asks you to confirm, and saves a small profile on your machine. After that, every skill knows where your project is, which technologies it uses and how you like to work.

It takes a few minutes. You need Python 3.8 or later. Setup uses only the standard library.

## Quick start

```bash
git clone <this-repository-url> dev-agentic-sdlc-kit
cd dev-agentic-sdlc-kit
python3 scripts/setup.py
```

Press Enter to accept the value in `[brackets]`. Type `q` at any question to quit. Nothing is written until you confirm at the end.

## The questions

| Step | Question | What happens |
|---|---|---|
| 1 | **Where is your project?** | You type the folder. Enter uses the current folder. The kit's own folder is always refused. Your home folder, or the top of a drive, is refused with `--yes` and needs an explicit confirmation when you answer the questions. |
| 2 | **Which technologies does it use?** | Setup reads your project files (it never runs them), shows what it found and which file showed it, and asks you to confirm. You can use the detected stack, the default stack, or type your own list. |
| 3 | **Build and test commands** | Suggested from your build files. Accept, change or skip. |
| 4 | **Safety policies** | Keep the strict defaults, or loosen one at a time. |
| 5 | **Connected tools** (optional) | The names of the issue tracker, database or log tools your AI tool can use. Skip if you have none. |
| 6 | **Project preferences** (optional) | Branch naming, commit style, the folder for ticket notes, and short notes for the AI. |
| 7 | **AI tools** | Which tools get the skills. Folders already in your project are preselected. |
| 8 | **Review and save** | You see a summary and confirm. Then the files are written. |

### The default stack

If you pick the default, you get this stack. Every item can be changed.

| Category | Technologies |
|---|---|
| Backend | Java, Spring Framework, Spring Boot, Microservices |
| Messaging | Apache Kafka |
| Databases | SQL, PostgreSQL, Oracle Database |
| Cloud | AWS |
| Frontend | JavaScript, TypeScript (added for Angular), Angular, HTML, CSS |
| Build tools | Maven, Gradle |
| Testing | JUnit, Mockito |

Technologies that other technologies need are added for you, and setup tells you which. Spring Boot adds Spring and Java. Angular adds TypeScript, JavaScript, HTML and CSS. A database adds SQL.

You can save your own technologies and preferences as a personal default for new projects. Setup offers this at the end. The default is stored in `~/.agentic-sdlc/defaults.json`. It never holds a path.

### Technologies and stack skills

The list of technologies is in `skills/project-setup/assets/stacks.json`. Setup records your technologies in the profile, so the AI knows what the project uses. The kit ships **no technology rules**. For Java, Spring, Kafka, SQL, AWS, Angular and the rest, the AI works from your code and its own knowledge.

If you want rules of your own for a technology, write a **stack skill** named `stack-<name>` (see [customization](customization.md)). Set that technology's `skill` field in the catalog, or type `stack-<name>` in your list. Setup then lists it in the profile and installs it, and leaves out stack skills you did not choose.

You can type a name that is not in the list. It is kept as a note under `other`.

## What setup writes

| What | Where | Notes |
|---|---|---|
| Your profile | `<project>/.agentic-sdlc/profile.yaml` | Readable, commented, safe to edit. Written with permissions only you can use, where the system allows it. |
| Git exclusion | `<repository>/.git/info/exclude` | One line that keeps `.agentic-sdlc/` out of Git. This file is local and never committed. Your tracked files, including `.gitignore`, are not changed. |
| A project list | `~/.agentic-sdlc/projects.json` | The projects you set up. Used by `--list`. |
| Your defaults | `~/.agentic-sdlc/defaults.json` | Only if you ask for it. |
| Skills | `.claude/skills`, `.kiro/skills`, `.agents/skills`, `.cursor/skills` | Only for the tools you choose. Stack skills you wrote are installed only if your stack lists them. |
| Instructions | `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` | A short block between marker comments, in a new file if there was none. Your own text is not touched. |

The skills and instruction files are normal project files. Decide for yourself whether to commit them. The profile holds your local paths and personal settings, so it stays out of Git.

Nothing in the kit repository is changed. The profile is never written there.

## Several projects

Run setup once for each project. Each one gets its own profile, so each can have its own stack, commands and preferences. A skill uses the profile nearest to the folder it is working in: it looks in the working folder, then in each parent folder.

```bash
python3 scripts/setup.py --project ~/work/shop
python3 scripts/setup.py --project ~/work/billing --stack "python, postgresql, aws"
python3 scripts/setup.py --list        # the projects you have set up
python3 scripts/setup.py --remove shop # forget one (its files are not touched)
```

## See what the skills will use

```bash
python3 scripts/setup.py --show --project ~/work/shop
```

This uses the same lookup rules as the skills. It prints the profile that was found, the project root, the technologies, the stack skills, and which of them are installed for each AI tool. It warns if the project folder moved.

## Project instructions (steering file)

Setup also writes `.agentic-sdlc/project-instructions.md`. It is a short Markdown summary of the profile: the project, the repositories, where the logs are, how a change is applied, the safety rules and the connected tools. Kiro calls this kind of file a steering file. Other tools call it project instructions.

- The installer adds one line to `AGENTS.md` that tells the AI to read this file at the start of a task. This works in every tool that reads `AGENTS.md`.
- The file holds local paths, so it stays in the private `.agentic-sdlc` folder, which setup keeps out of Git.
- It is generated. Edit `profile.yaml`, then run `python3 scripts/setup.py --instructions --project <folder>` to refresh it.
- To make Kiro load it every time, copy it to `.kiro/steering/`.

To tell the AI where to look when something fails, fill in `diagnostics.logs` in the profile. List each log with its kind (`file`, `log-search` or `cloud-logs`), its environment and where it lives. For work across several repositories, fill in `repositories`.

## Project knowledge folder

Setup also creates the knowledge folder (default `.agentic-sdlc/knowledge`) with a starter `project-index.md`. The index lists your topic notes, such as architecture, workflows, standards, environments and troubleshooting, and says when to read each one. An existing index is never overwritten. Saved copies of tickets and pages go in `sources/`, each marked with where and when it was fetched. Change the folder with `paths.knowledge_dir` in the profile.

## Run without questions

```bash
python3 scripts/setup.py --project ~/work/shop --stack detect --tool claude --tool kiro --yes
```

`--yes` accepts every default and asks nothing, so it is also the way to run setup in a script. Use `--dry-run` first to see what would be written.

| Option | Meaning |
|---|---|
| `--project <folder>` | The project folder. Without it, setup asks. |
| `--name <name>` | The project name. The default is the folder name. |
| `--stack <value>` | `detect`, `default`, `custom`, or a list such as `"java, spring boot, kafka"`. `custom` needs a terminal. |
| `--tool <key>` | An AI tool to install skills for. Repeat for several. See `python3 scripts/install.py --list-tools`. |
| `--yes` | Ask nothing. Use the defaults and the options you gave. |
| `--replace` | Replace an existing profile. The old one is saved as `profile.yaml.<time>.bak` first. |
| `--dry-run` | Show what would be written. Write nothing. |
| `--show` | Show the profile the skills will use from `--project` or the current folder. |
| `--steering` | Use with `--instructions`. Also write the file to `.kiro/steering/project-instructions.md`, with `inclusion: always`, so Kiro loads it on every task. The file holds local paths: do not commit it. |
| `--instructions` | Regenerate `.agentic-sdlc/project-instructions.md` from the profile of `--project` or the current folder. Run it after you edit `repositories`, `diagnostics.logs` or the policies. |
| `--list` | List the projects you have set up. |
| `--remove <name or path>` | Remove a project from that list. Its files are not touched. |
| `--catalog <file>` | Use another technology list. |

With `--yes` and no `--stack`, setup uses detection when it finds something and the default stack when it finds nothing, and prints the stack it chose. Weak hints (such as a bare `microservices` guess) are left out in this mode. If the project already has a profile, `--yes` keeps it. Add `--replace` to replace it.

## Change or redo the setup

Run setup again. If the project has a profile, setup asks whether to keep it, replace it or cancel. Replacing saves a backup. You can also edit `.agentic-sdlc/profile.yaml` by hand. After you change the stack, run setup with `--tool` again so the matching stack skills are installed and the old ones are removed.

## Without the command line

If you prefer to stay in your AI tool, ask it to use the `project-setup` skill. It asks the same questions in chat, detects the stack by reading files, shows you the profile and writes it only after you approve.

## Privacy

- Setup reads file names and a few build, dependency and configuration files that name technologies (such as `pom.xml`, `package.json` and `application.yml`). It checks them for technology names and prints only the file names. It does not open `.env` files or key files, run your code or build tools, or make any network call.
- The profile and the lists in your home folder stay on your machine.
- Setup refuses to write a profile that looks like it contains a credential. Never put a credential in a profile.
- The kit repository contains no personal, company or project data, apart from the author credit in the README and the license. `scripts/check_generic.py` checks this, and CI runs it.

## Troubleshooting

| Problem | Fix |
|---|---|
| "is the kit's own folder" | Give the path of your own project, not the folder you cloned the kit into. |
| "too broad for a project" | You gave your home folder or the top of a drive. Choose the project's own folder. |
| "no input is available" | Setup needs a terminal. Use `--yes` with the options you need. |
| Nothing detected | Pick the default stack or type your own list. Detection looks only at build and dependency files near the project root. |
| Wrong technology detected | Choose "no" at "Is this right?" and type your own list, or edit the profile. |
| The skills seem to ignore the stack | Run `--show`. Check that the stack skills are installed for your tool, and that you are working inside the project folder. |
| The project moved | Edit `paths.project_root` in the profile, or run setup again with `--replace`. |
| Both Maven and Gradle files found | Setup suggests Maven commands and tells you. Change them at the commands step. |
| `.git` is a file | Your repository is a worktree or a submodule. Setup prints the line to add to your exclude file or `.gitignore`. |

## Limits

- Detection is a hint based on file names and a few lines of content. It can miss a technology or find one that the project no longer uses. You confirm every result.
- Setup suggests commands for the project root only. A multi-module or multi-folder project may need different commands.
- Setup has been tested with scripted input and on sample projects. It has not been tested on Windows paths.
- The skills have not been run inside any AI tool. See [tool compatibility](tool-compatibility.md).
