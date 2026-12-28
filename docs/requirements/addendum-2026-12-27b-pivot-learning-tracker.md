# Requirements addendum B: the pivot to a learning tracker (2026-12-27)

Source: the learner's direction after spec 000 was approved (decisions D11–D16). These IDs are as stable as the original ones.
Precedence: this addendum > addendum A (learning journal) > `source-requirements.md`, wherever they conflict.

> In the learner's words: this is a tracker and journal for learning, which could grow to any subject. The MVP focuses on technical learning. I come to the app with a roadmap; it analyses the map and its content and helps me prepare an estimate and a plan around my weekday and weekend time slots, so the app knows what I should learn today. It nudges me before my learning hours. I accept, then record what I learned, or I say postpone or remind me at a time, so the plan shifts. Make sure I don't skip a day and mark my streak. In the worst case, it asks me to take a quick 5-minute quiz on what I've recorded so far. The app takes not only the roadmap and the goal but also *how I plan to achieve it*: e.g. 30 min on working weekdays and 60 min on holidays, weekends or uncommitted days, and my number of allowed skips. A dashboard aggregates my learning, skips and streak percentage per roadmap.

## General
| ID | Requirement |
|---|---|
| GN-1 | The tracker works for a roadmap in any subject. The MVP is designed and tested for **technical** learning roadmaps. Subject-specific features (the quiz floor, proof scoring) are switched on or off per roadmap. |
| CH-1 | The core (planner, journal, streak, quiz, API) depends on no messaging app. Nudges go through a channel adapter. MVP: a **Telegram** adapter for nudges, and a **web app that works well on a phone** for everything else. A native app can replace or add to these later. |

## Roadmap analysis and estimate (pulls RM-3, RM-4 and PQ-9 into the MVP)
| ID | Requirement |
|---|---|
| RA-1 | The learner pastes a roadmap (text and/or links) plus the goal and target date. The app reads every link (courses, videos, docs, repos) to find titles, lengths and structure, and checks that links work (RM-3, PQ-9). |
| RA-2 | The app turns the roadmap into stations and missions, each with an estimated duration. It flags overlapping content, broken links and items it couldn't size (RM-4). Estimates it couldn't verify are labelled as estimates (IN-9). |
| RA-3 | The app shows the estimate: total hours, a finish date under the plan policy, and whether the target date is achievable, plus what would make it achievable (RM-7). The learner adjusts the estimates and order before accepting. |

## Learning plan policy (per roadmap)
| ID | Requirement |
|---|---|
| PP-1 | Each roadmap has a **learning plan policy**: *how* the learner will reach the goal. Each instructor reads the policy of its own roadmap. The weekly availability is shared across roadmaps (IN-4). |
| PP-2 | The policy sets a focus target per day type: **working weekday** (default 30 min), and **weekend, holiday or uncommitted day** (default 60 min). This supersedes the learner-level targets in LJ-1. |
| PP-3 | The policy chooses the study slot start time for each day type. Nudges fire before or at that time. |
| PP-4 | The policy sets a **skip allowance**: N per period, **default 2 per month**. A skip within the allowance holds the streak. A skip beyond it breaks the streak. |
| PP-5 | The policy switches the **quiz floor** on or off. It is on by default for technical roadmaps. |
| PP-6 | The policy can be edited at any time. Changes apply from the next day, and past days keep the targets that applied at the time. |

## Daily flexibility
| ID | Requirement |
|---|---|
| RS-1 | Nudge options: **start** · **10 min** · **later** (+30 min, +1 h, or a time of the learner's choice today) · **another day** · **can't today**. This replaces the NU-2 set. "Offline" moves to the offline pack feature (R2). |
| RS-2 | **Another day** moves today's mission to a chosen day. Later missions shift forward in order with no doubling (PC-5). The finish date updates and says by how many days (PC-6). Moves within the same day are made without asking; changes to the week are confirmed (D4). |
| RS-3 | Plain-words replies such as "remind me at 10" or "move this to Sunday" do the same as the buttons (NU-4). |

## Streak and the quiz floor
| ID | Requirement |
|---|---|
| ST-1 | The **streak** counts consecutive agreed days that were *kept*: a study day, a light day or a floor day. A skip within the allowance holds the streak without adding to it. |
| ST-2 | The app always pushes for the streak, and is always kind. After "can't today" it offers the floor once (PC-1). If nothing is done by **last call** (default 1 h before quiet time), it sends one last-call nudge offering the floor. A second "no" uses a skip, and nothing more is sent. |
| ST-3 | Copy about skips is neutral, never shaming (IN-8). The dashboard shows skips as facts, not failures. |
| QZ-1 | When the quiz floor is on, the floor is a **quiz of 5 minutes or less built from the learner's own journal notes**, weighted toward recent and weak topics. |
| QZ-2 | Quiz questions are prepared when each note is saved, so the floor works when the AI is down or the learner is offline. The fallback is a recall card ("Explain X in your own words") from a past note (PQ-8). |
| QZ-3 | Finishing the floor quiz makes the day a **floor day**. It keeps the streak but doesn't count toward the 70% target. |

## Dashboard
| ID | Requirement |
|---|---|
| DB-1 | A dashboard for each roadmap shows: current and best streak, **streak %** (kept days ÷ agreed days), focus minutes against target, counts of study, light, floor and skip days, skips used against the allowance this period, the finish-date trend, and sources used. |
| DB-2 | The weekly report summarises the week from the dashboard, plus one suggested change for next week (extends LP-8). |

## Changes to earlier requirements
- **LJ-1** is replaced by PP-2. **LJ-5** gains a *floor day* status (QZ-3) and a *skip* status (PP-4).
- **NU-2** is replaced by RS-1.
- **LP-6** keeps the streak (ST-1). XP, levels and station projects to beat move **later** (D15).
- **LP-5** (quizzes) is partly brought into the MVP as the floor quiz (QZ-1–3).
- **RM-3, RM-4, PQ-9** move from R2 to the MVP (RA-1, RA-2).
- These stay in the MVP (D15): the named instructor persona (IN-1–10), proof-of-work scoring (LP-2–4, IN-6, IN-7), and plain-words replies (NU-4, RS-3).
