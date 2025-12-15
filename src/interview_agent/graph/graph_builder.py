"""Graph builder for interview agents."""

import json
from agents.schemas.interview_agents_output_schema import OverallState
from llm.llm_client import LLMClient
from llm.agent_factory import AgentFactory
from agents.constants import AgentName
from langgraph.graph import StateGraph, MessagesState, START, END
from agents.schemas.interview_agents_output_schema import GreetUserOutput
from agents.schemas.interview_agents_output_schema import InterviewPlannerOutput
from agents.schemas.interview_agents_output_schema import InterviewCoachOutput
from langgraph.checkpoint.memory import InMemorySaver
from  agents.constants import AgentName

from core.logging_config import get_logger

logger = get_logger(__name__)

class GraphBuilder():
    
    def __init__(self, agent_factory: AgentFactory, checkpointer):
        """
        Constructor for GraphBuilder.

        Args:
            agent_factory (AgentFactory): Factory to create agents.
        """
        self.agent_factory = agent_factory
        self.checkpointer = checkpointer
        self.graph = None
        

    #Node functions
    def _greeter(self, state: MessagesState) -> GreetUserOutput:
        """
        Greeter node function to greet and gather information about the interview.
        
        args:
            state (MessagesState): The current state containing user messages.
            
        returns: 
            GreetUserOutput: The state after greeting and gathering user information.
        """
        logger.info(f"Greeter: {state}")
        greeter_agent = self.agent_factory.get(AgentName.GREETER)
        resp = greeter_agent.invoke({"messages": state["messages"]})
        return resp


    def _interview_planner(self, state: GreetUserOutput) -> OverallState:
        """
        Plans the interview structure based on user preferences.

        Args:
            state (GreetUserOutput): The state containing user preferences gathered from the greeter.

        Returns:
            InterviewPlannerOutput: The planned interview structure.
        """

        logger.debug(f"Planning interview based on: {state}")
        interview_planner_agent = self.agent_factory.get(AgentName.INTERVIEW_PLANNER)
        resp = interview_planner_agent.invoke({"messages": state["messages"]})
        return resp

    def _interview_coach(self, state: OverallState) -> InterviewCoachOutput:
        """
        Coaches the user through the interview rounds based on the planned structure.

        Args:
            state (OverallState): The state containing the planned interview structure and user information.

        Returns:
            InterviewCoachOutput: The state after coaching through the interview rounds.
        """

        logger.debug(f"Coaching interview based on: {state}")
        interview_coach_agent = self.agent_factory.get(AgentName.INTERVIEW_COACH)
        resp = interview_coach_agent.invoke({"messages": state["messages"]})
        return resp

    #Conditional Edge function
    def _router(self, state: OverallState) -> str:
        content = state["messages"][-1].content
        logger.debug(type(content))
        OverallState = json.loads(content)
        logger.debug(OverallState.keys())
        
        if (
        "greet_user_completed" in OverallState and OverallState["greet_user_completed"]
        and "planner_completed" not in OverallState
        and "coach_completed" not in OverallState
        ):
            logger.debug("output from greeter: %s", OverallState["greet_user_completed"])
        
        if "planner_completed" in OverallState and "coach_completed" not in OverallState:
            logger.debug("output from planner: %s", OverallState["planner_completed"])

        if (
        "greet_user_completed" in OverallState and OverallState["greet_user_completed"]
        and "planner_completed" not in OverallState
        and "coach_completed" not in OverallState
        ):
            logger.info("Greeter completed, continuing to interview planner")
            return "interview_planner"

        elif (
            "planner_completed" in OverallState and OverallState["planner_completed"] 
            and "coach_completed" not in OverallState
        ):
            logger.info("Interview Planner completed, continuing to interview coach")
            return "interview_coach"
        
        return "exit"
    
    

    def build_graph(self):
        # Graph Definition
        graph_builder = StateGraph(state_schema=OverallState)
        graph_builder.add_node("greeter", self._greeter)
        graph_builder.add_node("interview_planner", self._interview_planner)
        graph_builder.add_node("interview_coach", self._interview_coach)

        graph_builder.add_edge(START, "greeter")
        graph_builder.add_conditional_edges(
            "greeter",
            self._router,
            {"interview_planner": "interview_planner", "exit": END}
        )
        graph_builder.add_conditional_edges(
            "interview_planner",
            self._router,
            {"interview_coach": "interview_coach", "exit": END}
        )
        graph_builder.add_edge("interview_planner", END)


        # checkpointer = InMemorySaver()
        self.graph = graph_builder.compile(checkpointer=self.checkpointer)
        return self.graph