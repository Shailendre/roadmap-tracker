---
description: Break an approved plan into ordered, test-first tasks
argument-hint: [spec folder]
---
1. Refuse unless plan.md is approved.
2. Generate `tasks.md` from `.specify/templates/tasks-template.md`. Group tasks by user story in priority order. Put each test task before the implementation task it covers. Mark tasks that can run in parallel `[P]`. Each task has a file path and requirement IDs.
3. Every acceptance scenario gets a test task. Every FR is covered by at least one task.
4. Stop for human approval.
