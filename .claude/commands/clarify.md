---
description: Resolve ambiguities in the current spec with up to 5 targeted questions
argument-hint: [spec folder]
---
1. Open the newest `specs/*/spec.md` (or $ARGUMENTS). Scan for `[NEEDS CLARIFICATION]`, vague adjectives, missing edge cases and untestable criteria.
2. Ask the human up to 5 questions, one at a time, each multiple-choice with a recommended option (use AskUserQuestion).
3. After each answer, update the spec in place and append `- Q → A (date)` under `## Clarifications`.
4. Product-wide answers also go into `aidlc/inception/decisions.md`. Log the action in `aidlc/audit.md`.
