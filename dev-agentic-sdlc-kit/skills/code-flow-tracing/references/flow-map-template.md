# Flow Map Template

```markdown
# Flow map: <short title>

## Question
<one line: what is traced and why>

## Entry point
<screen, API, job or data> at `<path>:<line>`

## Flow
1. `<path>:<line>` `<Class.method>`: <what it does>
2. `<path>:<line>` `<Class.method>`: <what it does>
3. ...

Optional tree:

    Entry
     └─ Controller.method
         └─ Service.method
             ├─ Converter.toEntity
             └─ Repository.save

## Data
| Item | Set at | Read at | Stored in |
|---|---|---|---|
| <field> | `<path>:<line>` | `<path>:<line>` | <table.column> |

## Parallel paths
- <other writer or caller> at `<path>:<line>`

## Edges
- Validation: <...>
- Permissions or tenant checks: <...>
- Transaction and cache: <...>

## Reusable pieces
- `<path>`: <helper, converter or pattern to match>

## Impact area
- Depends on this flow: <files, screens, APIs>
- Covered by tests: <test files, or "none found">

## Unknown
- <what you could not find or could not read, and why>
```

Rules:

- Every line in Flow, Data and Parallel paths has a real path and line number.
- Mark inferred items with "(inferred)".
- Keep the map to one page. Link to files. Do not paste long code.
