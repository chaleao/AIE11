"""Stage 3: the agent loop, built from scratch with LangGraph.

YOUR CODE GOES HERE. `should_continue` and `build_agent_graph` raise NotImplementedError.

This is the Session 4 notebook, Task 2 and Task 5 — the ReAct loop as an explicit graph.
`AgentState`, the system prompt, and the model name are given. The two things you write are
the router (the one real decision in any agent) and the graph that wires it together.
"""

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.runnables import Runnable
from langchain_core.tools import BaseTool
from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from .index import CHAT_MODEL
from .tools import NOTHING_FOUND, WELLNESS_SEARCH_TOOL_NAME

SYSTEM_PROMPT = (
    "You are a supportive wellness assistant with a health & wellness knowledge base.\n"
    "- For questions about health, fitness, nutrition, sleep, or stress, ALWAYS call the "
    "search_wellness_knowledge tool first and answer from what it returns.\n"
    "- Use ONLY facts stated in the tool results. Do not add numbers, steps, or details from your "
    "own knowledge. If the guide only names something without explaining it, say the guide "
    "mentions it but doesn't explain it.\n"
    "- If the knowledge base doesn't cover it, say so honestly rather than guessing.\n"
    "- For anything else (math, coding, general knowledge, etc.), do not answer it. Say you can only "
    "help with topics from the Health & Wellness Guide.\n"
    "- You may reply to greetings and say what you can help with.\n"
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


DECLINE_MESSAGE = (
    "I don't have information on that in the Health & Wellness Guide, so I can't answer it. "
    "For medical questions, please consult a healthcare professional."
)


def after_tools(state: AgentState) -> Literal["agent", "decline"]:
    """Step 4 augmentation: if the guide search found nothing above SCORE_FLOOR, decline
    deterministically — the model never gets a second turn to answer from the web or memory."""
    for message in reversed(state["messages"]):
        if not isinstance(message, ToolMessage):
            break  # only look at this round's tool results
        if message.name == WELLNESS_SEARCH_TOOL_NAME and message.content == NOTHING_FOUND:
            return "decline"
    return "agent"


def decline(state: AgentState):
    return {"messages": [AIMessage(content=DECLINE_MESSAGE)]}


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
    # builder = the blueprint (nodes + edges). .compile() turns it into the runnable graph.
    builder = StateGraph(AgentState)
    builder.add_node("agent", agent)
    builder.add_node("tools", ToolNode(tools))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", should_continue, {"tools": "tools", "end":END})
    builder.add_node("decline", decline)
    builder.add_conditional_edges("tools", after_tools, {"agent": "agent", "decline": "decline"})
    builder.add_edge("decline", END)

    print("Agentic RAG built ready to conquer the human species")
    return builder.compile()
