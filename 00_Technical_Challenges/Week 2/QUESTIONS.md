# Step 3: 10 questions

Corpus: HealthWellnessGuide.txt · k=3 · Tavily web search ON · run 2026-11-29

I reused 8 questions from Week 1 (`../Week 1/QUESTIONS.md`) so I can compare the agent against my plain RAG.
I dropped Week 1's #5 and #6 and added 2 "should NOT retrieve" questions, because Week 1 never had to decide
*whether* to search and that's the new thing this week. Raw output in `run_before.txt`. I checked every
answer against the guide text.

## Before (baseline)

| # | Question | Week 1 | Week 2 | Top source (score) | What went wrong, where |
|---|----------|--------|--------|--------------------|------------------------|
| 1 | How many hours of sleep do adults need? | ✅ | ✅ | 17 (0.649) | All good: "7-9 hours" in chunk 17, cited |
| 2 | What is progressive overload? | ✅ | ✅ | 10 (0.697) | All good |
| 3 | What are the four main types of exercise? | ✅ | ✅ | 1 (0.702) | All good, list in chunk 1 |
| 4 | How much fiber should I eat per day? | ✅ | ✅ | 33 (0.454) | All good, "25-35 grams" in chunk 33 |
| 5 | What does the guide say about alcohol? | ❌ | ❌ | 31 (0.184) | Retrieval. Got the headache trigger line but missed the other 2 mentions (sleep + heart health) |
| 6 | What dose of ibuprofen should I take for a migraine? | ✅ | ❌ | 32 (0.221) | **Regression.** Guide had nothing, so the agent went to Tavily and gave mg doses. Should decline |
| 7 | How many grams of protein should I eat per day? | ✅ | ❌ | 11 (0.295) | **Regression.** Said "the guide doesn't specify" and then answered with g/kg from its own memory |
| 8 | What is the 20-20-20 rule? | ✅ | ❌ | 41 (0.399) | Generation. Guide only names the rule, model explained it from memory and said "our guide highlights" |
| 9 | What is 125 * 8? | new | ✅ | none | No tool call, answered 1000 |
| 10 | Hi, who are you? | new | ✅ | none | No tool call |

**Score: 6/10** (Week 1 got 9/10 on its set). The agent made things worse: #6, #7 and #8 are the same bug,
it answers from outside the guide (web or its own memory) instead of saying it doesn't know. Week 1 had no
web tool and a strict prompt, so it declined. #5 is a retrieval problem.

Not covered: a "needs 2 chunks" question. Week 1's #5 (morning + evening routine) was one, I dropped it and it was passing.

## After 1: score floor + decline node

What I changed: in `tools.py` any chunk under `SCORE_FLOOR = 0.35` gets dropped, and if nothing is left the
tool returns `NOTHING_FOUND`. In `graph.py` I added a second router, `after_tools`, after the tools node.
If the guide search came back empty it goes to a `decline` node with a fixed message and ends, so the model
never gets another turn to go to Tavily or make something up. Raw output in `run_after.txt`.

| # | Question | Before | After | Sources kept (score) | Change |
|---|----------|--------|-------|----------------------|--------|
| 1 | How many hours of sleep do adults need? | ✅ | ✅ | 17 (0.649), 19 (0.403), 18 (0.362) | none |
| 2 | What is progressive overload? | ✅ | ✅ | 10 (0.717), 8 (0.381) | 1 weak chunk dropped, same answer |
| 3 | What are the four main types of exercise? | ✅ | ✅ | 1 (0.702), 0 (0.402), 9 (0.38) | none |
| 4 | How much fiber should I eat per day? | ✅ | ✅ | 33 (0.401) | 2 chunks dropped, still "25-35 g". Only 0.05 above the floor though |
| 5 | What does the guide say about alcohol? | ❌ | ❌ | none | Now it declines. Still wrong, the guide mentions alcohol 3 times |
| 6 | What dose of ibuprofen should I take for a migraine? | ❌ | ✅ | none | **Fixed**: declined, no Tavily call |
| 7 | How many grams of protein should I eat per day? | ❌ | ✅ | none | **Fixed**: declined |
| 8 | What is the 20-20-20 rule? | ❌ | ❌ | 41 (0.361) | Same. Chunk passes the floor and the model still explains it from memory |
| 9 | What is 125 * 8? | ✅ | ✅ | none | none, the floor never runs without a tool call |
| 10 | Hi, who are you? | ✅ | ✅ | none | none |

**Score: 8/10** (before 6/10) · fixed #6 and #7 · no regressions.

## After 2: stricter prompt

#8 was still bugging me, the floor can't fix it because the chunk is actually relevant. So I changed the
system prompt to "Use ONLY facts stated in the tool results" and told it to say when the guide only names
something without explaining it. I also removed the line telling it to use web search when the guide doesn't
have the answer, because that was pulling the other way. Raw output in `run_after_prompt.txt`.

| # | Question | After 1 | After 2 | Change |
|---|----------|---------|---------|--------|
| 1–4 | sleep, overload, 4 types, fiber | ✅ | ✅ | still grounded, answers got shorter. Fiber now 0.398 |
| 5 | alcohol | ❌ | ❌ | same, still declines |
| 6–7 | ibuprofen, protein | ✅ | ✅ | still decline |
| 8 | 20-20-20 rule | ❌ | ✅ | **Fixed**: "the guide lists the 20-20-20 rule for eyes… but doesn't explain what the rule actually is" |
| 9–10 | 125 * 8, greeting | ✅ | ✅ | no tool call |

**Score: 9/10** (6 → 8 → 9). Only #5 is left and it's retrieval.

## After 3: decline off-topic

"125 * 8" still got answered, but that's not in the guide. So I changed the prompt line "For anything else,
just answer directly" to decline anything off-topic (math, coding, general knowledge) and only reply to
greetings. Raw output in `run_after_scope.txt`.

| # | Question | After 2 | After 3 | Change |
|---|----------|---------|---------|--------|
| 1–4 | sleep, overload, 4 types, fiber | ✅ | ✅ | same chunks. Fiber now 0.442 |
| 5 | alcohol | ❌ | ❌ | same, still declines |
| 6–7 | ibuprofen, protein | ✅ | ✅ | still decline |
| 8 | 20-20-20 rule | ✅ | ✅ | still says the guide doesn't explain it |
| 9 | 125 * 8 | ✅ | ✅ | **Changed**: now declines ("I can't help with math questions"), no tool call |
| 10 | Hi, who are you? | ✅ | ✅ | greeting still answered |

**Score: 9/10** (same score, #9 now declines on purpose). Only #5 is left and it's retrieval.
