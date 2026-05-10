# Interview Agent

An AI-powered mock interview system built with LangChain and LangGraph. Helps users prepare for technical interviews through interactive mock interviews powered by intelligent agents.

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
├── dependencies/                    # Dependency injection
│   ├── auth_dependency.py           # Authentication dependencies
│   ├── chat_dependency.py           # Chat service dependencies
│   └── usecase_dependency.py        # Use case dependencies
│
├── entities/                        # Data models and entities (IN PROGRESS)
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
│   ├── chat_routes.py               # Chat API endpoints
│   └── interview_routes.py          # Interview graph API endpoints
│
├── schemas/                         # API request/response schemas (IN PROGRESS)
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

| Directory         | Purpose                                     | Status         |
| ----------------- | ------------------------------------------- | -------------- |
| `agents/`         | Defines AI agents and their output schemas  | ✅ Active      |
| `core/`           | Central configuration and logging setup     | ✅ Active      |
| `dependencies/`   | Dependency injection containers             | ✅ Active      |
| `entities/`       | Domain models and data structures           | 🔄 In Progress |
| `graph/`          | Workflow graph construction                 | ✅ Active      |
| `infrastructure/` | Database and external service integrations  | ✅ Active      |
| `llm/`            | LLM client and agent factory patterns       | ✅ Active      |
| `prompts/`        | Prompt templates and management             | ✅ Active      |
| `repositories/`   | Data access abstraction layer               | ✅ Active      |
| `routes/`         | API endpoint definitions                    | ✅ Active      |
| `schemas/`        | Pydantic models for API validation          | 🔄 In Progress |
| `services/`       | Business logic and use case implementations | ✅ Active      |

## API Endpoints

### Interview Routes (`/interview`)

- **POST `/interview/ask`** - Send message to interview graph

  - Query/Body Parameters:
    - `user_message`: User's input message
    - `thread_id`: Session thread ID
  - Returns: JSON with graph responses and conversation data

- **GET `/interview/health`** - Health check for interview service
  - Returns: Service status and graph availability

## Key Components

- **Agents**: Interview agents, greeter, and interview round planner
- **Graph**: LangGraph-based state machine for interview workflow
- **Services**: Chat service, authentication, and LLM integration
- **Infrastructure**: Database and WebSocket connection management
- **Entities**: User, use case, and update history models (in progress)
- **Prompts**: Dynamic prompt management for different agent roles
- **Repositories**: Data access layer for persistence
- **Routes**: FastAPI endpoints for API interaction

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL database (running locally or remotely)
- Azure OpenAI API credentials

### Installation

1. Clone the repository

2. Install dependencies using `uv`:

   ```bash
   uv sync
   ```

3. Start PostgreSQL (if using Homebrew on macOS):

   ```bash
   brew services start postgresql@17
   ```

4. Configure environment variables by creating a `.env` file in the project root:

   ```
   AZURE_OPENAI_ENDPOINT=<your-endpoint>
   AZURE_OPENAI_API_KEY=<your-key>
   AZURE_OPENAI_CHAT_MODEL_DEPLOYMENT_NAME=gpt-4.1
   AZURE_OPENAI_CHAT_MODEL_API_VERSION=2025-01-01-preview
   AZURE_OPENAI_EMBEDDING_MODEL_DEPLOYMENT_NAME=text-embedding-3-large
   AZURE_OPENAI_EMBEDDING_MODEL_API_VERSION=2023-05-15

   DB_HOST=localhost
   DB_PORT=5432
   DB_USER=postgres
   DB_PASSWORD=postgres
   DB_NAME=sharepoint
   DB_URI=postgresql://postgres:postgres@localhost:5432/sharepoint
   VECTOR_TABLE_NAME=vectorstore_large

   AGENT_REGISTRY_PATH=src/interview_agent/llm/agent_registry.yaml
   ```

### Running the Application

Run the server from the **project root** directory:

```bash
uv run interview-coach
```

Or alternatively:

```bash
python -m uvicorn interview_agent.main:app --reload
```

The API will be available at `http://localhost:8000`

Access the interactive API documentation at `http://localhost:8000/docs`

### Testing the Interview API

Send a message to the interview graph:

```bash
curl -X POST "http://localhost:8000/api/v1/interview/ask?user_message=hi&thread_id=user123"
```
