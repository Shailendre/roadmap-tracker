# Feature spec: 001-daily-loop-journal: daily nudge, focused session and learning journal

Status: **APPROVED 2026-12-27 (as unit 000), NEEDS REVISION after the pivot** · Unit: 001 (`aidlc/inception/units-of-work.md`)

> **Pivot changes to apply before `/plan` (D11–D16, addendum B):**
> 1. Targets and the slot time come from the roadmap's **learning plan policy** (PP-2, PP-3), not from the learner (FR-001, US1).
> 2. Missions come from unit 000's roadmap analysis. US8 shrinks to a manual edit of the generated list.
> 3. The nudge options become RS-1: start · 10 min · later · another day · can't today. In this unit only **start** and **10 min** are live; the others are recorded and handled in units 002 and 003. "Offline" is removed.
> 4. The day status table gains **floor day** (QZ-3) and **skip** (PP-4). Calculating them belongs to unit 003; this unit only reserves the statuses.
> 5. The core must not depend on the channel: Telegram sits behind an adapter (CH-1).
> 6. The instructor persona and tone are chosen in unit 000 (IN-1, IN-5).
Requirements: NU-1, NU-2 (thin), IN-2, IN-8, IN-9, PQ-3, PQ-5, PQ-6 (thin), PQ-8, LJ-1–LJ-8 (`docs/requirements/addendum-2026-12-27-learning-journal.md`)
> WHAT and WHY only. No technology choices.

## Goal
Every day at the learner's study time, the named instructor nudges them on their chat app. Accepting starts a focused session sized to the day: 30 min on a working weekday, 60 min on a weekend or holiday. When time is up, the learner writes simple notes on what they learned. Those notes build a **learning journal**: a calendar by date and a view by topic, which the learner revises from. This is the smallest end-to-end loop the learner uses for real every day. It tests the core hypothesis and puts timing, privacy, AI-independence and metrics in place from day one.

## The daily loop
```
study time ─▶ nudge (5 options) ─▶ start / 10 min / offline ─▶ focused session (target or 10 min)
                 │                                                  │ time's up · finish early · keep going
                 ├─ later ─▶ recorded (rescheduling is unit 003)    ▼
                 └─ not today ─▶ accepted, silence            note: "what did you learn?" ─▶ journal
```

## User stories

### US1 (P1): Get today's nudge at the planned time · Reqs: NU-1, IN-2, PQ-6
As the learner, I want one message at my study time naming tonight's mission, its 10-minute version and today's target, so I know what to do without opening anything.

1. **Given** the study time is 8:30 pm local and today is a working weekday, **When** it is 8:30 pm, **Then** exactly one nudge arrives within 60 s. It is signed by the instructor and names the mission, the 10-minute version and the 30-minute target.
   _Example:_ "Professor Agenty: Tonight is validating input with Pydantic, 30 focused minutes. Full session, or the 10-minute version?"
2. **Given** today is Saturday or a date marked as a holiday, **When** the nudge is sent, **Then** it names the 60-minute target.
3. **Given** a nudge was already sent today, **When** the system restarts or the schedule is re-evaluated, **Then** no second nudge is sent.
4. **Given** the learner's time zone changes, **Then** the next nudge fires at the study time in the new zone. Across a daylight-saving change, it fires at the same local wall-clock time.
5. **Given** the service was down at the study time, **When** it recovers ≤ 30 min late, **Then** the nudge is sent once and marked late. **When** it recovers later than that, **Then** no nudge is sent and the day is recorded as a `system_miss`, which never counts against the learner.

### US2 (P1): Answer with one tap · Reqs: NU-2 (thin), IN-8, constitution I and III
As the learner, I want **start · 10 minutes · later · offline · not today** together in one message.

1. **Given** a nudge, **Then** all five options appear as one set of choices.
2. **start** begins a focused session for today's target (US3). **10 minutes** begins a 10-minute session showing the 10-minute version. **offline** begins a target-length session showing the offline version, or the 10-minute version when there is none.
3. **later** is acknowledged and recorded. Rescheduling is in unit 003.
4. **not today** is accepted at once with a short, kind line. Nothing else is sent that day, and no reason is asked.
5. A second tap on an answered nudge doesn't change the first answer. A tap on a previous day's nudge says the session has passed.

### US3 (P1): Focused session with a clear end · Reqs: LJ-1, LJ-3, IN-9
As the learner, I want the instructor to keep time for me, so I can focus and know when I've done enough.

1. **Given** the learner tapped **start** on a working weekday, **Then** the instructor confirms the start time and the end time ("Focus until 9:02 pm").
2. **Given** a session is running, **When** the target time is reached, **Then** the instructor says time is up and offers **write notes**, **keep going 15 min** and **done**.
3. **Given** a session is running, **When** the learner taps **finish early**, **Then** the session ends with the minutes actually elapsed, and the note prompt follows.
4. **Given** the learner keeps going, **Then** the minutes keep counting until they finish. "Keep going" can be repeated.
5. **Given** a session was started and the learner never finishes it, **When** the learner's quiet time begins (default 10:30 pm, Q3), **Then** the session closes with the elapsed minutes capped at the target, and the note prompt is waiting for them.
6. Minutes are recorded as **reported focus time**. The instructor never claims to have seen the learner study (IN-9).

### US4 (P1): Write what I learned · Reqs: LJ-4, LJ-5, PQ-5
As the learner, I want to write simple notes after each session, so I have a record of today and material to revise from.

1. **Given** a session ended, **Then** the instructor asks "What did you learn today?" The learner can send one or more messages, and taps **save** to finish the note.
2. **Given** a note is saved, **Then** it's linked to the date, the session and the current mission, and the instructor confirms it with the day's status ("Study day ✓, 34 min").
3. **Given** a session ended without a note, **Then** the minutes are kept, and the day shows "note missing" until a note is added from chat or the journal. No reminder implies blame.
4. **Given** this is the first note ever, **Then** the prompt includes a one-line warning not to paste passwords, keys or employer-confidential code (PQ-5).
5. Day status is calculated as follows:

| Status | Rule |
|---|---|
| Study day | Total focused minutes ≥ the day's target, and at least one note |
| Light day | 0 < minutes < the target, and at least one note (keeps the streak; doesn't count toward the 70%) |
| Note missing | Minutes > 0 with no note yet (becomes study or light day once a note is added) |
| Not today | Declined (no streak penalty) |
| Missed | Nudged, no session |
| System miss | The nudge couldn't be sent in time (excluded from the agreed days) |

### US5 (P1): Learning calendar · Reqs: LJ-6, LJ-2
As the learner, I want a calendar of my learning, so I can see at a glance which days I studied, and open any day to read what I learned.

1. **Given** the learner opens the journal, **Then** they see the current month, with each date showing its status (US4 table), minutes against target, and a marker on holidays.
2. **Given** they open a date, **Then** they see that day's sessions (start, minutes, mission) and its notes in full.
3. **Given** they mark a future or past date as a holiday, **Then** its target becomes 60 min, and the past status is recalculated.
4. They can move between months. Days before the first use are shown as empty, not missed.

### US6 (P1): Revise by topic · Reqs: LJ-7
As the learner, I want all my notes grouped by topic, so I can revise a subject from my own words.

1. **Given** the learner opens the by-topic view, **Then** notes are grouped by station and mission, oldest first within each mission, each showing its date and minutes.
2. **Given** they open a mission, **Then** they can read every note for it in one place, with total minutes spent.

### US7 (P2): Keep the journal right · Reqs: LJ-8, IN-10
1. The learner can edit a note's text, move it to a different mission, or delete it permanently. Statuses are recalculated straight away.
2. The learner can search all notes by text. Results show the date, the mission and the matching excerpt.
3. The learner can add a note to a past day from the journal. The note is linked to that date, and that day's status is recalculated.

### US8 (P2): A simple mission list · Reqs: RM-5 (thin), LJ-7
As the learner, I want to keep a short ordered list of missions until the roadmap feature exists (unit 002), so each nudge and note has a topic.

1. The learner can add, edit, reorder and group missions under stations. Each mission has a title, a 10-minute version and an optional offline version.
2. Tonight's mission is the first mission not marked done. The learner can mark a mission done, and it's labelled **unproven** (LP-4; proof is unit 005).

### US9 (P2): Lock-screen privacy · Reqs: PQ-3, G12
1. Notification previews show only the instructor's name and a generic line. The mission, the notes and the targets are visible only inside the conversation or the journal.

### US10 (P2): Works without the AI · Reqs: PQ-8, constitution V
1. With the AI service unreachable, nudges, the five options, sessions, notes, the calendar, the topic view and search all work normally. Nothing in this unit needs AI.
2. Free text sent outside the note prompt gets a fixed reply asking the learner to use the buttons. Free-text understanding is unit 003.

### US11 (P2): Only the owner · Reqs: D1, constitution IV
1. Anyone other than the registered learner gets no data and has nothing stored. The journal opens only for the learner.

### US12 (P3): Measure from day one · Reqs: success metrics
1. Events are recorded: `session.planned`, `nudge.sent{delay_s, late}`, `nudge.answered{option}`, `session.started{variant}`, `session.completed{minutes, target}`, `note.saved`, `day.status{status}`, `system_miss`.
2. The builder can see a 14-day status: planned time, send delay, answer, minutes, day status.

## Edge cases
- A session crosses midnight → it belongs to the local date it started on.
- Two sessions on one day (e.g. 10 min, then a full one later) → minutes add up for the day status.
- The learner marks today as a holiday after the nudge → the target changes to 60 for the running session; the end time is updated and the learner is told.
- A daylight-saving gap or overlap at the study time → fire once at the first valid instant.
- The chat platform delays delivery → retry; record a failure if the message isn't delivered within 60 s.
- Very long notes → accepted up to a generous limit; the learner is told if a message was cut.
- A mission is deleted that still has notes → its notes move to "Unsorted" and are never deleted with it.

## Functional requirements
| FR | Statement | Traces to |
|---|---|---|
| FR-001 | The system MUST hold one learner with a time zone, a daily study time, weekend days (default Sat–Sun), holiday dates, and targets (default 30 / 60 min). Every day is an agreed day. | LJ-1, LJ-2, PQ-6 |
| FR-002 | The system MUST hold one instructor persona with a display name used in every message. | IN-2 |
| FR-003 | The system MUST hold an ordered mission list grouped by station. Each mission has a title, a 10-minute version and an optional offline version, plus a done flag labelled unproven. | RM-5, LP-4, LJ-7 |
| FR-004 | The system MUST send exactly one nudge per day at the study time in local time within 60 s, naming the mission, the 10-minute version and the day's target. | NU-1, PQ-6, LJ-1 |
| FR-005 | If the system is late, it MUST send the nudge once when ≤ 30 min late. Otherwise it MUST record a `system_miss` that is excluded from the agreed days. | NU-1, constitution I |
| FR-006 | Nudges MUST offer the five options together. The first answer wins. "Not today" MUST be accepted at once with no reason asked and no further messages that day. | NU-2, PC-1, IN-8, PQ-1 |
| FR-007 | Start, 10 minutes and offline MUST begin a timed session (target, 10 or target min) with a stated end time, time's-up message, finish early and repeatable keep-going. | LJ-3 |
| FR-008 | An unfinished session MUST close at quiet time, with minutes capped at the target. | LJ-3 |
| FR-009 | After a session the system MUST collect a multi-message note, saved on request, linked to the date, session and mission. | LJ-4 |
| FR-010 | The system MUST calculate the day status using the US4 table and recalculate it on any change. | LJ-5, D5 (superseded by D9) |
| FR-011 | The system MUST provide a month calendar of statuses, a day view, and a by-topic view of notes. | LJ-6, LJ-7 |
| FR-012 | The learner MUST be able to edit, re-topic, delete and search notes, add notes to past days, and mark holidays. | LJ-8, LJ-2, IN-10 |
| FR-013 | Notification previews MUST NOT reveal missions, notes or targets. | PQ-3 |
| FR-014 | No behaviour in this unit may depend on an AI service. | PQ-8 |
| FR-015 | Only the registered learner can use the chat or open the journal. Nothing is stored for anyone else. | D1, constitution IV |
| FR-016 | The first note prompt MUST warn against secrets and employer-confidential code. Note contents MUST never appear in logs. | PQ-5, constitution IV |
| FR-017 | All instructor copy MUST pass the tone check: no shaming, and no claims to have observed the learner. | IN-8, IN-9 |
| FR-018 | The system MUST record the US12 events and show the 14-day status. | Success metrics |

## Key entities (conceptual)
- **Learner**: chat identity, time zone, study time, quiet time, weekend days, targets.
- **Holiday**: a date the learner marked.
- **Instructor**: display name.
- **Station / Mission**: ordered; title, 10-minute version, offline version, done (unproven).
- **Session**: date, variant (full, ten-minute or offline), start, end, minutes, target, state (planned, nudged, running, ended, declined, missed or system miss).
- **Nudge**: session, planned instant, sent instant, late flag, answer, answer instant.
- **Note**: date, session (optional for notes added later), mission, text, created and edited times.
- **Day**: a derived status per local date (never stored as the source of truth).
- **Event**: an append-only metric record.

## Success criteria
- SC-001: Over 14 days, 100% of nudges are sent, excluding `system_miss` days, with p99 delay ≤ 60 s and zero duplicates.
- SC-002: A tap gets a reply within 5 s (p95). The time's-up message arrives within 60 s of the end time.
- SC-003: Writing and saving a note takes ≤ 3 interactions after time's up (write notes, message, save).
- SC-004: Any past day's notes can be found within 3 clicks from the calendar, or with a single search.
- SC-005: With the AI service disabled, every scenario in US1–US8 passes.
- SC-006: No notification preview contains a mission, note or target.
- SC-007: Day statuses match the US4 rules in 100% of the property-test cases, including holiday and midnight cases.

## Assumptions (informed defaults)
- A1: The study time defaults to **8:30 pm**. Quiet time defaults to **10:30 pm** (Q3).
- A2: The learner, instructor, chat identity and starting missions are set up by the builder. There's no onboarding flow (units 001 and 002).
- A3: Working weekdays are Mon–Fri. Holidays are marked by hand. Public holidays are R2 (SC-9).
- A4: Follow-ups (NU-3), quiet and protected days (NU-5), free-text understanding (NU-4) and rescheduling "later" are units 003 and 004.
- A5: Notes are plain text. Formatting, images and attachments are out of scope.
- A6: English and a 12-hour clock (Q5).

## Out of scope
Schedule intake (001), AI roadmap and instructor naming (002), follow-ups and free text (003), day-change logic (004), proof scoring, gamification and the distraction box (005), the weekly report, export and the offline journal (006). Any AI-generated content, including summaries of notes.

## Clarifications
- Q: Which days are study days? → A: Every day; rest happens through "not today". (2026-12-27)
- Q: If the service is down at the study time? → A: Send once if ≤ 30 min late, otherwise record a `system_miss` that never counts against the learner. (2026-12-27)
- Q: How does a session end and count? → A: Redefined by the learner. Focus target of 30 min on working weekdays and 60 min on weekends and holidays. Accepting starts a timed session. At the end the learner writes simple notes, which become revision material and the daily record, seen in a calendar by date and by topic. (2026-12-27, D9, LJ-1–LJ-5)
- Q: How do sessions shorter than the target count? → A: As a light day: keeps the streak and appears in reports, but doesn't count toward the 70%. (2026-12-27, D9)
- Q: When is the calendar built? → A: The full journal is in 000: calendar, by-topic view, edit, re-topic, delete and search. (2026-12-27, D10)

## Review checklist
- [x] No implementation details  - [x] Every FR traces to a requirement ID  - [x] Every scenario is testable
- [x] No `[NEEDS CLARIFICATION]` remains  - [x] Constitution I–VIII respected (VIII: scope grew by learner decision D10; see units-of-work)
