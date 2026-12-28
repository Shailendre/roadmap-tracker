# Project constitution: AI Instructor

Version 0.2.0 · Ratified: pending (human approval at the Inception gate) · Last amended: 2026-12-27

These rules are non-negotiable. Every spec, plan, task and pull request is checked against them.
When a rule and a request conflict, stop and raise it. Don't work around it.
Amending a rule needs a version bump and a line in the change log at the bottom.

## I. Persistent for the streak, kind about life
The instructor always pushes for the streak, strict about the work and understanding about life.
- No copy, nudge or prompt may shame the learner for work, leave, illness, skips or rest (IN-8, ST-3).
- Pushing is bounded: after a "no" there is one alternative (the floor), and at most one last call per day. A second "no" is final for that day (PC-1, ST-2). Illness postpones and offers nothing else.
- The learner never has to give a reason for being busy (PQ-1, SC-7).
- *Test:* every learner-facing string from the instructor goes through a tone check in tests (a fixed list of banned phrasing plus an LLM-judge eval).

## II. Proof over claims
- A mission is proven only by submitted work plus an explanation (LP-2). "I watched it" never proves it (IN-6).
- Work without proof stays labelled *unproven* (LP-4). There is no hidden way to complete it.
- The instructor never claims to know something it can't observe (IN-9).

## III. Smaller before skipping
- Every mission has a 10-minute version (RM-5). The largest option that still fits the day is offered first, all in one set of choices.
- There is always a floor: the 10-minute version, and for quiz-enabled roadmaps the ≤ 5-min quiz from the learner's own notes (QZ-1). The floor works without AI (QZ-2).
- Postponed work moves forward in order. It never doubles up unless the learner asks (PC-5).
- After a break the learner gets a recap, never a backlog (PC-7).

## IV. Collect the minimum, and the learner owns it
- Store only what is needed to plan study time. Never read or store calendar titles, guests or locations (PQ-2).
- Everything the instructor remembers can be seen, corrected and deleted (IN-10). Learners can export everything and delete it permanently (PQ-4).
- The lock screen shows no personal details (PQ-3).
- Secrets and employer code are warned against at the point of submission (PQ-5), and are never written to logs.

## V. The core works without AI or a network
- The schedule, nudges, saved missions, timer and check-in work deterministically, with no LLM in that path (PQ-8).
- Today's mission, the timer, the check-in and offline packs work offline and sync later (PQ-7).
- The LLM sits behind an interface with a non-AI fallback. Its output is validated against a schema before use.

## VI. Time is correct
- All times are stored in UTC with the learner's IANA time zone. Rules are evaluated in local time and follow travel (PQ-6).
- Nudges fire within 60 seconds of the planned time. This is measured.
- Quiet hours, office hours, classes and protected days are hard constraints in the scheduler, not preferences (NU-5).

## VII. Spec first, test first
- No code without an approved `spec.md`, `plan.md` and `tasks.md` for that feature.
- Each acceptance scenario in a spec becomes an automated test before it is implemented (red, then green).
- Scheduling and rescheduling logic is pure and covered by property tests and time-travel tests.
- Every requirement ID in scope traces to at least one test.

## VIII. Simplest thing that proves the hypothesis
- Release 1 exists to prove one thing: a well-timed nudge with a smaller option gets studying done on days that would have been skipped.
- Anything not in the Release 1 list is out of scope unless a decision record adds it.
- Prefer one deployable service and one database until a measured need appears.

## Governance
- Phase gates (see `CLAUDE.md`) need explicit human approval, recorded in `aidlc/audit.md`.
- Decisions are recorded in `aidlc/inception/decisions.md` (ADR-lite: context, options, decision, consequences).

## Change log
- 0.1.0 (2026-12-27): initial draft derived from the requirements brief.
- 0.2.0 (2026-12-27): pivot (D11, D13). Principle I renamed and extended: always push for the streak, with bounded pushing. Principle III adds the quiz floor.
