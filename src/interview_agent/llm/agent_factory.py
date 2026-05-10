# src/interview_agent/llm_client/agent_factory.py

import yaml
import importlib
from typing import Dict

from langchain_core.messages import SystemMessage
from langchain.agents.structured_output import ProviderStrategy
from langchain.agents import create_agent
from interview_agent.llm.llm_client import LLMClient
from interview_agent.prompts.prompt_registry import PromptRegistry
from interview_agent.agents.constants import AgentName
import logging
from interview_agent.agents.schemas.interview_agents_output_schema import OverallState, GreetUserOutput, InterviewPlannerOutput, InterviewCoachOutput

logger = logging.getLogger(__name__)

class AgentFactory:
    """
    Factory responsible for creating and caching LLM agents
    based on declarative YAML configuration.
    """

    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self._agent_configs: Dict[str, dict] = {}
        self._agent_cache: Dict[str, object] = {}

    def load_registry(self, path: str) -> None:
        """Loads agent definitions from YAML once at startup."""
        with open(path, "r") as f:
            self._agent_configs = yaml.safe_load(f)
            logger.debug(f"Loaded agent registry from {path}: {list(self._agent_configs.keys())} and configs: {self._agent_configs}")

    def get(self, agent_name: AgentName):
        """
        Returns a fully constructed agent.
        Uses caching to avoid rebuilding agents.
        """
        name = agent_name.value

        # Cached agent
        if name in self._agent_cache:
            return self._agent_cache[name]

        # Validate config
        if name not in self._agent_configs:
            raise ValueError(f"Agent '{name}' not found in registry")

        config = self._agent_configs[name]

        # Resolve prompt via PromptRegistry
        prompt_id = config["prompt_id"]
        prompt_text = PromptRegistry.get(prompt_id)

        # Load response schema dynamically
        schema_path = config["schema"]
        module_path, class_name = schema_path.rsplit(".", 1)
        module = importlib.import_module(module_path)
        schema_class = getattr(module, class_name)

        # Create agent
        agent = create_agent(
            model=self.llm_client.chat_model,
            tools=[],
            prompt=SystemMessage(content=prompt_text),
            response_format=ProviderStrategy(schema_class),
        )

        #Cache & return
        self._agent_cache[name] = agent
        return agent
