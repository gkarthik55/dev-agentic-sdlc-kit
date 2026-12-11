# Local Knowledge and Context

Load less, and load it only when needed. This keeps the AI focused, lowers cost and reduces wrong answers. It applies to every task.

## The knowledge folder

`paths.knowledge_dir` (default `.agentic-sdlc/knowledge`) holds what the project already knows.

| Item | Purpose |
|---|---|
| `project-index.md` | The entry point. A short table of topic notes, with one line each saying when to read it. |
| Topic notes | One subject per file: architecture, business workflows, coding standards, environments and databases, troubleshooting. |
| `sources/` | Saved copies of tickets, wiki pages and similar. |

## Rules

1. **Start with the index.** Read `project-index.md` first. Open a topic note only when the task needs it. Do not load every note.
2. **Look locally before you fetch.** Check `sources/` and the topic notes before you call a tracker, wiki or code host.
3. **Mark every saved source.** The first two lines of a saved copy are `Source:` (ticket key or page link) and `Fetched:` (date). Say how old a source is when you rely on it.
4. **Refresh on purpose.** Fetch again only when the user asks, or when the source may have changed (for example, a ticket still being discussed).
5. **Keep two kinds of notes apart.**
   - Permanent knowledge goes in the knowledge folder: how the system works, standards, environments.
   - Task state goes in the tracking notes (`paths.tracking_dir`): what you found, decided and changed for one ticket.
6. **Point to the source.** When a note states a fact about code or a document, give the file path or link, so the reader can check it.
7. **Add knowledge you proved.** After a task, offer to add a lasting fact to a topic note. Do not add guesses. Label an unverified claim as such.
8. **Keep it private and clean.** Saved sources follow `10-safety-and-data.md`: no credentials, and personal or health data is redacted or left out. Do not copy a saved source into a public place.

## If there is no index

Say so. Offer to create one from the starter template that setup writes, or to list only the topics the task needs. Do not invent a knowledge map.

## Keep the index short

An index that grows long defeats its purpose. If it passes about 30 lines, split topics into folders and link them from the index.
