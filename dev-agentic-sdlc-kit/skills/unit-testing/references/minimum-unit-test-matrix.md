# Minimum Unit-Test Matrix

Choose only the rows that apply.

| Changed code | Minimum unit tests |
|---|---|
| Service business rule | A valid result, invalid or missing input, and affected existing behavior. |
| Data conversion, transfer object to entity | The value is set, an optional value is cleared when null, and an unrelated existing value is preserved. |
| Data conversion, entity to transfer object | The expected display value, a missing optional relationship, and a legacy or null stored value. |
| Validation logic | A valid value, an invalid value, and a boundary value when a limit or range exists. |
| State transition | A valid transition, an invalid transition, and a complete target state. |
| Filter or de-duplication rule | An included item, an excluded item, and overlapping content that must not be excluded by accident. |
| Permission rule | An authorized result and a denied result. |
| Account or tenant rule | The correct account is accepted or returned. Another account is excluded or denied. |
| Error handling | The expected exception or failure result, and the entity or return state stays safe. |
| Shared utility | The changed behavior, plus one representative existing consumer or a documented broader risk. |
