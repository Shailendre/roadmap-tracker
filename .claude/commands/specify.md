---
description: Create specs/NNN-name/spec.md for a unit of work (Spec Kit "specify", AI-DLC Construction step 1)
argument-hint: <unit number or short feature description>
---
1. Read `.specify/memory/constitution.md`, `aidlc/inception/units-of-work.md`, `aidlc/inception/decisions.md` and `docs/requirements/source-requirements.md`.
2. Find the unit for "$ARGUMENTS". Create `specs/<NNN-name>/spec.md` from `.specify/templates/spec-template.md`.
3. Write user stories by priority, with Given/When/Then scenarios. Each FR cites requirement IDs. Reuse the matching "How we'll know it works" tests as scenarios word for word.
4. Mark at most 5 `[NEEDS CLARIFICATION]` items. Make informed defaults for the rest and list them as assumptions.
5. No technology choices. Stop, summarise, and ask the human to approve or run `/clarify`. Log the action in `aidlc/audit.md`.
