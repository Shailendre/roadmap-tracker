# Inception 2: Decisions

Status: **DECIDED** (D1–D22, latest 2026-12-30). Open: the D7 cap amount, and Q1–Q5 use their defaults. Answer by ticking an option or writing your own.
Once a decision is answered it is frozen as a record (context, decision, consequences).
D1 and D2 shape everything else, so answer them first.

---

## D1 · Who is it for (Release 1)?
- [x] **A. Only me for four weeks, then decide** ✅ DECIDED 2026-12-27 *(recommended: one user, no auth complexity, fast feedback)*
- [ ] B. A few friends (5–10): needs auth, onboarding and an AI cost cap
- [ ] C. A public product: needs a multi-tenant setup, billing and compliance

Consequence: (A) lets us use single-user auth, such as a magic link or passkey, and skip tenancy. The data model stays multi-user, so B is cheap later.

## D2 · Where do nudges arrive?
- [x] **A. Telegram bot** ✅ DECIDED 2026-12-27 *(recommended: free, inline buttons for the five options (NU-2), plain-text replies (NU-4), easy webhooks, no business verification)*
- [ ] B. WhatsApp (Cloud API): approved templates, the 24-hour session-window rules, and a business account
- [ ] C. Web push (PWA): no free-text reply from the notification, and iOS limits
- [ ] D. Email or calendar: no quick replies

## D3 · What does the learner open?
_Decided as a consequence of D8 (React PWA)._
- [x] **A. Web app (PWA) that works well on a phone** ✅ DECIDED 2026-12-27 *(recommended; PWA also covers offline in PQ-7)*
- [ ] B. Native phone app
- [ ] C. Both

## D4 · How much can the instructor change alone?
- [x] **A. Move sessions within the same day and report it; ask before changing the week** ✅ DECIDED 2026-12-27 *(recommended)*
- [ ] B. Ask every time
- [ ] C. Change anything and report weekly

## D5 · What counts as a study day?
> **Superseded by D9 (2026-12-27).**
- [x] **A. ≥ 10 focused minutes** ✅ DECIDED 2026-12-27 *(recommended; matches the hypothesis)*
- [ ] B. A finished mission
- [ ] C. Either

## D6 · How far can a day be protected?
- [x] **A. Unlimited, with the count in the weekly report** ✅ DECIDED 2026-12-27 *(recommended; fits constitution I)*
- [ ] B. Monthly limit of ___

## D7 · Who pays for the AI, and what is the cap?
- [x] **A. The builder pays, with a hard monthly cap of $___ and degraded mode above it** ✅ DECIDED 2026-12-27 *(recommended)*
  **Amount (2026-12-27): $10 per roadmap, for its whole lifetime (not monthly)**, covering all AI use for that roadmap: analysis, link reading, replies, quizzes and scoring. Degraded mode above it.
- [ ] B. Learners bring their own key
- [ ] C. Free tier limit per learner

## D8 · Is it also a portfolio project? This decides the stack.
- [x] **A. Yes: build it as you learn with the AIENG1000x stack** ✅ DECIDED 2026-12-27 *(recommended)*
  - Backend: Python + FastAPI, Pydantic v2, SQLAlchemy/SQLModel + Alembic
  - DB: Postgres (Supabase is already connected in this workspace), with pgvector for instructor notes and RAG later
  - Agents: Claude API (`claude-sonnet-5-5` by default, `claude-haiku-5-5` for parsing replies) behind an `InstructorLLM` interface with a fallback
  - _Amended 2026-12-30 (plan 000, research R2): `claude-sonnet-5-6` replaces `claude-sonnet-5-5` at the same price._
  - Scheduler: an in-process APScheduler or a Postgres-backed job queue, plus a minute-tick reconciler (PQ-6)
  - Frontend: Next.js or a lightweight React PWA with IndexedDB for offline use
  - Deploy: one container (Fly.io, Render or Railway) plus a managed Postgres
- [ ] B. Keep it separate and pick the fastest stack (e.g. a TypeScript full stack)

---

## D9 · Focus targets and day status ✅ DECIDED 2026-12-27 (supersedes D5)
Context: the learner refined the study-day definition during `/clarify` on spec 000.
Decision: a study day = ≥ 30 focused min on a working weekday, or ≥ 60 min on a weekend or holiday, **plus a note** of what was learned. A shorter session with a note is a **light day**: it keeps the streak but doesn't count toward the 70%. Every day is an agreed day; "not today" and system misses never count against the learner.
Consequences: the requirements LJ-1–LJ-5 (addendum); the 10-minute version still exists (constitution III) but produces a light day; the success metric "studies on ≥ 70% of agreed days" uses this definition.

## D10 · Learning journal in the first build ✅ DECIDED 2026-12-27
Decision: notes are captured after every session and shown in a learning calendar (by date) and a by-topic view, with edit, re-topic, delete and search. The full journal ships in unit 000.
Consequences: LJ-6–LJ-8; unit 000 grows to include a web journal; the LP-1 check-in in unit 005 is folded into the note; the PC-7 recap in unit 004 is built from notes.

## D11 · Pivot: a learning tracker and journal ✅ DECIDED 2026-12-27
Decision: the product is a general learning tracker and journal for any subject (GN-1). The MVP is designed for technical roadmaps. The instructor persona stays.
Consequences: addendum B; Inception reopened; units re-sliced.

## D12 · Channel: Telegram nudges + web app, core independent ✅ DECIDED 2026-12-27 (refines D2, D3)
Decision: nudges are sent through a channel adapter, with Telegram as the first adapter. Everything else is a phone-friendly web app. An own app (native or PWA push) comes later, and the core never imports Telegram code (CH-1).

## D13 · Streak and skip policy ✅ DECIDED 2026-12-27
Decision: the streak is kept by a study day, a light day or a floor day. The skip allowance is set per roadmap in the learning plan policy, **default 2 per month**. Skips beyond the allowance break the streak. The app always pushes for the streak (one alternative, plus one last call) and never shames. The 5-minute quiz floor is a per-roadmap toggle, on for technical roadmaps.
Consequences: PP-4, ST-1–3, QZ-1–3; constitution I amended (v0.2.0).

## D14 · Estimate from links + AI ✅ DECIDED 2026-12-27
Decision: the app reads every roadmap link for real lengths, checks the links, flags overlaps and gives an AI estimate the learner can adjust.
Consequences: RM-3, RM-4 and PQ-9 move into the MVP (RA-1–3). Fetching public pages needs a cost cap and caching; see D7, whose amount is still TBD.

## D15 · MVP scope after the pivot ✅ DECIDED 2026-12-27
Keep: the named instructor persona, proof-of-work scoring, plain-words replies, the streak. Later: XP, levels and station projects to beat (the rest of LP-6), offline packs (PC-3), the distraction box (LP-7, low priority).

## D16 · Build order: roadmap to plan first ✅ DECIDED 2026-12-27
Decision: unit 000 = roadmap analysis, estimate and plan policy. Unit 001 = the daily loop and journal (the spec approved earlier, revised). First daily use comes when both are done.

## D17 · Life days reset the streak ✅ DECIDED 2026-12-27 (refines D13)
Decision: illness, travel, a date night or any other day with no session or floor **pauses the plan and resets the streak counter to 0**. There is no special protection for these days. The plan shifts forward (PC-5) and copy stays kind (ST-3).
Resolved by D21: the streak rule is the learner's own policy choice.

## D18 · Daily habit first; deep analysis is P3 ✅ DECIDED 2026-12-27
Decision: the priority is the daily streak and journal. In unit 000, P1 setup = an AI breakdown of the pasted text (RA-0) or entry by hand. Opening links and measuring lengths is P3.

## D19 · Motivation features in the MVP ✅ DECIDED 2026-12-27
Decision: why + identity statement (MO-1), "when…, I will…" slots (MO-2), a small-wins reflection (MO-3), station progress (MO-4), best streak + kept % + fresh start + never miss twice (MO-5), and milestone badges (MO-6). Grounded in Fogg, Gollwitzer, SDT, Amabile, Clear, the goal-gradient and fresh-start effects, and the Stoic evening review (addendum C).

## D20 · Nothing social in the MVP ✅ DECIDED 2026-12-27
Decision: no buddy, community or groups in the MVP (MO-7). Relatedness comes from the instructor for now.

## D21 · Streak rule is the learner's choice ✅ DECIDED 2026-12-27 (replaces D13's fixed rule)
Decision: at setup the learner picks the streak rule in the plan policy (PP-7): (a) skips within the allowance hold the streak *(preselected)*, (b) every miss resets the streak and the allowance is a budget, (c) no allowance. The skip count and period are editable. The app follows the rule exactly. D17 still holds: there is no special case for illness, travel or date nights.

## D22 · Timetable kept current from Telegram ✅ DECIDED 2026-12-30
Decision: the setup week is tentative. The learner updates the app's calendar from the Telegram bot, with buttons or plain words: today's session, one-off busy or free time, holidays and trips, and the regular week from a date onwards. Changes beyond today are previewed and confirmed (D4). There is one calendar shared by Telegram and the web app.
Consequences: addendum D (TG-1–TG-7); unit 002 extended; spec 000 US1 reworded; `schedule_override` table in unit 002.

## D23 · The plan uses every confirmed slot ✅ DECIDED 2026-12-30
Decision: the plan policy no longer picks one slot per day type. Each weekday uses its own confirmed slot (so a late Wednesday keeps its 9:30 pm slot, and a rotating shift keeps each week's times). The policy shows the confirmed slots read-only and links to edit them.
Consequences: `policy.working_slot_id` and `free_slot_id` removed from data-model.md and the contract; T055's "slot IDs must be confirmed" becomes "the plan uses only confirmed slots" (checked by the estimator in T060).

## D24 · The learning-time factor applies to measured content only ✅ DECIDED 2026-12-30
Decision: mission minutes from the breakdown or hand entry are already learning minutes (practice included), so the estimate uses them as they are. The 1.5 factor (shown and editable in the plan rules) multiplies measured content length once deep analysis (P3) knows it.
Consequences: T060's "factor 1.5 applied" is tested on missions with measured content (none until Phase 12); US5-5 wording unchanged.

## D25 · A holiday borrows the free-day routine ✅ DECIDED 2026-12-30
Decision: a holiday or leave day is a free day. When that weekday has no confirmed free-day slot, it uses the learner's free-day routine (their earliest free-day slot time) at the free-day target.
Consequences: design §5.1 capacity rule extended; holidays never become rest days by accident.

## D26 · The daily push, in the learner's words (input for spec 001) ⏳ OPEN 2026-12-30
Learner's note during Phase 7: "the purpose of the app is to push me with any free slot it finds or calculates. But it is very much possible that I'm tired, or sick or out, so the day or nudge can be muted for the day or days with proper reasoning. But the idea is to provide a snippet of what would you learn if you join today, and earn points or badges and maintain your streak."
What it adds to unit 001:
- **Push from any free slot**, not only the confirmed one (today: nudges use confirmed slots, SC-5). Needs a decision: also nudge in other free gaps the app calculates?
- **Mute a day or several days, with a reason** (tired, sick, out). Fits LJ-2 holidays/leave and the skip allowance; the reason is kept privately and never logged.
- **The nudge shows a snippet** of today's mission: what you'd learn if you start now (from the fixed plan, Phase 7).
- **Points or badges, and the streak.** MO-6 (addendum C) says milestone badges only, no points. Needs a decision: keep MO-6, or add points?
To decide when spec 001 is revised; options with a recommendation will be put to the learner then.

## Smaller questions (defaults apply unless you change them)
| # | Question | Default |
|---|---|---|
| Q1 | Default instructor strictness (IN-5) | Balanced |
| Q2 | Gap after commute (G1) | 30 min |
| Q3 | Quiet hours (G11) | 10:30 pm–7:00 am plus sleep |
| Q4 | Weekly report day and time | Sunday, 7 pm |
| Q5 | Language and locale | English, the learner's time zone, a 12-hour clock |
