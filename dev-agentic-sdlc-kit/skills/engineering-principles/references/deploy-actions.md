# Deploy Actions

How a developer applies a change to a running local or test environment depends on the kind of change. Several skills state the action (implementation, developer testing, review). This is the one place that defines the generic levels.

## Use the profile first

Read `conventions.deploy_actions` from the profile. It holds the real action names for the project's IDE or server, one per kind of change. If it is missing, use the generic levels below and say which one you chose.

## Generic levels

| Kind of change | Generic action | Profile key |
|---|---|---|
| Templates, styles, scripts or configuration files only | Refresh resources | `resources_only` |
| A change inside an existing method body, if the runtime can reload code in place (hot swap) | Reload classes in place | `method_body_change` |
| A new or removed method, field, class or annotation, or a changed signature | Rebuild and redeploy | `structural_change` |
| A packaging-level or server-configuration change, or anything that needs a full restart | Restart | `packaging_or_server_change` |

If several kinds apply, choose the most restrictive action.

## Hot-swap limits

Reloading code in place works only for changes inside existing method bodies. These need a redeploy or restart, because an in-place reload can fail silently or throw class-loading errors:

- Adding or removing methods or fields.
- Changing a method signature.
- Changing annotations that drive injection or lifecycle.
- Changing the interfaces a class implements.
- Changing interceptors or transaction attributes.

If unsure, choose the larger action. A failed reload can leave the server in an inconsistent state that is harder to debug than a clean redeploy. For a runtime with no hot reload (most interpreted or container-based setups), the levels reduce to: refresh, restart the process, rebuild the image.

## Where it is stated

The implementer states the action in the change summary. The developer tester confirms which action was applied before testing, because a wrong action means the change is not loaded and the test results mean nothing. The reviewer checks that the stated action matches the change.
