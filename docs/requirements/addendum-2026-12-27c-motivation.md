# Requirements addendum C: motivation and habit design (2026-12-27)

Source: `/clarify` on spec 000 (D18–D21). Precedence: C > B > A > source, wherever they conflict.

> In the learner's words: the focus should be the everyday learning streak and what you learned, with consistent reminders that turn the roadmap into a habit and give the satisfaction of achieving what's required. There should be a motivation factor, grounded in human behaviour theory or philosophy.

## Design principles behind these requirements
| Theory | Applied as |
|---|---|
| Fogg B = MAP (motivation, ability, prompt) | The nudge is the prompt. The 10-min version and the 5-min quiz floor raise ability on hard days. |
| Implementation intentions (Gollwitzer) | MO-2 |
| Self-Determination Theory: autonomy, competence, relatedness | Autonomy: policy choices (PP-7). Competence: MO-3, MO-4. Relatedness: the instructor persona; community is later (MO-7). |
| Progress principle (Amabile) | The daily note plus MO-3 |
| Identity-based habits (Clear) | MO-1 |
| Goal-gradient effect | MO-4 |
| Fresh-start effect (Dai, Milkman), "never miss twice", avoiding the what-the-hell effect | MO-5 |
| Stoic evening review and the dichotomy of control | The note is framed as an evening review. The streak rewards *showing up*, not outcomes. |
| Overjustification effect (a caution) | MO-6: meaningful milestones only, with no points for everything |

## Requirements
| ID | Requirement | Unit |
|---|---|---|
| RA-0 | **P1 setup:** the AI turns pasted roadmap *text* into stations and missions with estimated durations, without opening links. The learner edits it before accepting. Entering everything by hand always works. | 000 |
| MO-1 | When a roadmap is set up, the learner writes **why** it matters and an **identity statement** ("I'm becoming an AI engineer who ships"). The instructor uses them in last-call nudges and the weekly review, and the learner can edit them. | 000 (capture), 003 and 005 (use) |
| MO-2 | Each confirmed slot is phrased as an **implementation intention**: "After ⟨cue⟩, at ⟨time⟩, I will study at ⟨place⟩." The nudge repeats the learner's own words. | 000 (capture), 001 (use) |
| MO-3 | After each saved note, the instructor reflects **one small win** back ("Today you can now…"). Without AI, it repeats the first line of the note. | 001 |
| MO-4 | Progress to the **next station** (not the whole roadmap) is shown in the nudge and on the dashboard. | 001, 005 |
| MO-5 | The current streak is always shown with the **best streak** and the **kept-days %**, so a reset never erases what was achieved. After a reset, the next day is framed as a **fresh start**. The day after a miss, the nudge uses "never miss twice" wording, within the limits of ST-2. | 003 |
| MO-6 | **Milestone badges** only: first week kept, station complete, first proven mission, 7-, 30- and 100-day streaks, a **comeback** after a break. No points, and no badges for trivial actions. | 003, 005 |
| MO-7 | Nothing social in the MVP. Accountability buddies, community and study groups come later. | later |
| PP-7 | The **streak rule** is a policy setting the learner chooses at setup, and the app follows it exactly. (a) Skips within the allowance hold the streak; anything else resets it *(preselected)*. (b) Every miss resets the streak, and the allowance is only a budget the dashboard tracks. (c) No allowance; every miss resets the streak. Illness, travel or a date night never get special treatment: they're handled by whichever rule was chosen (D17). | 000 (set), 003 (enforce) |
| RA-4 | Suggesting extra sources for gaps happens **only on request**, and the expected cost is shown first. | 000 (P3) |

## Changes to earlier requirements
- RA-1 and RA-2 (opening every link, measured lengths, blocking on broken links, overlap and budget checks) move to **P3** within unit 000. Until then, every duration is labelled *estimated*.
- D13's fixed streak rule is replaced by PP-7. D17 still holds: life events are never a special case.
- LP-6: milestone badges come back (MO-6). XP and levels stay deferred.
