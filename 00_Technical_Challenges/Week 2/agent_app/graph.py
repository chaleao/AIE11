"""Stage 3: the agent loop, built from scratch with LangGraph.

YOUR CODE GOES HERE. `should_continue` and `build_agent_graph` raise NotImplementedError.

This is the Session 4 notebook, Task 2 and Task 5 — the ReAct loop as an explicit graph.
`AgentState`, the system prompt, and the model name are given. The two things you write are
the router (the one real decision in any agent) and the graph that wires it together.
"""

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from .index import CHAT_MODEL

SYSTEM_PROMPT = (
    "You are a supportive wellness assistant with a health & wellness knowledge base.\n"
    "- For questions about health, fitness, nutrition, sleep, or stress, ALWAYS call the "
    "search_wellness_knowledge tool first and answer from what it returns.\n"
    "- If the knowledge base doesn't cover it, say so honestly rather than guessing. For current "
    "information it can't contain (recent research, today's conditions), use the web search tool "
    "if one is available.\n"
    "- For anything else, just answer directly.\n"
    "- Be encouraging, and remind users to consult a professional for medical concerns."
)


class AgentState(TypedDict):
    """The agent's whole memory: a list of messages, appended to as it loops."""

    messages: Annotated[list[BaseMessage], add_messages]


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """Route to the tools node if the model requested a tool; otherwise finish.

    Returns:
        "tools" if the last message has tool calls, "end" otherwise.
    """
    if state["messages"][-1].tool_calls:
        return "tools"
    return "end"


def build_agent_graph(tools: list[BaseTool]) -> Runnable:
    """Wire the ReAct loop and compile it.

    Args:
        tools: the tools the agent may call. `service.build_agent` passes the wellness search
            tool from tools.make_search_tool(), plus the optional web search tool when a
            `TAVILY_API_KEY` is set. You don't special-case them — bind and route the whole list.

    Returns:
        A compiled LangGraph you can `.invoke({"messages": [...]})`.

    Hint: define the agent node as a closure *inside* this function so it can see
    `llm_with_tools`. That mirrors the notebook, where the node read a module-level binding.

    Guardrail worth knowing: a compiled graph takes a `recursion_limit` at invoke time, so a
    confused loop stops instead of running forever. Bounding it cleanly is a Step 4 option.
    """

    """
        1. Build the model and bind the tools:
           llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
           llm_with_tools = llm.bind_tools(tools)
    """
    llm = ChatOpenAI(model=CHAT_MODEL, temperature=0)
    llm_with_tools = llm.bind_tools(tools)


    """
        2. Define the agent node — 
           a function that prepends SystemMessage(SYSTEM_PROMPT) to state["messages"], calls llm_with_tools, and returns {"messages": [response]}.
    """
    def agent(state: AgentState):
        messages = llm_with_tools.invoke([SystemMessage(content=SYSTEM_PROMPT)] + state["messages"])
        return {"messages":messages}
    
    """
        3. Make the tools node with `ToolNode(tools)`.
        4. Build a StateGraph(AgentState): add "agent" and "tools" nodes, edge START->agent,
           a conditional edge from "agent" using should_continue ({"tools": "tools", "end": END}),
           and an edge "tools"->"agent" (the loop). `.compile()` and return it.
    """
    graph = StateGraph(AgentState)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "end":END})
    graph.add_edge("tools", "agent")

    print("Agentic RAG built ready to conquer the human species")
    return graph.compile()
