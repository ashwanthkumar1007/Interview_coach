"""
Prompt Registry for all agents.

This module centralizes and manages all system prompts so they can be
imported cleanly from one place and used by AgentFactory or any other
LLM orchestration layer.

Usage:
    from interview_agent.prompts.registry import PromptRegistry

    prompt = PromptRegistry.get("greeter")
"""

from typing import Dict

from interview_agent.prompts.greeter_prompt import GREETER_SYSTEM_PROMPT
from interview_agent.prompts.interview_planner_prompt import INTERVIEW_PLANNER_SYSTEM_PROMPT
from interview_agent.prompts.interview_coach_prompt import INTERVIEW_COACH_SYSTEM_PROMPT


class PromptRegistry:
    """
    A global registry for storing and retrieving agent prompts.
    """

    _registry: Dict[str, str] = {}

    @classmethod
    def register(cls, name: str, prompt: str) -> None:
        """
        Registers a prompt under a given name.

        Args:
            name (str): The unique agent identifier.
            prompt (str): The system prompt text.

        Raises:
            ValueError: If the agent name is already registered.
        """
        if name in cls._registry:
            raise ValueError(f"Prompt '{name}' is already registered.")

        cls._registry[name] = prompt

    @classmethod
    def get(cls, name: str) -> str:
        """
        Retrieves a prompt by its registry name.

        Args:
            name (str): The agent name.

        Returns:
            str: The stored system prompt.

        Raises:
            KeyError: If the prompt isn't found.
        """
        if name not in cls._registry:
            raise KeyError(f"Prompt '{name}' not found in PromptRegistry.")

        return cls._registry[name]

    @classmethod
    def list_prompts(cls) -> Dict[str, str]:
        """Returns a copy of the entire prompt registry."""
        return dict(cls._registry)


# ---------------------------------------------------------
# Register all prompts here (single source of truth)
# ---------------------------------------------------------

PromptRegistry.register("greeter", GREETER_SYSTEM_PROMPT)
PromptRegistry.register("interview_planner", INTERVIEW_PLANNER_SYSTEM_PROMPT)
PromptRegistry.register("interview_coach", INTERVIEW_COACH_SYSTEM_PROMPT)
