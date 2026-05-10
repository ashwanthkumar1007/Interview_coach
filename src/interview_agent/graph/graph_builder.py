"""Graph builder for interview agents."""

import json
import logging
from pydantic import BaseModel
from langchain_core.messages import AIMessage
from interview_agent.agents.schemas.interview_agents_output_schema import OverallState
from interview_agent.llm.agent_factory import AgentFactory
from interview_agent.agents.constants import AgentName
from langgraph.graph import StateGraph, START, END

logger = logging.getLogger(__name__)


class _FinalSummary(BaseModel):
    final_interview_summary: str


class GraphBuilder():

    def __init__(self, agent_factory: AgentFactory, checkpointer):
        self.agent_factory = agent_factory
        self.checkpointer = checkpointer
        self.graph = None

    @staticmethod
    def _extract_ai_response(resp):
        """Parse the structured JSON from the agent response and pull out
        the conversational text from the inner ``messages`` field so the
        frontend receives readable text instead of raw JSON."""
        raw_content = resp["messages"][-1].content
        try:
            parsed = json.loads(raw_content)
        except (json.JSONDecodeError, TypeError):
            return raw_content, {}

        inner_messages = parsed.get("messages", [])
        ai_text = raw_content
        if inner_messages:
            last_msg = inner_messages[-1]
            if isinstance(last_msg, dict):
                ai_text = last_msg.get("content", raw_content)
            elif isinstance(last_msg, str):
                ai_text = last_msg
        return ai_text, parsed

    def _greeter(self, state: OverallState) -> dict:
        greeter_agent = self.agent_factory.get(AgentName.GREETER)
        resp = greeter_agent.invoke({"messages": state["messages"]})
        ai_text, parsed = self._extract_ai_response(resp)
        return {
            "messages": [AIMessage(content=ai_text)],
            "is_domain_chosen": parsed.get("is_domain_chosen", False),
            "chosen_domain": parsed.get("chosen_domain", ""),
            "users_requests": parsed.get("users_requests", []),
            "level_of_difficulty": parsed.get("level_of_difficulty", ""),
            "role": parsed.get("role", ""),
            "summary": parsed.get("summary", ""),
            "greet_user_completed": parsed.get("greet_user_completed", False),
        }

    def _interview_planner(self, state: OverallState) -> dict:
        logger.info("Planning interview based on: %s", state)
        interview_planner_agent = self.agent_factory.get(AgentName.INTERVIEW_PLANNER)
        resp = interview_planner_agent.invoke({"messages": state["messages"]})
        ai_text, parsed = self._extract_ai_response(resp)
        return {
            "messages": [AIMessage(content=ai_text)],
            "number_of_rounds_planned": parsed.get("number_of_rounds_planned", 0),
            "name_of_rounds": parsed.get("name_of_rounds", []),
            "planner_completed": parsed.get("planner_completed", False),
        }

    def _interview_coach(self, state: OverallState) -> dict:
        logger.info("Coaching interview based on: %s", state)
        coach_agent = self.agent_factory.get_conversational(AgentName.INTERVIEW_COACH)
        resp = coach_agent.invoke({"messages": state["messages"]})

        content = resp.content

        if "INTERVIEW_COMPLETE" in content:
            summary_model = self.agent_factory.llm_client.chat_model.with_structured_output(_FinalSummary)
            summary_resp = summary_model.invoke(state["messages"] + [resp])
            return {
                "messages": [resp],
                "completed_rounds": state.get("completed_rounds", []),
                "coach_completed": True,
                "final_interview_summary": summary_resp.final_interview_summary,
            }

        return {
            "messages": [resp],
            "completed_rounds": state.get("completed_rounds", []),
            "coach_completed": False,
            "final_interview_summary": "",
        }

    def _greeter_router(self, state: OverallState) -> str:
        if state.get("greet_user_completed", False):
            logger.debug("Greeter completed, continuing to interview planner")
            return "interview_planner"
        return "exit"

    def _planner_router(self, state: OverallState) -> str:
        if state.get("planner_completed", False):
            logger.debug("Planner completed, continuing to interview coach")
            return "interview_coach"
        return "exit"

    def build_graph(self):
        graph_builder = StateGraph(state_schema=OverallState)
        graph_builder.add_node("greeter", self._greeter)
        graph_builder.add_node("interview_planner", self._interview_planner)
        graph_builder.add_node("interview_coach", self._interview_coach)

        graph_builder.add_edge(START, "greeter")
        graph_builder.add_conditional_edges(
            "greeter",
            self._greeter_router,
            {"interview_planner": "interview_planner", "exit": END}
        )
        graph_builder.add_conditional_edges(
            "interview_planner",
            self._planner_router,
            {"interview_coach": "interview_coach", "exit": END}
        )
        graph_builder.add_edge("interview_coach", END)

        self.graph = graph_builder.compile(checkpointer=self.checkpointer)
        return self.graph
