# Null Handling and Null-Failure Prevention

Apply during reviews to flag null-handling issues accurately. The examples use common Java idioms. Helper names and annotations differ by project and language. Use the project's own equivalents.

These are widely used conventions, not universal law. First read how the surrounding code handles nulls. Enforce a convention (a required-argument helper, a nullable marker, `Optional` returns) only where the project already follows it, and otherwise raise it as a suggestion. The data-loss rules (sections 4, 8, 9 and 10) apply everywhere.

## 1. Required-parameter guards

Check required parameters at the top of every public service or repository method, with the project's argument-check helper (for example `Objects.requireNonNull`, or a validation helper that throws an illegal-argument error with a clear message). Do not use it on optional parameters.

```text
Objects.requireNonNull(id,  "Argument [id] cannot be null");
Objects.requireNonNull(dto, "Argument [dto] cannot be null");
```

Flag: a missing check on a required parameter in a service is `[MAJOR]`.

## 2. Nullable contracts

Mark every method that can return null, and every optional parameter, with the language's nullable convention. This is the contract for callers.

```text
@Nullable
public RatingDto findCurrentRating(@Nullable Long customerId) {
    if (customerId == null) { return null; }   // guard clause, early return, no nesting
    ...
}
```

Flag: a method returns null without the marker, `[MINOR]`. A caller uses a nullable return without a null check, `[BLOCKER]`.

## 3. Guard clause, not deep nesting

For a nullable parameter, guard at the top and return at once. Do not bury the logic in nested null checks.

```text
// Correct
if (customerId == null) { return null; }
// the rest assumes customerId is non-null

// Wrong
if (customerId != null) { if (entity != null) { /* buried logic */ } }
```

Flag: a nullable parameter used in the body with no guard clause at the top, `[MAJOR]`.

## 4. Conversion to entity: both branches

For every optional reference or lookup field, handle both branches. If the null branch is missing, the field is never cleared on save, which causes stale-data bugs.

```text
// Correct, both branches
if (dto.getOptionalRef() == null) { entity.setOptionalRef(null); }       // clears the field
else { entity.setOptionalRef(reference(dto.getOptionalRef().getId())); }

// Correct, conditional form for the entity-to-transfer direction
dto.setOptionalRef(entity.getOptionalRef() != null ? wrap(entity.getOptionalRef()) : null);
```

Flag: only the non-null case is handled, `[BLOCKER]`.

## 5. Collections

Never iterate a collection or stream it without a null and emptiness check. Use the project's collection helper.

```text
if (CollectionUtils.isNotEmpty(entity.getItems())) { for (Item i : entity.getItems()) { ... } }
```

Flag: iteration or streaming without a guard, `[MAJOR]`.

Exception: a query's result-list method is documented to return a non-null, possibly empty list. A missing guard on it is `[SUGGESTION]`, not `[MAJOR]`.

## 6. Strings

Use the project's blank-check helper. Do not hand-write a null-and-empty test.

Flag: a hand-written check instead of the helper, `[MINOR]`.

## 7. Optional returns from repositories

Return an optional type from repository methods where a query returns zero or one result. Use the nullable marker for service methods that controllers call directly.

```text
public Optional<RecordDto> findByOrderId(Long orderId) {
    Objects.requireNonNull(orderId, "Argument [orderId] cannot be null");
    List<Record> list = query.getResultList();
    return CollectionUtils.isNotEmpty(list) ? Optional.of(convert(list.get(0))) : Optional.empty();
}
```

Flag: a repository returns raw null instead of an empty optional, `[MINOR]`.

## 8. Null checks after lookups

After any lookup by ID in a controller or service, null-check before access.

```text
Record entity = em.find(Record.class, id);
return entity != null ? convert(entity) : null;
```

Use a lookup that returns nothing when existence is uncertain. Use a lazy reference only when the key is known to exist, for example from a valid transfer-object field.

Flag: a lookup result used without a null check, `[BLOCKER]`.

## 9. Chained access

Guard the intermediate object inline.

```text
// Correct
view.setScore(dto.getRating() != null ? dto.getRating().getScore() : null);
// Wrong: fails if getRating() returns null
view.setScore(dto.getRating().getScore());
```

Flag: chained access with no guard on the intermediate, `[BLOCKER]`.

## 10. Unexpected null: log at error

When null appears on a path that should never produce it, log at error with context (entity type and IDs). Do not swallow it.

```text
LOGGER.error("Error archiving rating for entityId {} order {}", entityId, orderId, e);
```

Flag: an empty catch block or a silently swallowed unexpected null or exception, `[BLOCKER]`.

## Quick reference

| Scenario | Pattern | Severity if missing |
|---|---|---|
| Required parameter in a service or repository (if the project guards arguments) | Argument-check helper | Major |
| Method can return null | Nullable marker | Minor |
| Nullable parameter used in the body | Guard clause at the top | Major |
| Optional reference in the transfer-to-entity conversion | Both null and non-null branches | Blocker |
| Optional reference in the entity-to-transfer conversion | Inline conditional | Major |
| Collection before iteration or streaming | Emptiness helper | Major |
| String null or empty check | Blank-check helper | Minor |
| Repository "find one" | Optional return | Minor |
| After a lookup by ID | Null check before access | Blocker |
| Chained access | Inline guard | Blocker |
| Unexpected null or exception | Error log with context, not swallowed | Blocker |
