---
description: Produce plan.md, data-model.md, contracts/ and research.md for an approved spec
argument-hint: [spec folder] [extra tech notes]
---
1. Refuse if the spec still has `[NEEDS CLARIFICATION]` or isn't approved in `aidlc/audit.md`.
2. Using `.specify/templates/plan-template.md`, fill in the technical context from decisions D3, D7 and D8, plus "$ARGUMENTS".
3. Fill in the constitution check honestly. Any violation needs a justification, or the plan must be redesigned.
4. Write `data-model.md` (with state machines for Session and Mission), `contracts/` (HTTP, webhook and LLM structured-output schemas) and `research.md`.
5. Stop for human approval. Log it in `aidlc/audit.md`.
