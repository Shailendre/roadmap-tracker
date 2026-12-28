2 Inception 1: Requirements analysis

Status: **DRAFT, awaiting approval** · Source: `docs/requirements/source-requirements.md`

## 1. Intent
> **Pivot (2026-12-27, D11):** this is now a general **learning tracker and journal**, with an MVP for technical roadmaps. The new hypothesis: *a plan built from my own roadmap and policy, plus flexible same-day options and a 5-minute floor, keeps me from skipping days.* See `docs/requirements/addendum-2026-12-27b-pivot-learning-tracker.md`. The original intent is kept below for history.

Prove that **a well-timed nudge with a smaller option gets a learner studying on days they would have skipped.**
Everything in Release 1 serves that hypothesis.

## 2. Actors
| Actor | Notes |
|---|---|
| Learner | Professional, student or both (SC-1). In R1 this is probably just the builder (see decision D1). |
| Instructor | AI persona, one per roadmap. It shares the learner profile and schedule (IN-4). |
| Scheduler | Deterministic system actor. It fires nudges and moves sessions, and must work without AI (PQ-8). |
| Messaging channel | External: where nudges arrive and replies come from (D2). |

## 3. Domain glossary
| Term | Meaning |
|---|---|
| Roadmap | A goal broken into ordered **stations**. One roadmap is *active* (RM-9). |
| Station | A group of missions that ends with a showable **project** (RM-6). |
| Mission | The smallest unit of work, with a clear finish. It has `full`, `ten_minute` and optional `offline` variants (RM-5). |
| Slot | A confirmed recurring study window in the learner's week (SC-5). |
| Session | One planned occurrence of a slot on a date, bound to a mission variant. |
| One-off plan | A plain-words exception, such as "out Friday evening" (SC-7). It marks time busy with no reason needed (PQ-1). |
| Protected day | A day with no nudges and no study expected, such as a trip with no internet (PC-4, NU-5). |
| Day-change option | One of the five replies: **start · 10 min · later · offline · not today** (NU-2). |
| Proof | Submitted work plus the learner's explanation, scored by the instructor (LP-2, LP-3). |
| Study day | A day that counts toward the 70% target. Definition pending (D5). |

## 4. Non-functional requirements (from PQ-* and the constitution)
| NFR | Target | Source |
|---|---|---|
| Nudge timeliness | p99 ≤ 60 s after the planned time | PQ-6 |
| Time zone | Follows the learner's current zone when they travel | PQ-6 |
| Offline | Today's mission, timer, check-in and offline pack work with no network, and sync later | PQ-7 |
| AI outage | Schedule, nudges and saved missions are unaffected | PQ-8 |
| Privacy | Busy time with no reason; no calendar titles stored; nothing personal on the lock screen; export and hard delete | PQ-1–4 |
| Secrets | Warning on submit; no secrets in logs | PQ-5 |
| Cost | Monthly AI spend cap | D7 |

## 5. Gaps, ambiguities and conflicts found
These need an answer or an explicit assumption before the matching unit is specified.

| # | Issue | Refs | Proposed assumption |
|---|---|---|---|
| G1 | **How long is the "gap after work"?** Test 1 says no slot before 7:30 pm (6:30 pm finish + 1 h commute). That implies a gap of 0 after the commute, but SC-5 says "with a gap". | SC-5, Test 1 | Default gap of 30 min after arriving home, which the learner can change. So the first suggestion is 8:00 pm, which still passes Test 1. |
| G2 | **What are the "five day-change options"?** The release table says "all five day-change options". Is that the NU-2 replies, or the six rows of the situation table? | NU-2, PC table | The five NU-2 replies. The situation rows are handled by how "later", "offline" and "not today" are interpreted. |
| G3 | **What does "later" mean?** Is it later today, and if so, when? How does it interact with the NU-3 follow-up? | NU-2, NU-3 | "Later" offers the next free window today. That counts as the reply, so the 20-min follow-up is cancelled. |
| G4 | **What is "a break"?** PC-7 (recap) and the success metric "comes back within two days of a break ending" both need it defined. | PC-7, metrics | A break is ≥ 2 consecutive agreed days postponed or protected. |
| G5 | **Is illness a declared state?** The situation table says illness postpones with no alternative. Is that a reply option, or detected from words? | PC table, IN-8 | Detected from a plain-words reply ("not well"), with "not today" as the fallback. No reason is ever required. |
| G6 | **What drives the finish date?** RM-7 and PC-6 need an estimate of each mission's duration. | RM-7, PC-6 | Each mission carries an estimated number of minutes. Finish date = remaining minutes placed into future confirmed slots. |
| G7 | **IN-3 says each instructor is "an expert"**, but RM-3 (web sources) is Release 2. Where does R1 subject knowledge come from? | IN-3, RM-2, RM-3 | R1 uses LLM knowledge plus the roadmap the learner pastes (RM-2). Source links are not checked in R1 (PQ-9 is R2), so they are labelled "unverified". |
| G8 | **What is the scope of "Rotating shifts"?** | SC-2 | R1: a repeating N-week pattern. Ad-hoc rosters come through one-off plans. |
| G9 | **How does LP-6 gamification interact with the no-shaming rule?** Broken streaks could feel shaming. | LP-6, IN-8 | Protected and declined days don't break streaks. The streak counts study days only against *agreed* days. |
| G10 | **What does "plain-words reply" parsing depend on?** NU-4 and SC-7 depend on the LLM, but PQ-8 says nudges must work without AI. | NU-4, PQ-8 | The buttons always work deterministically. Free text needs the LLM. When it's down, the reply is "I'll update the plan when I'm back online; use the buttons for now." |
| G11 | **The quiet-hours source is undefined.** | NU-5 | Derived from sleep (SC-4), plus a learner-set quiet window. |
| G12 | **PQ-3 versus IN-2.** The lock screen hides personal details but must still show the instructor name. | PQ-3, IN-2 | The lock screen shows "Professor Agenty: time for tonight's session". The mission name appears only after unlock. |

## 6. Acceptance tests mapped to requirements
| Test | Covers |
|---|---|
| 1 Office 9:30–6:30 + commute | SC-2, SC-5, NU-5 |
| 2 "stuck at work until 9" | NU-4, PC-1, RM-5 |
| 3 Out Friday evening | SC-7, PC-1, PC-2 |
| 4 Four-day trip with no internet | SC-7, PC-3, PC-4, PC-6, NU-5 |
| 5 Return from trip → recap | PC-7 |
| 6 "I finished the video" | IN-6, LP-2, LP-4 |
| 7 Second roadmap | IN-1, IN-4, RM-9 |

## 7. Approval
- [x] Gaps G1–G12: assumptions accepted or corrected
- [x] Decisions D1–D8 answered (`decisions.md`)
