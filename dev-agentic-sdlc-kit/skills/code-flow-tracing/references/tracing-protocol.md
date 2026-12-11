# Tracing Protocol

## Where to start

| The question is about | Start at | Then follow |
|---|---|---|
| A screen or a field | The view file: search for the page title, label or field name | Binding, then the controller or handler, then the service, then the converter or mapper, then the entity or table |
| An API endpoint | The route or controller method | Request model, service, repository or data access, response model |
| A value that is wrong or missing | The place it is displayed, then every place it is set | The writers (save paths, imports, jobs), then the reader |
| A background job or message | The scheduler, listener or consumer | The handler, the services it calls, what it writes or sends |
| A data change | The table or column | Every writer: code, scripts, triggers, imports |
| An error | The last frame of the project's own code in the stack trace | The caller chain upward |

## Layer by layer

For each layer, read the method body and note:

1. **Entry:** who calls it, with what input.
2. **Work:** what it does to the data, in order.
3. **Exit:** what it returns, saves or sends.
4. **Edges:** null handling, validation, permissions, tenant or account checks, transaction boundary, cache.

Layers are usually view, controller, service, converter or mapper, repository or data access, entity, database. Names differ by stack. Use the technologies in the profile.

## Parallel paths

A value can be set in several places. Search for every one:

- Other callers of the same method.
- Other methods that write the same field or column.
- Imports, batch jobs, scheduled tasks and event consumers.
- Override or base-class methods.
- Database triggers and scripts.

If you find four writers and trace only one, the flow map is wrong.

## Large files

For a file over about 50 KB, search inside the file for the method name first. Then read only that section and its callers.

## History and context

Use read-only Git commands (log, diff, show) to see when a method last changed and why. A recent change near the flow is a clue, not a conclusion.

## Reuse check

Before you suggest new code later, note existing helpers, converters, validators and patterns that do the same job. Match the way the code base already does it.

## Impact area

List: the files and methods that depend on what you traced, the screens and APIs that use them, the data they touch, and the tests that cover them. Mark each as confirmed or inferred.
