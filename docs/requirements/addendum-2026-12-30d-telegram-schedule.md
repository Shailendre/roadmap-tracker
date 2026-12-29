# Requirements addendum D: keeping the timetable current from Telegram (2026-12-30)

Source: the learner's direction (D22). Precedence: D > C > B > A > source, wherever they conflict.

> In the learner's words: at the beginning the user only marks a tentative timetable. Using Telegram, they should be able to update the calendar in the app daily or as needed, using text or option-based messaging in the bot.

| ID | Requirement |
|---|---|
| TG-1 | The week entered at setup is a **tentative starting point**. The learner keeps it current from the Telegram bot whenever needed, daily or occasionally. The web app remains a second way to do the same thing. |
| TG-2 | From the bot, the learner can: (a) move **today's** session; (b) add one-off **busy** or **free** time on any date ("out Friday evening", "free Saturday morning"); (c) mark a **holiday, leave day or trip** (a date range); (d) change the **regular week** from a chosen date onwards (office days or hours, commitments, slot times). |
| TG-3 | Every change can be made **with buttons only**. A `📅 My schedule` menu (also `/schedule`) shows the next 7 days and offers: *Today · Add busy time · Add free time · Holiday / trip · Change my regular week*. Each step uses buttons, with typing as an alternative. |
| TG-4 | The same changes can be made by **plain-words text** ("I'm in office on Fridays from next week", "gym moved to 7 pm"). When the AI is unavailable or the budget is used up, the bot asks the learner to use the buttons (G10, PQ-8). |
| TG-5 | **Preview before change:** a change beyond today shows its effect (days affected, new slot times, finish-date delta) and is applied only after **Confirm** (D4). A move within today is applied at once and reported. |
| TG-6 | There is **one calendar**. A change made in Telegram appears in the web app's calendar at once, and the other way round. Each change records where it came from (telegram or web) and can be undone from either place. |
| TG-7 | No reason is ever asked for busy time (PQ-1). Plain-words text is used only to work out the times; words such as "date night" aren't stored unless the learner chooses to keep them as a label. |

Consequences:
- Unit 002 (`002-flexible-day`) is extended into **flexible day and schedule**, covering TG-1–TG-7 alongside RS-1–3 and SC-7.
- Spec 000, US1, is reworded from "once" to "a tentative week to start with". No change to its tasks: the versioned availability and the slot model already support updates.
- The data model gains a `schedule_override` table, created in unit 002.
- The weekly confirmation (NU-7, Release 2) fits naturally here; that's left for a later decision.
