# Pre-Implementation Checklist

Run this before you write a line of code.

## Ticket understanding

- [ ] The full ticket is read: description and every comment.
- [ ] Acceptance criteria are identified and understood.
- [ ] Linked design or wiki pages are read.
- [ ] Attachments and screenshots are reviewed. They often show edge cases the text omits.
- [ ] If an earlier fix attempt exists (prior PR, comment or build), you understand why it failed and how this fix avoids the same failure.
- [ ] If the ticket was reopened, you read why, and you identified the new gap.
- [ ] If the ticket has been through two or more fix cycles, map the cycle before you code: what each commit fixed, what testing found each time, and what structural gap the cycle shows. Then audit the whole class of problem, not only the last report.
- [ ] The problem statement is written in one paragraph: symptom, cause, expected behavior, owning component.
- [ ] The root cause is identified, not only the symptom.
- [ ] Related or duplicate tickets are searched and reviewed.

### Ambiguous or missing requirements

- [ ] If the ticket is unclear about expected behavior, say so before you implement. Do not guess what the product owner meant.
- [ ] If requirements conflict with each other or with existing behavior, flag the conflict and ask. Do not silently choose one reading.
- [ ] If the described behavior matches no documented requirement or existing pattern, flag it as a possible enhancement, not a defect.
- [ ] Write down every assumption you make, and label it as an assumption in the tracking file.

### Scope discipline

- [ ] Implement only what the ticket asks for. If you find other bugs or improvements, suggest separate tickets. Do not bundle them in.
- [ ] If the scope is unclear ("fix the save": which save path, which fields?), clarify before you implement.

## Code understanding

- [ ] The full call chain is traced, from the entry point to storage.
- [ ] Every layer is read, not only the layer that looks broken.
- [ ] You identified how similar problems are solved in this codebase.
- [ ] You checked for existing utilities and helpers before you plan new ones.
- [ ] Every code path that sets the affected state is identified (search for all setters, not only the one that triggered the bug).
- [ ] Schema names are confirmed from entity mappings or migration scripts, not inferred from code names.
- [ ] You made no assumption about what a method does. You read its body.
- [ ] The fix layer is identified: which layer owns the rule being violated. The error location and the fix location are not assumed to be the same.

## Approach selection

- [ ] The evidence gate is complete. All gate questions are answered from evidence.
- [ ] Two or three candidate approaches exist, each genuinely different.
- [ ] For each: the mechanism, the link to the root cause, the trade-offs and the failure modes are stated.
- [ ] The chosen approach is justified by concrete criteria.
- [ ] The root cause vs symptom check is answered in writing.
- [ ] The fix layer check is answered: "Am I fixing at the layer that owns this rule, or only where the error shows?"
- [ ] "What am I not fixing?" is stated.
- [ ] The smallest viable approach is confirmed.
