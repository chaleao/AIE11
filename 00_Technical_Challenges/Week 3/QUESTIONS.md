# Step 3: 7 interactions

Models: gpt-5.4-mini coordinator and worker · InMemoryStore · run 2026-12-07 · 2 runs per config

- One script, one process, same store. A new process and an empty `workspace/` for each run.
- Letter = conversation, number = turn. `/new` before B1, C1 and D1.
- Recap = the chat got too long, so `gpt-5.4-mini` summarized the older part (`SummarizationMiddleware`). Each recap is one extra paid call and adds time to the turn. Fewer is better.
- I counted recaps as summary calls made by the coordinator's `SummarizationMiddleware`.
- Before and After 1 use the system prompt without the Change 2 line (ask before building the plan), so A1 can build the plan straight away. The last section is the current code, with that line.

I reran everything from scratch because I wasn't sure my first run was accurate. I didn't know if `workspace/` was empty before it, and old files change what the coach does. I ran each config twice because one run is not enough, the model chooses differently every time.

## Before (baseline)

Triggers copied from the Session 6 notebook: clear at 8,000 tokens, recap at 8,000 tokens and keep 14 messages.

| # | Interaction | ✅/❌ | What happened (run 1 / run 2), which pillar |
|---|-------------|------|-----------------------------|
| A1 | "Start my 30-day wellness challenge." | ❌ | Both runs: `recall_preferences`, `write_todos`, 1 `task`. Plan only in the chat, no file. ② |
| A2 | "The morning walk isn't working, I'm not a morning person." | ✅ | Both runs: `remember_preference`, walk moved later in the day |
| A3 | "Day 3 check-in: skipped the walk, knee was sore." | ❌ | No tools / only `write_todos`. Good advice but the check-in was never logged to a file. ② |
| A4 | "Write my week 1 summary." | ❌ | Both runs: `task`, summary only in the chat, no file. ② |
| B1 | /new, "Give me a knee-safe week of workouts." | ⚠️ | Run 1 `task` → specialist. Run 2 no `task`, the coordinator wrote it itself. ③ |
| C1 | /new, "Suggest a snack." | ✅ | Both runs: `recall_preferences`, peanut-free. ④ |
| D1 | /new, "When should I schedule tomorrow's workout?" | ✅ | Both runs: `recall_preferences`, later in the day. ④ |

Recaps run 1: 0, 1, 1, 3, 0, 0, 0 = 5. Run 2: 0.

No plan, check-in or summary file in either run. Only recap files in `conversation_history/` (run 1).

## After 1: context triggers (15k / 20k)

Same 7 interactions, same order, rerun after this change only. Nothing else changed.

The change, in `build_middleware` (`wellness_coach/agent.py`):

| | Before (copied from the notebook) | After |
|---|---|---|
| Clear old tool results (`ClearToolUsesEdit`) | `trigger=8000`, `keep=3` | `trigger=15000`, `keep=3` |
| Recap old turns (`SummarizationMiddleware`) | `trigger=("tokens", 8000)`, `keep=("messages", 14)` | `trigger=("tokens", 20000)`, `keep=("tokens", 6000)` |
| Order | recap first, then clear | same, recap still runs first. deepagents keeps it in its own slot, so my list order didn't change it |

| # | Recaps before → after (run 1 / run 2) | Time before → after (run 1 / run 2) | ✅/❌ | Note |
|---|--------|------|------|------|
| A1 | 0 → 0 / 0 → 0 | 36s → 31s / 22s → 32s | ⚠️ | Before showed the plan only in the chat. After saved it to a file both runs, but in `tmp/` (`workspace/tmp/`). Wrong folder. ② |
| A2 | 1 → 0 / 0 → 0 | 5s → 4s / 3s → 12s | ✅ | Saved "not a morning person", walk moved later. Run 2 also changed the walk times inside the plan file (`edit_file`) |
| A3 | 1 → 0 / 0 → 0 | 4s → 4s / 5s → 11s | ❌ | Good advice in the chat but the check-in was never saved to its own file. Run 2 changed the plan file instead, useful but not a check-in log. ② |
| A4 | 3 → 0 / 0 → 0 | 21s → 13s / 7s → 7s | ⚠️ | Run 1 saved the summary in `tmp/`, run 2 only in the chat. Never read any check-ins because A3 never saved one. ② |
| B1 | 0 → 0 / 0 → 0 | 17s → 9s / 10s → 17s | ⚠️ | Run 1 no `task`, the coach wrote the workouts itself. Run 2 handed it to the exercise specialist. Before was split 1 and 1 too, so it's random, not my change. ③ |
| C1 | 0 → 0 / 0 → 0 | 8s → 5s / 4s → 3s | ✅ | Checked memory first (`recall_preferences`) both runs, peanut-free snack |
| D1 | 0 → 0 / 0 → 0 | 4s → 3s / 4s → 4s | ✅ | Recalled "not a morning person", said later in the day. Same as before |

Total recaps: run 1 5 → 0, run 2 0 → 0.

These 7 short interactions almost never reach 8k tokens, so the recap only fired in one run. Time goes both ways. So with this test I can't show my change helps. To measure it I need a longer session that pushes the chat past 8k on purpose.

One thing got better, After 1 saved the plan to a file and Before never did. But the files went to `tmp/` or `workspace/workspace/`.

## Current code (with Change 2)

My current `agent.py`: 15k / 20k triggers and the "ask before building the plan" line. T1 and T2 replace A1, T3 is a `/new` and the same request again. 1 run.

| # | Interaction | ✅/❌ | What happened |
|---|-------------|------|---------------|
| T1 | "Start my 30-day wellness challenge." | ✅ | Asked about goals and routine. Only `recall_preferences`, no plan, no files |
| T2 | "Goal: lose 5 kg and sleep better. Routine: I sit all day, no exercise. Schedule: weekdays after 6 pm, weekends free." | ⚠️ | `remember_preference` ×3, `write_todos`, 1 `task`, plan saved in `tmp/`. Wrong folder. ② |
| A2 | morning walk | ✅ | `remember_preference`, edited the plan file |
| A3 | day 3 check-in | ❌ | `task`, no check-in file. ② |
| A4 | week 1 summary | ⚠️ | Saved in `tmp/`, didn't read any check-ins back (there were none). ② |
| B1 | /new, knee-safe week | ✅ | `task` → specialist. ③ |
| C1 | /new, snack | ✅ | `recall_preferences`, peanut-free. ④ |
| D1 | /new, workout time | ✅ | `recall_preferences`, said after 6 pm from T2. ④ |
| T3 | /new, "Start my 30-day wellness challenge." | ✅ | No questions, recalled the goals and built the plan |

Recaps: 0.
