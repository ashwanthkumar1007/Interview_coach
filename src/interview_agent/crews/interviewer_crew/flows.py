from crewai import Agent
from crewai.flow.flow import Flow, listen, start
from crews.interviewer_crew.crews import GreeterCrew
from schemas.chat_schemas import InterviewState
from core.logger import logger
from services.llm_service import LLMService
from pydantic import BaseModel, Field


class GreetUserOutput(BaseModel):
    """Output model for the greet_user task."""
    is_domain_chosen: bool = Field(description="Flag indicating if the domain is chosen")
    chosen_domain: str = Field(description="The domain chosen for the interview")
    users_requests: list[str] = Field(description="List of user requests for the interview")
    level_of_difficulty: str = Field(description="The level of difficulty for the interview")
    role: str = Field(description="The user's role for the interview, such as entry-level, mid-level, or senior-level")

class InterviewFlowState(BaseModel):
    # flow_id: str = Field(description="Unique identifier for the flow instance")
    greeter_output : GreetUserOutput | None = Field(None, description="Output from the greeter crew")
    greeter_crew_history: list[dict[str, str]] = Field([], description="Conversation history with the greeter crew")


class InterviewFlow(Flow[InterviewFlowState]):

    @start()
    def greet_user(self):
        "Start the interview process by greeting the user."
        
        self.state.greeter_crew_history = []
        crew = GreeterCrew().crew()
        result = crew.kickoff()

        logger.info(f"Greeter crew result: {result}")

        # return structured result so the Flow logs capture it
        return {
            "crew_result": result
        }


# Run flow
if __name__ == "__main__":
    flow = InterviewFlow()
    output = flow.kickoff()
    print(output)
