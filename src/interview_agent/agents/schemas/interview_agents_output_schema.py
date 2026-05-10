"""Output schemas for interview agents"""

from langgraph.graph import MessagesState

#State
class GreetUserOutput(MessagesState):
    """State of the GreetUser agent"""
    is_domain_chosen: bool = False
    chosen_domain: str = ""
    users_requests: list[str] = []
    level_of_difficulty: str = ""
    role: str = ""
    summary: str = ""
    greet_user_completed: bool = False

class InterviewPlannerOutput(GreetUserOutput):
    """State of the InterviewPlanner agent"""
    number_of_rounds_planned: int = 0
    name_of_rounds: list[str] = []
    planner_completed: bool = False

class InterviewCoachOutput(GreetUserOutput):
    """State of the InterviewCoach agent"""
    completed_rounds: list[str] = []
    coach_completed: bool = False
    final_interview_summary: str = ""

class OverallState(MessagesState):
    """Combined state of all agents"""
    is_domain_chosen: bool = False
    chosen_domain: str = ""
    users_requests: list[str] = []
    level_of_difficulty: str = ""
    role: str = ""
    summary: str = ""
    greet_user_completed: bool = False
    number_of_rounds_planned: int = 0
    name_of_rounds: list[str] = []
    planner_completed: bool = False
    completed_rounds: list[str] = []
    coach_completed: bool = False
    final_interview_summary: str = ""
