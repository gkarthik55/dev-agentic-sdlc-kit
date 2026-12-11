# Verifying a Supplied Cause, Proving It and Baselining It

Use this when a ticket arrives with a root cause already attached (a generated analysis, a developer's guess, a "please review" note), when a code location matches an error but nothing ties it to the reported case, or when someone says "this started in release X".

## Treat a supplied root cause as a claim

Every cited `file:line` can be checked. Do these in order:

1. Read each cited location at the build that produced the error. Confirm the code says what the analysis claims.
2. Check whether the proposed fix is **already in the code**. A partly applied fix is common.
3. Check whether the failing call is **already inside a try/catch**. If so, the exception does not propagate and the described failure chain is wrong. Also check that the method you read is the one that runs (an override, a different overload, a generated class).
4. Follow the control flow past the cited line. A claim that code is "never reached" is often false.
5. Look for **near-miss locations** the analysis missed: a second instance of the same bad pattern, or an unguarded call chain next to the one named.

Report what holds, what does not, and where the real location is. This step prevents a fix that changes nothing.

## A match is a candidate, not a root cause

A code location plus a matching log signature is a **candidate**. It becomes a root cause only when the record or event the reporter hit is shown to meet the failure condition **at the time of the error**.

1. **Find the record.** Use the audit trail, access log or request log to match the reporter's action and timestamp to the data.
2. **Check the state at the error time, not today.** Rows change after a ticket is filed. Use history, audit or versioned tables for the state at that time.
   - A history table usually points at its parent through a foreign-key column, not through its own `id`. Read the mapping first. A history query that returns zero rows is a warning sign of a wrong join, not proof of absence.
   - A row's "created by" and "last modified by" columns do not say who set a particular field. Attribute a field's value only from the consecutive history rows where it changed.
3. **Close the gap.** If the error trace came from other occurrences of the same failure, this check turns "inferred" into "proven" for this ticket.
4. **Protect data.** Report booleans and ordinal labels (`record_1`, `record_2`). Do not put identifiers, names or personal data in the conversation or on the ticket.

## Baseline a signature over the full retention

Never conclude "new in release X" from a short window. Chart the exact error signature (for example the throw site `File:NNN`) per day across the **full log retention**. If it appears near the oldest available data, it is chronic and no release explains it. Say so. A long window can also show the error on only a few scattered days, which ends a tidy regression story that a seven-day view supported.

## Mark every claim proven, inferred or unverified

Give each claim in the report one row. A claim with no source is cut.

| Claim | Source (tool and query, or file:line) | Status |
|---|---|---|
| The exception is thrown at `Foo:NNN` | Trace of the correlation ID, the same path in 8 of 8 other occurrences | inferred |
| The reported record met the condition at the error time | History table, state at the error time | **proven** |

- **proven**: shown directly for this ticket's record or event.
- **inferred**: true of other occurrences, or by reasoning.
- **unverified**: stated but not checked.

The wording of the conclusion follows the **weakest row the conclusion depends on**. If the root-cause row is not proven, say "candidate". Before you present, re-read every cited `file:line` at the deployed build. Line numbers are the most common error and the easiest to check.

## When nothing is found

A negative result is a finding. State what you searched, over what window, and what to ask the reporter for next (a correlation ID, an account, the browser console). Do not invent a theory to fill the gap.
