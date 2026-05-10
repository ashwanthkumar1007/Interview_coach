# src/interview_agent/llm_client/agent_factory.py

import yaml
import importlib
from typing import Dict

from pydantic import create_model
from langchain_core.messages import SystemMessage
from langchain_core.runnables import RunnableLambda
from langchain.agents.structured_output import ProviderStrategy
from langchain.agents import create_agent
from interview_agent.llm.llm_client import LLMClient
from interview_agent.prompts.prompt_registry import PromptRegistry
from interview_agent.agents.constants import AgentName
import logging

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

    @staticmethod
    def _collect_typed_dict_defaults(schema_class):
        """Walk __orig_bases__ to collect defaults that TypedDict
        copies annotations for but does not inherit via the MRO."""
        defaults = {}
        for base in getattr(schema_class, "__orig_bases__", ()):
            if hasattr(base, "__annotations__"):
                defaults.update(AgentFactory._collect_typed_dict_defaults(base))
        for key, value in schema_class.__dict__.items():
            if not key.startswith("_") and key in getattr(schema_class, "__annotations__", {}):
                defaults[key] = value
        return defaults

    @staticmethod
    def _to_response_schema(schema_class):
        """Convert a TypedDict schema to a flat Pydantic BaseModel.

        TypedDict fields are always required, even with ``= default`` syntax.
        ProviderStrategy needs a Pydantic model where defaults make fields
        optional so the LLM isn't forced to return every inherited field on
        every conversational turn.  ``messages`` stays required so the LLM
        always includes its conversational response.
        """
        annotations = dict(getattr(schema_class, "__annotations__", {}))
        # Replace LangGraph's Annotated messages type with a plain list
        # but keep it required so the LLM always returns a response
        if "messages" in annotations:
            annotations["messages"] = list

        defaults = AgentFactory._collect_typed_dict_defaults(schema_class)

        fields = {}
        for name, type_ in annotations.items():
            if name == "messages":
                fields[name] = (list, ...)  # required — carries the AI reply
            else:
                fields[name] = (type_, defaults.get(name, ...))

        return create_model(f"{schema_class.__name__}Schema", **fields)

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

        # Create agent with a flat Pydantic model so defaults are honoured
        response_schema = self._to_response_schema(schema_class)
        agent = create_agent(
            model=self.llm_client.chat_model,
            tools=[],
            prompt=SystemMessage(content=prompt_text),
            response_format=ProviderStrategy(response_schema),
        )

        #Cache & return
        self._agent_cache[name] = agent
        return agent

    def get_conversational(self, agent_name: AgentName):
        """
        Returns a plain chat chain bound with the system prompt only.
        No ProviderStrategy or response_format — returns a raw AIMessage.
        """
        name = agent_name.value
        cache_key = f"{name}_conversational"

        if cache_key in self._agent_cache:
            return self._agent_cache[cache_key]

        if name not in self._agent_configs:
            raise ValueError(f"Agent '{name}' not found in registry")

        config = self._agent_configs[name]
        prompt_id = config["prompt_id"]
        prompt_text = PromptRegistry.get(prompt_id)

        system_msg = SystemMessage(content=prompt_text)

        def prepend_system(inputs):
            return [system_msg] + inputs["messages"]

        chain = RunnableLambda(prepend_system) | self.llm_client.chat_model

        self._agent_cache[cache_key] = chain
        return chain
