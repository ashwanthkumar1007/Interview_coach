
from crewai import Agent, Crew, Task, Process

from crewai.project import CrewBase, agent, task, crew
from typing import List
from services.llm_service import LLMService
from pydantic import BaseModel

llm = LLMService().llm

class GreetUserOutput(BaseModel):
    """Output model for the greet_user task."""
    message: str


@CrewBase
class GreeterCrew:
    """Crew responsible for greeting users."""
    
    agents: List[Agent]
    tasks: List[Task]

    agents_config = "configs/greeter_agent.yaml"
    tasks_config = "configs/greeter_tasks.yaml"

    @agent
    def greeter(self) -> Agent:
        return Agent(
            config=self.agents_config["greeter"],
            verbose=True,
            llm=llm
        )
    
    @task
    def task(self) -> Task:
        return Task(
            config=self.tasks_config["greet_user"],
            output_pydantic=GreetUserOutput,
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True,
        )
        
@CrewBase
class InterviewRoundPlannerCrew:
    agents: List[Agent]
    tasks: List[Task]

    agents_config = "configs/interview_round_planner_agent.yaml"
    tasks_config = "configs/interview_round_planner_tasks.yaml"

    @agent
    def interview_round_planner(self) -> Agent:
        return Agent(
            config=self.agents_config["interview_round_planner"],
            verbose=True,
            llm=llm
        )

    @task
    def plan_interview_rounds(self) -> Task:
        return Task(
            config=self.tasks_config["plan_rounds"],
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True
        )
        
