# Research: Codebase Investigation and Output

## Codebase investigation

Search the application code to understand behavior at the application level.

- **Entity mapping.** Search for the table name in entity annotations or mapping files. This gives you the fields, keys and relationships the application believes in.
- **Cascade rules.** Look at the relationship annotations and their cascade and orphan-removal settings on the entity. A cascade can delete rows you do not intend to.
- **Services that change it.** Search for the entity class name in services. They show the rules the application applies when it saves, voids or deletes this record.
- **Outbound events.** Search for event publishing (create, update, delete) tied to the entity. Services typically publish events after a save. **A direct database fix raises none of them,** so note which events the application would have sent. Downstream systems will not see the change unless someone sends it separately.
- **Named queries.** Named query annotations reveal common access patterns and the filters the application uses, such as soft-delete and account filters.
- **Permissions.** Note which role or permission code guards the operation in the application. A data fix bypasses it, and the reviewer should know.

Where these live depends on the framework. Search for the table name and the entity class name.

## Related records investigation

- Identify child tables through foreign keys that point at the target.
- Check whether related records need coordinated updates.
- Verify whether the application expects consistency across related records (for example a snapshot or history table that mirrors the main table).
- Check whether a related table has no audit table, so a delete there cannot be recovered. Prefer a soft flag over a delete in that case.

## Output format

```text
Table: <table_name>
- Has account column (if the schema uses one): yes/no
- Has audit-source column (if the schema uses one): yes/no
- Has soft-delete columns (if the schema uses them): yes/no
- Key columns: [relevant columns]
- Foreign keys: [relationships]

Related tables that may need updates:
- <related_table> via <foreign_key_column>: reason it might need updating

Application side effects:
- Outbound events: yes/no, [details]
- Cascade rules: [details]
- Permission checks: [details]

Recommendation:
[Proposed approach for the data fix, to be confirmed by the user before scripting]
```

## Handing back

Research output is input to the script, not a finished script. The critical rule of this skill applies: never add an operation to a data-fix script based on research alone. Present the findings and get explicit user confirmation first.
