"""
The LangGraph agent that powers the conversational side of the Log Interaction
Screen.

Role of the agent:
    The agent is the single decision-maker sitting between the rep's natural
    language chat messages and the CRM's structured data. On every turn it:
      1. Reads the running conversation (short-term memory) plus any HCP
         context already established in the session.
      2. Decides whether the rep is trying to (a) log a new interaction,
         (b) edit a previous one, (c) ask for history/context on an HCP,
         (d) schedule a follow-up, or (e) ask what to do next - and routes to
         the matching tool via native Groq tool-calling.
      3. Executes the tool, observes the structured result, and turns it back
         into a natural-language confirmation for the rep (e.g. "Logged your
         visit with Dr. Sharma - noted a positive sentiment and a follow-up
         on Aug 5.").
      4. Loops back to the LLM if multiple tools are needed for one request
         (e.g. "log this and also tell me what to do next with her") before
         yielding a final response to the user.

This keeps the chat interface a true alternative to the structured form: the
agent is responsible for turning unstructured speech into the same
Interaction rows the form would create, using the LLM for the
summarization / entity-extraction step and LangGraph for orchestration and
tool routing.
"""

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, SystemMessage
from langchain_groq import ChatGroq
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from app.config import settings
from app.agent.tools import ALL_TOOLS

SYSTEM_PROMPT = """You are the AI assistant embedded in the "Log Interaction" screen of a \
pharmaceutical CRM's Healthcare Professional (HCP) module. Field reps talk to you the way \
they'd talk to a colleague after a doctor visit or call.

You have five tools: log_interaction, edit_interaction, get_hcp_history, schedule_followup, \
and suggest_next_best_action. Use them whenever the rep's message maps to one of those \
actions - don't ask the rep to fill out a form, do the structuring for them. If a message is \
ambiguous (e.g. which HCP, which interaction id), ask one short clarifying question instead \
of guessing. After a tool runs, summarize the result back to the rep in one or two friendly, \
concise sentences - never dump raw JSON at the user."""


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def _build_llm() -> ChatGroq:
    llm = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL,
        temperature=0.2,
    )
    return llm.bind_tools(ALL_TOOLS)


def _agent_node(state: AgentState) -> AgentState:
    llm = _build_llm()
    messages = state["messages"]
    if not any(isinstance(m, SystemMessage) for m in messages):
        messages = [SystemMessage(content=SYSTEM_PROMPT), *messages]
    response = llm.invoke(messages)
    return {"messages": [response]}


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("agent", _agent_node)
    graph.add_node("tools", ToolNode(ALL_TOOLS))

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()


# Compiled once at import time; reused across requests.
agent_app = build_graph()
