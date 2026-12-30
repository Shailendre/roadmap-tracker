# Data model: 000-roadmap-to-plan

Conventions:
- Primary keys are UUIDs.
- Every table has `created_at` and `updated_at` (`timestamptz`, UTC).
- Local times are stored as `time` with no zone and are read with `learner.tz`.
- Deleting a learner cascades to everything (PQ-4, unit 006).
- Tables marked **(001)** or **(P3)** are designed now so the schema stays stable, and are created by the migration of the unit that uses them.

## Entity-relationship diagram
```mermaid
erDiagram
    LEARNER ||--|| AVAILABILITY : "has current version"
    LEARNER ||--o{ SLOT : confirms
    LEARNER ||--o{ HOLIDAY : marks
    LEARNER ||--o{ ROADMAP : owns
    LEARNER ||--o{ LATER_IDEA : keeps
    LEARNER ||--o| CHANNEL_LINK : "links (001)"
    LEARNER ||--o{ SCHEDULE_OVERRIDE : "one-off changes (002)"
    AVAILABILITY ||--o{ WORK_BLOCK : contains
    AVAILABILITY ||--o{ COMMITMENT : contains
    ROADMAP ||--|| INSTRUCTOR : has
    INSTRUCTOR ||--o{ TEACHING_NOTE : keeps
    ROADMAP ||--o{ STATION : "ordered"
    STATION ||--o{ MISSION : "ordered"
    ROADMAP ||--o{ SOURCE : "references (P3)"
    MISSION }o--o{ SOURCE : uses
    ROADMAP ||--o{ POLICY : "versioned"
    POLICY }o--|| SLOT : "working-day slot"
    POLICY }o--|| SLOT : "free-day slot"
    ROADMAP ||--o{ PLAN : "versioned"
    PLAN ||--o{ PLAN_ITEM : "day by day"
    PLAN_ITEM }o--|| MISSION : schedules
    ROADMAP ||--o{ AI_JOB : runs
    AI_JOB ||--o{ AI_SPEND : costs
    ROADMAP ||--o{ PLAN_CHANGE : proposes
    PLAN_ITEM ||--o| SESSION : "becomes (001)"
    LEARNER ||--o{ EVENT : emits
```

## Tables
### learner
| Column | Type | Notes |
|---|---|---|
| id | uuid | |
| auth_user_id | uuid unique | Supabase Auth user |
| tz | text | IANA zone, e.g. `Asia/Kolkata` |
| learner_type | enum(professional, student, both) | SC-1 |
| wake_time, quiet_start | time | quiet default 22:30 (Q3) |
| after_work_gap_min | int default 30 | G1 |

### availability (versioned, IN-4: shared by all roadmaps)
| Column | Type | Notes |
|---|---|---|
| id, learner_id | uuid | |
| version | int | +1 on each save; `effective_from date` |
| pattern_weeks | int 1..4 | rotating shifts (G8); anchored at `pattern_anchor date` |

### work_block
| Column | Type | Notes |
|---|---|---|
| availability_id | uuid | |
| week_index | int 0..3 | position in the shift pattern |
| weekday | int 0..6 | Monday = 0 |
| start_local, end_local | time | office hours; `end < start` means it crosses midnight |
| commute_before_min, commute_after_min | int | |
| late_until | time null | a regular late day |

### commitment
| Column | Type | Notes |
|---|---|---|
| availability_id | uuid | |
| week_index | int null | null = every week |
| weekday | int | |
| start_local, end_local | time | |
| label | text **null** | optional, never required (PQ-1) |

### slot (MO-2)
| Column | Type | Notes |
|---|---|---|
| id, learner_id | uuid | |
| weekdays | int[] | e.g. `{0,1,2,3,4}` |
| start_local | time | |
| length_min | int | |
| cue | text null | "After dinner" |
| place | text null | "at my desk" |
| state | enum(suggested, confirmed, retired) | only `confirmed` slots are used (SC-5) |
| day_type | enum(working, free) | which days it serves; the policy picks one slot per day type |
| week_index | int null | shift-pattern week; null = every week (like `commitment`) |

### holiday
`learner_id, date, kind enum(holiday, leave)`, unique `(learner_id, date)`. This makes the date a **free day** (LJ-2).

### roadmap
| Column | Type | Notes |
|---|---|---|
| id, learner_id | uuid | |
| title | text null | optional name; the UI falls back to the goal |
| goal | text | required, ≤ 500 characters |
| raw_input | text | the pasted roadmap exactly as given, ≤ 50,000 characters (never trimmed) |
| skills, background, interests | text null | RM-1 |
| budget_amount | numeric null; `budget_currency` char(3) | |
| target_date | date null | |
| kind | enum(technical, other) | GN-1 |
| why, identity_statement | text null | MO-1; never invented |
| state | enum(draft, active, inactive, archived) | see the state machine |
| ai_cap_usd | numeric default 10 | D7 |
| ai_spent_usd | numeric default 0 | denormalised sum of `ai_spend` |
| ai_warned_80 | bool | warn once |
| accepted_plan_id | uuid null | |
| structure_version | int default 0 | bumped by every structure save; a stale save gets 409 (design §9) |

Partial unique index: `(learner_id) WHERE state = 'active'`. This enforces exactly one active roadmap (RM-9).

A blank optional answer is stored as NULL ("not given"), so nothing downstream mistakes it for an answer (MO-1). Checks: `budget_amount ≥ 0` and needs `budget_currency`; `ai_cap_usd ≥ 0`. The kind's policy defaults (quiz floor on for technical, GN-1) are computed, not stored, until a policy is saved (US4).

### instructor / teaching_note
- `instructor(roadmap_id unique, name, tone enum(gentle, balanced, strict) default balanced, suggestions jsonb)`
- `teaching_note(instructor_id, kind enum(goal, background, why, identity, weak_spot, decision), text, source enum(learner, system))`, readable through the API (IN-3).

### station / mission
| station | mission |
|---|---|
| roadmap_id, position, title | station_id, position, title |
| project_title, project_description (RM-6) | full_version, ten_min_version (**not null**, RM-5) |
| | finish_criteria (not null) |
| | est_minutes int (5..600), duration_basis enum(estimated, measured) (IN-9) |
| | optional bool, state (see the state machine), done_at, proven_at |

Positions are gapless and unique per parent (`uq_station_position`, `uq_mission_position`, both **deferred** so a save can reorder freely in one transaction). `mission.roadmap_id` is denormalised for per-roadmap queries. Checks: `est_minutes BETWEEN 5 AND 600`, `position >= 0`. The same rules as `domain/validation.py` apply to AI output and hand entry (≥ 1 station; each with a title, a project title and ≥ 1 mission; ≥ 1 mission not optional; ≤ 50 stations, ≤ 300 missions). In unit 000 only a **draft** roadmap's structure is replaced; an accepted plan changes through a plan change (US7).

### source (P3)
`roadmap_id, url, title, kind enum(course, video, playlist, docs, book, paper, repo, project, other), content_minutes, basis, link_status enum(unchecked, ok, broken, unreadable, replaced), price_amount, price_currency, checked_at, fetch_tokens`

### policy (versioned, PP-6)
| Column | Type | Default |
|---|---|---|
| roadmap_id, version, effective_from | | unique (roadmap_id, version). A draft has one version with `effective_from` NULL (accept sets the start, T064); once live, a change gets `effective_from` = tomorrow (local), and a second change the same day updates that version |
| working_target_min | int | 30 |
| free_target_min | int | 60 |
| skip_allowance | int | 2 (0 under rule c, enforced by a check) |
| skip_period | enum(week, month, roadmap) | month |
| streak_rule | enum(a_allowance_holds, b_every_miss_resets, c_no_allowance) | a (PP-7) |
| quiz_floor | bool | kind = technical |
| learning_factor | numeric | 1.5 |
| assume_skips_used | bool | true (R11) |

The policy that applies to a date is the highest version with `effective_from ≤ date` (NULL counts as "from the start"). Slots are not in the policy (D23): the plan uses every confirmed slot, each on its own weekdays. Targets are 10–240 min, the factor 1–3.

### plan / plan_item
- `plan(roadmap_id, version, policy_id, availability_version, start_date, finish_date, total_minutes, session_count, status enum(draft, accepted, superseded))`
- `plan_item(plan_id, date, seq, mission_id, minutes, day_type enum(working, free))`. This is what unit 001 reads to know "today's mission".

### ai_job
`roadmap_id, kind enum(breakdown, instructor_names, plan_change, deep_analysis, gap_sources), status (see the state machine), model, schema_version, input_hash, progress jsonb {done, total, current}, result jsonb, error text, est_cost_usd, started_at, finished_at`

Queue columns (added in Phase 2, R4): `learner_id` (owner; cascade), `payload jsonb` (the step's inputs; never returned by the API), `attempts`, `locked_by`, `heartbeat_at`. `roadmap_id` gets its foreign key in migration 0002, with the roadmap table. A job whose worker goes silent is requeued by the reaper; after 3 attempts it fails with `worker_lost`.

### ai_spend
`roadmap_id, job_id, model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, cost_usd`

### plan_change (P2)
`roadmap_id, request_text, operations jsonb (validated), preview jsonb {added, removed, moved, finish_before, finish_after}, status enum(proposed, applied, rejected, invalid)`

### later_idea
`learner_id, title, line, promoted_roadmap_id null`

### channel_link (001)
`learner_id, channel enum(telegram), external_chat_id (encrypted), link_code_hash, code_expires_at, linked_at`

### schedule_override (002, designed here; D22, TG-2, TG-6)
`learner_id, date, start_local null, end_local null, kind enum(busy, free, holiday, leave, trip), trip_id null (groups a date range), source enum(telegram, web), label text null (only if the learner keeps one, TG-7), undone_at null`
Day resolution order: **override → holiday → availability version for that date**. Regular-week changes (TG-2d) are a new `availability` version with `effective_from`, not overrides.

### session (001, designed here)
`plan_item_id, roadmap_id, local_date, planned_at timestamptz, variant enum(full, ten_min), state, started_at, ended_at, minutes, target_min, late bool`

### event
`learner_id, type text, ts, attrs jsonb`. Append-only, used for the metrics. A trigger refuses UPDATE; DELETE stays possible so deleting a learner cascades. `attrs` holds only small scalars (IDs, counts, flags, codes ≤ 64 chars), never free text.

## State machines

### Roadmap
```mermaid
stateDiagram-v2
    [*] --> draft : create / promote from the later list
    draft --> draft : breakdown · edit · policy · estimate
    draft --> active : accept [≥1 confirmed slot, ≥1 mission, policy valid]
    active --> inactive : another roadmap is activated
    inactive --> active : activate (the other one becomes inactive)
    draft --> archived : discard
    inactive --> archived : archive
    archived --> [*]
```

### Mission
```mermaid
stateDiagram-v2
    [*] --> planned : created (breakdown or by hand)
    planned --> planned : edit / reorder / plan change
    planned --> removed : plan change or delete [never once done]
    planned --> in_progress : first session started (001)
    in_progress --> done_unproven : marked done (LP-4)
    done_unproven --> proven : proof accepted (004)
    proven --> [*]
    removed --> [*]
    note right of done_unproven : Plan changes may never alter\ndone_unproven or proven missions (RM-8)
```

### Session (unit 001 and later; designed here so the plan can be turned into sessions)
```mermaid
stateDiagram-v2
    [*] --> planned : plan_item materialised (daily, 2 days ahead)
    planned --> nudged : nudge sent (≤60 s late)
    planned --> system_miss : could not send within 30 min
    nudged --> running : Start / 10 min
    nudged --> later : Later (+30 min / +1 h / a time)
    later --> nudged : re-nudge at the chosen time
    nudged --> moved : Another day (002) → the plan shifts
    nudged --> declined : Can't today → floor offered (003)
    declined --> floor_done : quiz finished (003)
    declined --> skipped : second "no" → a skip under the streak rule
    nudged --> missed : no answer by the end of the day
    running --> ended : time's up / finish early / quiet time
    ended --> noted : note saved
    noted --> [*]
    floor_done --> [*]
    skipped --> [*]
    missed --> [*]
    moved --> [*]
    system_miss --> [*]
```

### AI job
```mermaid
stateDiagram-v2
    [*] --> estimating : request
    estimating --> blocked_cap : projected > remaining cap
    estimating --> awaiting_confirm : projected > $1
    awaiting_confirm --> queued : learner confirms
    awaiting_confirm --> cancelled : learner declines
    estimating --> queued : projected ≤ $1
    queued --> running : worker claims it (SKIP LOCKED)
    running --> running : progress (per item)
    running --> succeeded : output valid
    running --> failed : invalid output / stop_reason ≠ end_turn / API error
    failed --> queued : retry (resumes; done items not paid again)
    running --> blocked_cap : cap reached mid-job
    succeeded --> [*]
    cancelled --> [*]
    blocked_cap --> [*]
```

## Validation rules (domain/validation.py)
- Mission: `ten_min_version` and `finish_criteria` are non-empty; `5 ≤ est_minutes ≤ 600`; titles ≤ 200 characters.
- Every station has ≥ 1 mission and a project title.
- Policy: targets 0..600; slot IDs refer to confirmed slots; `skip_allowance ≥ 0`. Under rule c, `skip_allowance` is forced to 0.
- Accept: ≥ 1 confirmed slot used by the policy, ≥ 1 non-optional mission, and every non-optional mission has `est_minutes`.
