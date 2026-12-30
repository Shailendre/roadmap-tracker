# AI Instructor: how we build

This repo uses a hybrid of **AI-DLC** (the AI-Driven Development Lifecycle: phases with human approval gates and an audit trail) and **Spec Kit** (constitution, then spec, plan, tasks and implement for each feature).

- Source requirements: `docs/requirements/source-requirements.md` (verbatim, IDs are stable)
- Rules that always apply: `.specify/memory/constitution.md`
- Templates: `.specify/templates/`

## Lifecycle

```
INCEPTION (whole product, once)                  CONSTRUCTION (per unit / feature)            OPERATIONS
aidlc/inception/                                 specs/NNN-name/                              aidlc/operations/
 1 requirements-analysis.md  ── gaps, NFRs        1 spec.md      /specify  (what & why)        deploy, monitoring,
 2 decisions.md              ── open questions    2 clarify      /clarify  (resolve [NEEDS…])  4-week success metrics
 3 units-of-work.md          ── slicing + trace   3 plan.md      /plan     (how, tech, data)
        │                                         4 tasks.md     /tasks    (ordered, test-first)
        └── GATE: human approves ──────────────▶  5 code         /implement (one task at a time)
                                                  GATE after each step 1, 3 and 4
```

## Rules for Claude in this repo
1. **Never skip a gate.** At the end of each artifact, stop and ask for approval. Record the approval in `aidlc/audit.md` (date, artifact, approved by, notes).
2. **Ask, don't assume.** Mark unknowns `[NEEDS CLARIFICATION: …]` in specs. Put product-level questions in `aidlc/inception/decisions.md` as multiple-choice questions with a recommended option.
3. **Trace everything.** Every user story, task and test cites requirement IDs (e.g. `NU-3`). Keep `aidlc/inception/units-of-work.md#traceability` current.
4. **Constitution check** in every `plan.md`. A violation needs a written justification, or the plan is rejected.
5. **Test first.** Acceptance scenarios become failing tests before implementation (constitution VII).
6. **Scope = Release 1** unless a decision record says otherwise.
7. Keep artifacts short. Specs describe *what/why* with no technology choices. Plans hold *how*.

## Slash commands
`/specify <unit>` · `/clarify` · `/plan` · `/tasks` · `/implement` · `/analyze` (checks the spec, plan and tasks agree with each other and with the constitution) — see `.claude/commands/`.

## Current state
- The product is a learning tracker and journal with motivation design built in (D11–D21). Requirement order: addendum D > C > B > A > source.
- Unit 000 `specs/000-roadmap-to-plan/spec.md` is approved, and so are its plan, design (`plan.md`, `design.md`, `data-model.md`, `research.md`, `contracts/`) and `tasks.md` (104 tasks). Phases 1–8 (T001–T075) are done and approved; T076 (live Claude demo, SC-004 cost) waits for the learner's API key. **Now: Phase 9 (US7), change the plan in plain words.** How to run it locally: README.md. Local stack: Podman + `supabase start` (see quickstart.md).
- Then revise `specs/001-daily-loop-journal` (6 pivot changes at the top of the file, plus MO-2, MO-3, MO-4 from addendum C, and open decision D26: the daily push).
