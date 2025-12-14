# Interview Agent

An AI-powered interview system built with CrewAI, designed to conduct interactive technical interviews with intelligent agents.

## Project Structure

```
src/interview_agent/
├── agents/                          # Agent definitions and schemas
│   ├── agents/
│   │   └── interview_agent.py       # Main interview agent implementation
│   ├── constants.py                 # Agent-related constants
│   └── schemas/
│       └── interview_agents_output_schema.py  # Output schemas for agents
│
├── core/                            # Core application configuration
│   ├── __init__.py
│   ├── config.py                    # Configuration management
│   └── logger.py                    # Logging setup
│
│
├── dependencies/                    # Dependency injection
│   ├── auth_dependency.py           # Authentication dependencies
│   ├── chat_dependency.py           # Chat service dependencies
│   └── usecase_dependency.py        # Use case dependencies
│
├── entities/                        # Data models and entities
│   ├── update_history.py            # Update history entity
│   ├── usecase.py                   # Use case entity
│   └── user.py                      # User entity
│
├── graph/                           # Graph-based workflow
│   └── graph_builder.py             # Graph construction logic
│
├── infrastructure/                  # Infrastructure and external services
│   ├── db.py                        # Database connections
│   └── websocket_connection_manager.py  # WebSocket handling
│
├── llm/                             # LLM integration
│   ├── agent_factory.py             # Agent creation factory
│   ├── agent_registry.yaml          # Agent registry configuration
│   └── llm_client.py                # LLM client wrapper
│
├── prompts/                         # Prompt templates
│   ├── greeter_prompt.py            # Greeter agent prompts
│   ├── interview_coach_prompt.py    # Interview coach prompts
│   ├── interview_planner_prompt.py  # Interview planner prompts
│   └── prompt_registry.py           # Prompt registry management
│
├── repositories/                    # Data access layer
│   ├── auth_repository.py           # Authentication repository
│   └── usecase_repository.py        # Use case repository
│
├── routes/                          # API routes
│   └── chat_routes.py               # Chat API endpoints
│
├── schemas/                         # API request/response schemas
│   ├── auth_schema.py               # Authentication schemas
│   └── chat_schemas.py              # Chat schemas
│
├── services/                        # Business logic layer
│   ├── auth_service.py              # Authentication service
│   ├── chat_service.py              # Chat service
│   └── llm_service.py               # LLM service
│
├── graph.ipynb                      # Jupyter notebook for graph exploration
├── main.py                          # Application entry point
└── logs/                            # Application logs directory
```

## Directory Descriptions

| Directory         | Purpose                                     |
| ----------------- | ------------------------------------------- |
| `agents/`         | Defines AI agents and their output schemas  |
| `core/`           | Central configuration and logging setup     |
| `crews/`          | CrewAI crew orchestration with configs      |
| `dependencies/`   | Dependency injection containers             |
| `entities/`       | Domain models and data structures           |
| `graph/`          | Workflow graph construction                 |
| `infrastructure/` | Database and external service integrations  |
| `llm/`            | LLM client and agent factory patterns       |
| `prompts/`        | Prompt templates and management             |
| `repositories/`   | Data access abstraction layer               |
| `routes/`         | API endpoint definitions                    |
| `schemas/`        | Pydantic models for API validation          |
| `services/`       | Business logic and use case implementations |

## Key Components

- **Agents**: Interview agents, greeter, and interview round planner
- **Services**: Chat service, authentication, and LLM integration
- **Infrastructure**: Database and WebSocket connection management
- **Entities**: User, use case, and update history models

## Getting Started

See the main project README for installation and usage instructions.


┌─────────────────────────────────────────────┐
│         FastAPI Application                  │
│                                              │
│  ┌──────────────────────────────────────┐  │
│  │  Lifespan (Startup)                  │  │
│  │  1. Create psycopg connection        │  │
│  │  2. Keep connection open             │  │
│  │  3. Initialize PostgresSaver         │  │
│  └──────────────────────────────────────┘  │
│                                              │
│  ┌──────────────────────────────────────┐  │
│  │  Request Handler (Sync)              │  │
│  │  • graph.stream()                    │  │
│  │  • Blocks thread during DB ops       │  │
│  │  • Connection reused                 │  │
│  └──────────────────────────────────────┘  │
│                                              │
│  ┌──────────────────────────────────────┐  │
│  │  Shutdown                            │  │
│  │  • Close connection                  │  │
│  └──────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
                    ↓
        ┌───────────────────────┐
        │  PostgreSQL Database  │
        │  (psycopg v3)         │
        └───────────────────────┘