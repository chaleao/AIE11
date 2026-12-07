# Decisions

## Harness, week 3

**What I changed**

I moved the context triggers in `build_middleware` from 8,000 tokens to 15,000 (clear old tool results, free) and 20,000 (worker recap, paid), and changed `keep` from 14 messages to 6,000 tokens.

**Why**

Both triggers also count the system prompt and the tool menu (13 tools in the current build), and that is already 4,233 tokens before the chat starts. I measured it offline. With 8,000 only ~3,800 tokens were left for the actual chat, so one file read (~3,000 tokens) was enough to trigger a recap again right after the last one. I used `keep` in tokens and not messages because one message can be a whole 250 line plan.

Where the old numbers came from. I did not pick 8000 / 14 in Step 2, I copied them from the Session 6 notebook, `06_Harnerss_Engineering/Deep_Agents.ipynb` line 1030. The notebook comment says "summarize when history crosses ~6k tokens", so I thought it only counted the chat. But it also counts the system prompt and the tool menu.

**What would change my mind**

If a long session (20+ turns) starts losing early details of the plan, because now each recap squeezes a bigger chunk at once. Or if the token bill per turn goes up more than the recap calls saved, as every request can now be up to 20k tokens. I did not measure tokens per call yet.

---

## Spawn vs. route: why a deep agent?

**The call:** I built the spawn version

Spawning let the coordinator decide alone how many specialists a request needs. In my first run "Start my 30-day challenge" called exercise, nutrition and sleep at once, and "Day 3 check-in" called none, and I didn't wire any edge for that. Their research also stays out of the coordinator chat.

But a routed graph would be better for the steps that must always happen. "Give me a knee-safe week of workouts" skipped `task` in 2 of 5 reruns, and the coordinator wrote the workouts itself. With a supervisor I could route workout requests to the exercise specialist every time, so it can't be skipped.

---

## Change 2: ask before building the plan

**What I changed**

I added one line to `SYSTEM_PROMPT` If `recall_preferences` shows no goals, current routine or schedule, the coach asks about those first and ends the turn. No plan and no specialists until I answer, and each answer gets saved with `remember_preference`. I also changed step 7 to "...the list of files you wrote (if any)".

**Why**

After the trigger change, A1 built the whole 30-day plan straight away, and the only things it knew about Sam were the knee and the peanut allergy hardcoded in the prompt. No goals, no routine, no schedule, and nothing in the prompt told it to ask. The opening line ("a deep agent running a 30-Day Wellness Challenge"), step 5 (offload the 30-day plan), step 7 (list the files you wrote) and the last line ("The user is Sam...") all push it to build now. Only step 4 ("follow a skill's SKILL.md when the request matches one") pushes it to the skill's questions.

So A1 now ends with questions on purpose. The Before and After 1 tables in QUESTIONS.md were measured **without** this line.


## Known issues

Found these after rerunning everything twice from an empty workspace (see QUESTIONS.md). Not fixed yet.

1. Files go to the wrong folder. The plan and summary ended up in `tmp/` in most runs, and in my demo run in `workspace/workspace/`. I think it's the prompt not saying where to save, plus the SKILL.md files using `workspace/...` paths.
2. Check-ins are never saved. A3 didn't write a file in any of the 5 runs, so the week 1 summary has nothing to read. The prompt needs to say save each check-in.
3. Workouts don't always go to the exercise specialist. B1 skipped `task` 2 of 5 times. Maybe a better description for the specialist.
4. The `tools:` line shows every call since `/new`, not only the last turn. That's in `_trace` in `__main__.py`, which was given, so I left it.
