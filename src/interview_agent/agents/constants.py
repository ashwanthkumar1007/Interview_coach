# Define the AgentName enum with string values

from enum import Enum

class AgentName(str, Enum):
    GREETER = "greeter"
    INTERVIEW_PLANNER = "interview_planner"
    INTERVIEW_COACH = "interview_coach"
