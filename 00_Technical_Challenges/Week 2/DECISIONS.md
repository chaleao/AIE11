# Decisions

## Agentic search, week 2

**What I changed**

I added a score floor of 0.35 (`SCORE_FLOOR` in `tools.py`). Any chunk under it gets dropped, and if
nothing is left the graph goes to a `decline` node with a fixed message (`graph.py`). So the agent can't
go to Tavily or use its own memory anymore. Then I made the system prompt stricter, "Use ONLY facts stated
in the tool results".

Last I told it to decline off-topic questions like math and I turned Tavily off, so the app only answers
from the guide.

**Why**

#6, #7 and #8 questions were the same bug. The agent answered from outside the guide, ibuprofen doses from Tavily,
protein g/kg and the 20-20-20 rule from its own memory, instead of saying it doesn't know. The floor fixed
#6 and #7, so it went from 6/10 to 8/10. The prompt fixed #8, **9/10**. No regressions. Only #5 alcohol is
left and that's retrieval. Full tables in `QUESTIONS.md`.

The diagram is in `diagram.svg`, my Step 4 change is in yellow.

**What would change my mind**

The floor. Fiber (#4) went from 0.454 to 0.398, only 0.05 above the floor, and on the last run it was 0.442
because the model wrote the query differently. So the score moves around and that's bugging me. If good
answers start scoring under 0.35 the floor will decline them, and then I would lower it or add reranking.

The other one is buried facts. In a stress test with 15 buried-fact questions (`runs/stress_questions.txt`, output in
`runs/run_stress.txt`), 3 got declined when the
guide had the answer (elderberry, aged cheese, smoking). I first thought it was the model searching with
one word like `'smoking'`, but the full question didn't pass the floor either (best was 0.327 for
elderberry, and for smoking the right chunk wasn't even in the top 3). The fact is one line inside a long
list, so the chunk is mostly about something else. If that keeps happening I would try smaller chunks or
reranking before touching the floor.

---

## Structured I/O: dataclass vs. Pydantic (answer this one too)

**The call:** the API contract in `schemas.py` is Pydantic, not a `@dataclass` like Week 1's `Hit`.

Pydantic checks the request before the agent runs, so a missing question or `k=999` gets a clean 422. It
also turns the models into JSON and fills the `/docs` page from the types for free. A dataclass doesn't do
any of that. I think a dataclass is still fine for things that never leave the app, like Week 1's `Hit`
inside retrieval.
