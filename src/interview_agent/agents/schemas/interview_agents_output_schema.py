"""Output schemas for interview agents"""

from langgraph.graph import MessagesState
from typing import Optional

#State
class GreetUserOutput(MessagesState):
    """State of the GreetUser agent"""
    is_domain_chosen: bool
    chosen_domain: str
    users_requests: list[str]
    level_of_difficulty: str
    role: str
    summary: str
    greet_user_completed: bool

class InterviewPlannerOutput(GreetUserOutput):
    """State of the InterviewPlanner agent"""
    number_of_rounds_planned: int
    name_of_rounds: list[str]
    planner_completed: bool
    
class InterviewCoachOutput(GreetUserOutput):
    """State of the InterviewCoach agent"""
    completed_rounds: list[str]
    coach_completed: bool
    final_interview_summary: str

class OverallState(GreetUserOutput, InterviewPlannerOutput, InterviewCoachOutput):
    """Combined state of all agents"""
    pass


