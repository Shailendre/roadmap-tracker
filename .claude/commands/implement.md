---
description: Implement tasks from an approved tasks.md, test-first, one phase at a time
argument-hint: [spec folder] [task id or phase]
---
1. Refuse unless tasks.md is approved. Read the constitution, spec, plan and tasks.
2. Work through the tasks in order (or the subset in "$ARGUMENTS"). For each one, write the failing test, make it pass, then tick `- [x]` in tasks.md.
3. At the end of each phase, run the full test suite and lint, show the results, and stop for a checkpoint demo. Do not commit unless asked.
4. If a task conflicts with the spec or constitution, stop and raise it. Don't improvise.
