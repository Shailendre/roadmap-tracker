# Inception 3: Units of work (MVP, after the pivot)

Status: **APPROVED v2, amended v2.1** (2026-12-27, D18–D21) · Precedence of requirements: addendum D > C > B > A > source. Amended v2.2 2026-12-30 (D22).

Each unit becomes one Spec Kit folder `specs/NNN-name/`, which goes through specify, clarify, plan, tasks and implement.
**First daily use** comes once 000 and 001 are done. Each later unit adds to the loop you're already using.

## Units

| # | Folder | Goal | Requirements | Acceptance tests |
|---|---|---|---|---|
| 000 | `000-roadmap-to-plan` | **P1:** week + "when…, I will…" slots, roadmap + why + identity, AI breakdown of pasted text (or by hand), plan policy (targets, slot times, skips, streak rule, quiz floor), rough finish date, instructor. **P2:** plain-words plan changes, several roadmaps, the $10 cap. **P3:** deep link analysis. | RA-0–4, PP-1–7, MO-1, MO-2, GN-1, RM-1–9, PQ-9, IN-1–5, IN-9, SC-1, SC-2, SC-4, SC-5 | 1 (slot side), 7 |
| 001 | `001-daily-loop-journal` | Nudge at the slot time echoing the learner's "when…, I will…" plan, with today's mission and progress to the next station. Start or 10 min, then a timed session, then a note framed as an evening review, then a small-wins reflection. The full journal: calendar, by topic, edit and search. | NU-1, IN-2, PQ-3, PQ-5, PQ-6, PQ-8, LJ-2–LJ-8, CH-1, MO-2, MO-3, MO-4 | — |
| 002 | `002-flexible-day-schedule` | Later (+30 min, +1 h, pick a time), another day (the plan shifts, finish-date delta), can't today, a 20-min follow-up, quiet and protected hours, plain-words replies, recap after a break, plus **keeping the timetable current from Telegram**: a `📅 My schedule` button menu and plain words for today, one-off busy or free time, holidays and trips, and the regular week, with preview → confirm and one shared calendar | RS-1–3, TG-1–7, NU-3–5, PC-1, PC-2, PC-4–7, SC-7, PQ-1, D4, D22 | 1, 2, 3, 4, 5 |
| 003 | `003-streak-floor` | Streak engine following the policy's streak rule, skip allowance, last call (using the why and identity statement), the 5-min quiz floor from notes (pre-generated, recall-card fallback), best streak, kept %, fresh start, never miss twice, milestone badges | ST-1–3, QZ-1–3, PP-4, PP-5, PP-7, MO-1, MO-5, MO-6, IN-8 | — |
| 004 | `004-proof` | Submit code, output or a project with an explanation. The AI scores it with one strength, one fix and a follow-up. Resubmit or challenge the score. The unproven label. Hint before solution. Secrets warning. | LP-2–4, IN-6, IN-7, PQ-5 | 6 |
| 005 | `005-dashboard-report` | Per-roadmap dashboard (streak, best streak, kept %, minutes against target, day-type counts, skips against the allowance, station progress, badges, finish-date trend) and a weekly review in the evening-review style that uses the why | DB-1, DB-2, LP-8, MO-1, MO-4, MO-6 | — |
| 006 | `006-data-trust` | View, correct and delete instructor memory. Export and hard delete. Offline today-view and sync. | IN-10, PQ-4, PQ-7 | — |

Dependencies: 000 → 001 → (002, 003 can run in parallel) → 005. 004 can start after 001. 006 comes last; its deletion rules are designed in from 000.

## Traceability (MVP requirement → unit)
| Req | Unit | Req | Unit | Req | Unit |
|---|---|---|---|---|---|
| GN-1, CH-1 | 000, 001 | RA-1–3 | 000 | PP-1–3, PP-6 | 000 |
| PP-4, PP-5 | 000 (set), 003 (enforce) | RS-1–3 | 002 | ST-1–3 | 003 |
| QZ-1–3 | 003 | DB-1, DB-2 | 005 | LJ-2–LJ-8 | 001 |
| IN-1–5, IN-9 | 000 | IN-2 | 001 | IN-6, IN-7 | 004 |
| IN-8 | 003 (+ cross-cutting) | IN-10 | 006 | RM-1–9 | 000 |
| SC-1, 2, 4, 5 | 000 | SC-7, PQ-1 | 002 | NU-1 | 001 |
| NU-3–5 | 002 | PC-1, 2, 4–7 | 002 | LP-2–4 | 004 |
| LP-8 | 005 | PQ-3, PQ-6, PQ-8 | 001 (+ cross-cutting) | PQ-5 | 001, 004 |
| PQ-9 | 000 | PQ-4, PQ-7 | 006 | RA-0, RA-4, PP-7 | 000 (PP-7 also 003) |
| MO-1 | 000, 003, 005 | MO-2 | 000, 001 | MO-3, MO-4 | 001 (MO-4 also 005) |
| MO-5 | 003 | MO-6 | 003, 005 | MO-7 | later |
| TG-1–7 | 002 | | | | |

**Moved to later (D15, D20):** XP and levels (milestone badges are back as MO-6), anything social (MO-7), PC-3 (offline packs), LP-7 (distraction box), SC-3 (student timetable; one user, who is a professional), SC-8 (calendar connection), SC-9 (public holidays), PC-8, PC-9, NU-6, NU-7, LP-9.
**Replaced:** NU-2 → RS-1 · LJ-1 → PP-2 · D5 → D9 · D13 streak rule → D21 (PP-7).

## Success metrics instrumentation
From unit 001 onward: `session.planned`, `nudge.sent{delay_s, late}`, `nudge.answered{option}`, `session.started{variant}`, `session.completed{minutes, target}`, `note.saved`, `day.status{status}`, `system_miss`, `skip.used{within_allowance}`, `floor.completed`, `plan.shifted{days}`, `mission.proven`, `badge.earned{kind}`, `streak.reset{rule}`, `fresh_start.shown`, `break.ended`, `session.after_break`.
