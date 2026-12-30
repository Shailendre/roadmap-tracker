# Feature spec: 000-roadmap-to-plan: from a pasted roadmap to a plan you'll actually keep

Status: **APPROVED 2026-12-28** · Unit: 000 (`aidlc/inception/units-of-work.md` v2)
Requirements: RA-0–4, PP-1–7, MO-1, MO-2, GN-1, CH-1, RM-1–9, PQ-9, IN-1–5, IN-9, SC-1, SC-2, SC-4, SC-5 · Decisions: D1, D4, D7 ($10 per roadmap), D11, D14, D16–D21
> WHAT and WHY only. No technology choices. Precedence: addendum C > B > A > source.

## Goal
The product's priority is the **daily learning habit**: showing up, writing what you learned, keeping the streak. This unit gets the learner from "here's my roadmap" to **a plan they'll actually keep**, as quickly as possible:
- their real week, with each slot written as a "when…, I will…" plan;
- the roadmap broken into small missions;
- their own policy for how hard to push and how the streak works;
- their *why* and the person they're becoming;
- a rough finish date;
- a named instructor.

Deep analysis of the content (opening every link, measured lengths) is useful but secondary, so it's P3.

## The flow
```
1 My tentative week + "when…, I will…" slots ─▶ 2 Roadmap, goal, why + identity ─▶ 3 Quick breakdown (AI from text, or by hand)
   ─▶ 4 Plan policy (targets, slot times, skips, streak rule, quiz floor) ─▶ 5 Rough estimate + finish date ─▶ adjust
   ─▶ 6 Instructor (name, tone) ─▶ Accept ─▶ active roadmap with a day-by-day plan
   ┄┄ later (P3): deep analysis, which reads links, measures lengths and flags overlaps, budget and gaps
```

## User stories

### US1 (P1): Set up a tentative week, and make each slot a plan · Reqs: SC-1, SC-2, SC-4, SC-5, IN-4, MO-2
> Amended 2026-12-30 (D22): this week is a **tentative starting point**. Keeping it current day to day, from Telegram or the web, is unit 002 (TG-1–TG-7). Nothing here changes: availability is already versioned.
1. **Given** the learner says they are a professional, a student or both (SC-1), **Then** the app asks only the matching questions. In the MVP, a student is asked only for fixed commitments (SC-3 is later).
2. **Given** the learner enters office days, office hours, commute, regular late days and fixed commitments (gym, family time, sleep), **Then** the app builds the weekly availability. **Working days** are office days; **free days** are every other day.
3. **Given** a rotating shift, **Then** the learner can enter a repeating pattern of up to 4 weeks (G8).
4. _How we'll know it works, test 1:_ **Office hours are 9:30 am to 6:30 pm with a one-hour commute. The app suggests no slot before 7:30 pm and sends no nudge during work.** (The nudge half is checked in units 001 and 002.) With the default 30-min gap (G1), the first suggested working-day slot is 8:00 pm.
5. **Given** a suggested slot, **When** the learner confirms it, **Then** they finish the sentence **"After ⟨cue⟩, at ⟨time⟩, I will study at ⟨place⟩"** (e.g. "After dinner, at 8:30 pm, I will study at my desk"). The cue and the place are optional but encouraged. No slot is used until it's confirmed (SC-5).
6. The learner never has to give a reason for any busy time (PQ-1).

### US2 (P1): Bring my roadmap, my goal and my why · Reqs: RM-1, RM-2, GN-1, MO-1
1. **Given** the learner starts a roadmap, **Then** they enter the goal and the roadmap (both required), plus optionally their current skills, background, interests, budget and target date (RM-1).
2. **Given** the learner pastes a roadmap as text, links or both (e.g. the 18-course AIENG1000x list), **Then** the app accepts it as it is.
3. The learner chooses the kind: **technical** or **other** (GN-1). The kind only sets defaults.
4. The learner answers **"Why does this matter to you?"** and completes **"I'm becoming ⟨someone who…⟩"** (e.g. "an AI engineer who ships"). Both are optional, skippable and editable later. If they're blank, the instructor never invents them.

### US3 (P1): A quick breakdown into missions · Reqs: RA-0, RM-5, RM-6, IN-9
1. **Given** a pasted roadmap, **When** the learner asks for a breakdown, **Then** the AI turns the *text* into ordered **stations** and **missions**, without opening links. Each mission is sized for one session and has a full version, a **10-minute version** (RM-5) and a clear finish. Each station ends with a **project** to show someone (RM-6).
2. Every duration is labelled **estimated** (IN-9). The learner can edit any title, duration or order, merge or split missions, or mark them optional.
3. **Given** the AI is unavailable or the budget is used up, **Then** the learner can enter stations, missions and minutes by hand, and everything after this step still works (PQ-8).

### US4 (P1): Set how I'll get there, my learning plan policy · Reqs: PP-1–7
1. **Given** a new roadmap, **Then** the policy opens with these values. The learner reviews them and confirms each one, since this is *their* plan:

| Setting | Options / default |
|---|---|
| Target on a working day | 30 min |
| Target on a free day (weekend, holiday, leave, uncommitted) | 60 min |
| Slot time on a working day / free day | every confirmed slot (US1), each on its own weekdays; shown here, edited in step 1 (D23) |
| Skip allowance | 2 per month (number and period are editable: week, month or whole roadmap) |
| **Streak rule** (PP-7) | (a) skips within the allowance hold the streak, everything else resets it *(preselected)* · (b) every miss resets the streak, and the allowance is a budget only · (c) no allowance, every miss resets the streak |
| Quiz floor | on for technical, off for other |

2. The chosen streak rule is shown back in one plain sentence ("If you miss a day without using a skip, your streak restarts. Your best streak is always kept.").
3. **Given** the policy is changed later, **Then** it applies from the next day, and past days keep the rules that applied then (PP-6).

### US5 (P1): A rough but honest finish date · Reqs: RA-3, RM-7
1. **Given** the missions and the policy, **Then** the app shows the total hours, number of sessions, weekly load and a **finish date** (missions placed into future confirmed slots at the policy targets). It's labelled *estimate* until P3 analysis measures the content.
2. **Given** a target date, **When** the finish date is later, **Then** the app says so plainly and offers up to three fixes with their dates (e.g. "+15 min on working days → 3 Mar", "mark X optional → 17 Mar", "move the target date").
3. **Given** the learner edits durations, order, optional items or the policy, **Then** the estimate updates at once.
4. **Given** the learner accepts, **Then** the plan is fixed with a day-by-day mission order. The roadmap becomes active, and unit 001 nudges from it.
5. Video and course learning time is estimated at a visible, editable factor of **1.5 × the content length**.

### US6 (P1): Meet my instructor · Reqs: IN-1, IN-2, IN-3, IN-5, IN-9
1. **Given** a roadmap is being created, **Then** the app suggests **three instructor names** that fit the subject, and the learner picks one or types their own (IN-1). Without AI, the learner types a name.
2. The learner chooses a tone: **gentle, balanced or strict**. The default is balanced (IN-5).
3. The instructor keeps **teaching notes** for this roadmap: the goal, background, why, identity statement, weak spots the learner mentioned, and decisions made here. The learner can read them (IN-3; editing and deleting are unit 006).
4. The instructor's name appears on every screen and in every message for this roadmap (IN-2).

### US7 (P2): Change the plan in plain words · Reqs: RM-8, D4
1. **Given** an active roadmap, **When** the learner writes, e.g., "add a week on RAG before agents", **Then** the app shows the proposed change and its effect on the finish date, and applies it only after confirmation.
2. Done missions and their notes are never changed by a plan change.

### US8 (P2): Several roadmaps, one active · Reqs: RM-9, IN-4
1. _How we'll know it works, test 7:_ **The learner creates a second roadmap. It gets its own instructor and uses the existing schedule.**
2. Only one roadmap is **active** for nudges. Switching shows the effect on both finish dates.
3. A **later** list holds roadmap ideas (a title and a line of text) with no breakdown until one is promoted.

### US9 (P2): Stay inside the AI budget · Reqs: D7, PQ-8
1. Each roadmap has a lifetime AI budget of **$10** covering everything AI does for it.
2. Spent and remaining amounts are shown. Any step expected to cost more than $1 shows the estimate first.
3. At 80% the learner is told once. At 100%, AI features for that roadmap stop until the learner raises the cap. Everything that doesn't need AI keeps working.

### US10 (P3): Deep analysis of the content · Reqs: RA-1, RA-2, RA-4, RM-3, RM-4, PQ-9
1. **When** the learner runs deep analysis, **Then** the app opens every link, records its title, kind, length and structure, shows progress item by item, and replaces *estimated* durations with *measured* ones where it can.
2. Broken or unreadable links are flagged. The learner replaces the link, types in the length, or removes it. Once deep analysis has run, saving needs every flagged link resolved (PQ-9).
3. Overlapping content is flagged with a suggestion (RM-4). Prices are shown against the budget.
4. **Find sources for gaps** runs only when asked, shows its expected cost first, and proposes sources for the learner to accept or reject (RA-4).
5. Analysis can resume after an interruption and never pays twice for the same item.

## Edge cases
- A roadmap with no links, or a plain topic list → the breakdown works; deep analysis has nothing to measure and says so.
- A playlist or course with 100+ lessons (P3) → grouped into modules, then into missions.
- The target date is in the past or less than a week away → the learner is told, and a realistic date is suggested.
- No confirmed slots → the plan can't be accepted; the learner is shown why.
- A policy with 0 minutes on a day type → those days aren't agreed days.
- The skip period is set to "whole roadmap" → the allowance never resets.
- The identity statement is left blank → no copy refers to it.

## Functional requirements
| FR | Statement | Traces to | Pri |
|---|---|---|---|
| FR-001 | The system MUST capture the learner type, working days, office hours, commute, late days, a repeating shift pattern of up to 4 weeks, fixed commitments and quiet time, shared across roadmaps. | SC-1, SC-2, SC-4, IN-4 | P1 |
| FR-002 | The system MUST suggest slots with a configurable gap (default 30 min), use only confirmed slots, and record each one's cue, time and place as an implementation intention. | SC-5, MO-2 | P1 |
| FR-003 | The system MUST accept a roadmap as text and/or links, the goal, optional details, the kind, and an optional *why* and identity statement. | RM-1, RM-2, GN-1, MO-1 | P1 |
| FR-004 | The system MUST break pasted text into ordered stations and missions (full + 10-minute versions, a clear finish, a station project), with every duration labelled estimated, all of it editable, and a manual path that needs no AI. | RA-0, RM-5, RM-6, IN-9, PQ-8 | P1 |
| FR-005 | The system MUST hold a learning plan policy for each roadmap, versioned by effective date: targets per day type, slot times (every confirmed slot, D23), a skip allowance (count and period), a streak rule (PP-7 a/b/c), the quiz floor and the learning-time factor. | PP-1–7 | P1 |
| FR-006 | The system MUST state the chosen streak rule back to the learner in plain words. | PP-7 | P1 |
| FR-007 | The system MUST calculate the total hours, sessions, weekly load and finish date from the missions, the policy and the slots, update them within 2 s of any change, and offer up to three fixes when the target date is missed. | RA-3, RM-7 | P1 |
| FR-008 | On acceptance, the system MUST fix a day-by-day mission order for the active roadmap that unit 001 can read. | RA-3 | P1 |
| FR-009 | The system MUST suggest three instructor names, accept a typed name, set the tone, and keep teaching notes readable by the learner, including the why and identity statement. | IN-1–3, IN-5, MO-1 | P1 |
| FR-010 | Plain-words plan changes MUST be previewed with their effect and confirmed. Done missions and notes MUST NOT change. | RM-8, D4 | P2 |
| FR-011 | The system MUST support several roadmaps, exactly one active, a later list, and one instructor per roadmap. | RM-9, IN-4 | P2 |
| FR-012 | The system MUST track AI spend per roadmap against a lifetime cap (default $10), show expected cost for steps over $1, warn at 80% and stop at 100%. | D7 | P2 |
| FR-013 | Deep analysis MUST open links, measure lengths, flag broken or unreadable links (blocking saving once it has run), flag overlaps and prices, resume without double cost, and suggest gap sources only on request with the cost shown. | RA-1, RA-2, RA-4, RM-3, RM-4, PQ-9 | P3 |
| FR-014 | Content fetched from links MUST be used only for analysis. No personal data is sent to linked sites. | Constitution IV | P3 |

## Key entities (conceptual)
- **Learner**: type, time zone, quiet time (D1: one learner).
- **Weekly availability**: working days, office hours, commute, late days, shift pattern, commitments; shared across roadmaps.
- **Slot**: day type, time, length, cue, place (an implementation intention), confirmed.
- **Roadmap**: goal, optional details, kind, why, identity statement, state (later, draft, active or inactive), AI spend and cap.
- **Station / Mission**: ordered; full and 10-minute versions, minutes, measured or estimated, optional, state (planned, done-unproven or proven).
- **Source** (P3): link, title, kind, length, link status, price.
- **Learning plan policy**: per roadmap, versioned; targets, slot times (from the confirmed slots, D23), skip allowance and period, streak rule, quiz floor, learning-time factor.
- **Plan**: the day-by-day mission order and the finish date.
- **Instructor**: per roadmap; name, tone, teaching notes.
- **AI spend record**: per roadmap; step, cost, time.

## Success criteria
- SC-001: From pasting the AIENG1000x list to an accepted plan in ≤ 10 minutes of the learner's time (P1 path).
- SC-002: Test 1 passes: no working-day slot suggested before 7:30 pm; the default first one is 8:00 pm.
- SC-003: Test 7 passes: a second roadmap needs no schedule questions and gets its own instructor.
- SC-004: The P1 breakdown of the 18-course roadmap costs ≤ $0.50. A P3 deep analysis costs ≤ $3.
- SC-005: With AI disabled, a hand-entered roadmap reaches an accepted plan with a finish date.
- SC-006: The finish date updates in ≤ 2 s after any edit.
- SC-007: For each of the streak rules a/b/c, the plain-words statement matches the rule in tests. (Enforcement is tested in unit 003.)

## Assumptions (informed defaults)
- A1: One learner, a professional (D1). Student timetables are later.
- A2: Learning-time factor 1.5× for video and course content. Docs and books are estimated from length. Every value is labelled and editable.
- A3: Planned capacity per day = the policy target. Longer sessions don't pull the finish date forward automatically (LP-9 is later).
- A4: Leave days and holidays are marked by the learner (LJ-2). Public holidays are later.
- A5: Only public pages are read (P3). Content behind a login is entered by the learner.
- A6: English, and one time zone per learner (travel is unit 002).

## Out of scope
The daily nudge, session, journal, small-wins reflection and station progress (001). Rescheduling and daily plain-words replies (002). Enforcing the streak, fresh-start and never-miss-twice copy, badges and the quiz floor (003). Proof (004). The dashboard and the weekly review (005). Memory editing, export and offline use (006). Anything social (MO-7, later).

## Clarifications
- Q: What replaces link analysis as the P1 setup? → A: The AI breaks down the pasted *text* into missions without opening links; hand entry still works. Deep link analysis becomes P3. (2026-12-27, D18)
- Q: Which motivation features are in the MVP? → A: All four: why + identity statement, "when…, I will…" slots, small-wins reflection + station progress (+ best streak, kept %, fresh start), and milestone badges. (2026-12-27, D19, addendum C)
- Q: Anything social in the MVP? → A: No; community comes later. (2026-12-27, D20)
- Q: The streak reset vs the skip allowance? → A: It's the learner's choice in the plan policy at setup (rules a/b/c), and the app follows it exactly. (2026-12-27, D21, PP-7)
- Q: Should the app suggest extra sources? → A: Only on request, with the expected cost shown first (P3). (2026-12-27, RA-4)

## Review checklist
- [x] No implementation details  - [x] Every FR traces to a requirement ID  - [x] Every scenario is testable
- [x] No `[NEEDS CLARIFICATION]` remains  - [x] Constitution I–VIII respected
