"""Stage 4: run the agent and shape its messages into the AskResponse contract.

`build_agent` is written for you (it just composes your three stubs). `answer_question`
is YOURS — and it is the real lesson of the week: an agent emits a sprawling list of
messages; an API promises one clean, validated object. You close that gap here.
"""

from pathlib import Path
import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import Runnable

from .graph import build_agent_graph
from .index import build_retriever
from .schemas import AskRequest, AskResponse, Source, TraceStep
from .tools import WELLNESS_SEARCH_TOOL_NAME, build_web_search_tool, make_search_tool


def build_agent(corpus_path: Path, k: int = 3) -> Runnable:
    """Compose the three stubs into one ready agent. Called ONCE at startup by api.py.

    This is the plumbing that shows how your pieces fit: an index -> a tool over it ->
    a graph that can call the tools. It will raise NotImplementedError until the three
    stubs it calls are filled in.

    The agent gets a second source for free: `build_web_search_tool()` (written for you)
    returns a Tavily tool when `TAVILY_API_KEY` is set, and `None` otherwise. We append it to
    the tool list, so the agent can reach the live web the moment you add a key — and the graph
    needs no change, because `build_agent_graph` takes the whole list.
    """
    retriever = build_retriever(corpus_path, k=k)
    search_tool = make_search_tool(retriever)
    tools = [search_tool]
    web_search = build_web_search_tool()  # None unless TAVILY_API_KEY is set
    if web_search is not None:
        tools.append(web_search)
    return build_agent_graph(tools)


def answer_question(request: AskRequest, graph: Runnable) -> AskResponse:
    """Run the agent for one question and build the AskResponse.

    Args:
        request: the validated AskRequest (question + k).
        graph: the compiled graph from build_agent().

    Returns:
        An AskResponse: the final answer, whether retrieval was used, the cited sources,
        and the trace.

    If web search is enabled (a `TAVILY_API_KEY` is set), its ToolMessages show up in the trace
    too — but they don't match `SOURCE_LINE`, so a parser that keys off that prefix naturally
    skips them. That's correct: `sources` cite the guide; the web step is visible in `trace`.

    Hint: message role is `getattr(msg, "type", None)` -> "human" | "ai" | "tool". Tool calls
    live on `getattr(msg, "tool_calls", None)`. A ToolMessage carries `.name` and `.content`.
    Keep this function pure data-shaping — no model or retriever calls happen here.

    """

    """
        Walk the message list the agent returns and pull four things out of it:

        1. answer         -> the last message's `.content`.
        2. trace          -> one TraceStep per interesting message: an AI message with
                            `.tool_calls` is a "agent" step whose detail names the tool and
                            args; a ToolMessage is a "tools" step whose detail is its result.
        3. used_retrieval -> True if the wellness search tool appears anywhere in the trace.
                            Match it by name: `tools.WELLNESS_SEARCH_TOOL_NAME`.
        4. sources        -> parse the ToolMessages. Each block the tool emitted starts with
                            `[source chunk_id=<n> score=<x>]` (see tools.SOURCE_LINE), followed
                            by the chunk text. Turn each block into a Source(chunk_id, score,
                            preview=<first ~160 chars>). This is exactly the structured-output
                            seam from the notebook: messy text in, typed objects out.
    """
    # graph.invoke runs the state machine from START to END, looping between agent and tools as many
    # times as the routers decide, and returns the final state. request.k reaches the search tool
    # through the run config (the graph is built once at startup).
    result = graph.invoke(
        {"messages": [HumanMessage(content=request.question)]},
        config={"configurable": {"k": request.k}},
    )

    """ Notes:
        The message.type is a default value and it gets hidden from the final JSON Response. 

        The only way to see "human" | "ai" | "tool" is by doing one of the following and read the JSON:

            1. print(json.dumps(result, indent=2, default=lambda o: o.model_dump()))
            2. print(message.model_dump())

        so, as that information is only in 
        the code's docstrings(eg. https://reference.langchain.com/python/langchain-core/messages/ai/AIMessage/type), not in the guide pages.
        
        I will give preference to:
        
            from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
            if isinstance(message, AIMessage): 
        
        
        as I don't need to hunt down what Literal a class matches to.....
    """
    # print(json.dumps(result, indent=2, default=lambda o: o.model_dump()))

    messages = result["messages"]
    # print(json.dumps([m.model_dump() for m in messages], indent=2, default=str))

    trace = []
    sources = []
    used_retrieval = False

    for message in messages:
        # print(message.model_dump())
        if isinstance(message, AIMessage):
            for call in message.tool_calls:
                trace.append(
                    TraceStep(node="agent", detail=f"{call['name']}({call['args']})")
                )
        elif isinstance(message, ToolMessage):
            trace.append(TraceStep(node="tools", detail=message.content[:200]))
            if message.name == WELLNESS_SEARCH_TOOL_NAME:
                used_retrieval = True
                for block in message.content.split("[source ")[1:]:
                    header, _, text = block.partition("]\n")
                    id_part, score_part = header.split()
                    sources.append(
                        Source(
                            chunk_id=int(id_part.split("=")[1]),
                            score=float(score_part.split("=")[1]),
                            preview=text.strip()[:160],
                        )
                    )

    trace.append(TraceStep(node="agent", detail="final answer"))
    return AskResponse(
        answer=messages[-1].content,
        used_retrieval=used_retrieval,
        sources=sources,
        trace=trace,
    )
