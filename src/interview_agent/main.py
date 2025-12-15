"""
FastAPI entrypoint for Interview Agent service.
Uses lifespan for proper startup/shutdown handling with optimized resource management.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from infrastructure.db import db_config
from llm.llm_client import LLMClient
from core.logging_config import LoggingConfig
from middleware.logging_middleware import RequestLoggingMiddleware
from llm.agent_factory import AgentFactory
from graph.graph_builder import GraphBuilder
from routes.interview_routes import interview_router
from pathlib import Path

# ---------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------
def configure_logging() -> None:
    """Configure application-wide logging."""
    LoggingConfig.setup(
        log_level=settings.LOG_LEVEL,
        log_dir=Path(settings.LOG_DIR),
        enable_file_logging=settings.ENABLE_FILE_LOGGING,
        enable_json_logging=settings.ENABLE_JSON_LOGGING,
        app_name="interview_agent"
    )

# ---------------------------------------------------------
# Application Lifespan
# ---------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager:
    - Startup: Initialize all shared resources
    - Shutdown: Cleanup resources gracefully
    """
    configure_logging()
    logging.info("=" * 60)
    logging.info("🚀 Starting Interview Agent Application")
    logging.info("=" * 60)
    
    # Track initialization success
    initialization_successful = False
    checkpointer = None
    
    try:
        # 1️⃣ Initialize Database Infrastructure
        logging.info("📊 Initializing database infrastructure...")
        
        # Initialize connection pool for efficient connection management
        db_config.initialize_connection_pool(
            min_connections=settings.DB_POOL_MIN if hasattr(settings, 'DB_POOL_MIN') else 2,
            max_connections=settings.DB_POOL_MAX if hasattr(settings, 'DB_POOL_MAX') else 10
        )
        
        # Initialize PGEngine for async LangChain operations
        await db_config.initialize_pg_engine()
        
        # Initialize PostgresSaver checkpointer for LangGraph state management
        checkpointer = db_config.initialize_checkpointer()
        
        # Verify database connectivity
        db_healthy = await db_config.health_check()
        if not db_healthy:
            raise RuntimeError("Database health check failed")
        
        logging.info("✅ Database infrastructure initialized")
        
        # 2️⃣ Initialize LLM Client
        logging.info("🤖 Initializing LLM client...")
        llm_client = LLMClient()
        await llm_client.initialize()
        logging.info("✅ LLM client initialized")
        
        # 3️⃣ Initialize Agent Factory
        logging.info("🏭 Initializing agent factory...")
        agent_factory = AgentFactory(llm_client=llm_client)
        agent_factory.load_registry(settings.AGENT_REGISTRY_PATH)
        logging.info("✅ Agent factory initialized")
        
        # 4️⃣ Build LangGraph
        logging.info("🔗 Building LangGraph workflow...")
        graph_builder = GraphBuilder(
            agent_factory=agent_factory,
            checkpointer=checkpointer
        )
        graph = graph_builder.build_graph()
        logging.info("✅ LangGraph workflow built")
        
        # 5️⃣ Store in FastAPI app state
        app.state.db_config = db_config
        app.state.llm_client = llm_client
        app.state.agent_factory = agent_factory
        app.state.graph = graph
        app.state.checkpointer = checkpointer
        
        initialization_successful = True
        
        logging.info("=" * 60)
        logging.info("✅ Interview Agent Application Started Successfully")
        logging.info("=" * 60)
        
        # Application is now ready to serve requests
        yield
        
    except Exception as e:
        logging.error("=" * 60)
        logging.error(f"❌ Failed to start application: {e}")
        logging.error("=" * 60)
        raise
    
    finally:
        # ---- Shutdown Phase ----
        logging.info("=" * 60)
        logging.info("🛑 Shutting down Interview Agent Application")
        logging.info("=" * 60)
        
        if initialization_successful:
            # Cleanup resources in reverse order of initialization
            
            # Close database connections
            logging.info("Closing database connections...")
            db_config.close_all()
            
            # Cleanup LLM client if needed
            if hasattr(llm_client, 'close'):
                logging.info("Closing LLM client...")
                await llm_client.close()
            
            logging.info("✅ Cleanup completed")
        
        logging.info("=" * 60)
        logging.info("👋 Interview Agent Application Stopped")
        logging.info("=" * 60)


# ---------------------------------------------------------
# App Factory
# ---------------------------------------------------------
def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    app = FastAPI(
        title="Interview Agent API",
        description="AI-powered interview agent with LangGraph state management",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc"
    )
    
    # CORS middleware (configure based on your needs)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    if settings.LOG_REQUESTS:
        app.add_middleware(
            RequestLoggingMiddleware,
            log_request_body=False,  # Set to True only in development
            log_response_body=False,  # Set to True only in development
            exclude_paths=["/health", "/docs", "/openapi.json"]
        )
    # Include routers
    app.include_router(interview_router, prefix="/api/v1")
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """
        Health check endpoint to verify service status.
        """
        try:
            db_healthy = await db_config.health_check()
            return {
                "status": "healthy" if db_healthy else "unhealthy",
                "service": "interview-agent",
                "version": "1.0.0",
                "database": "connected" if db_healthy else "disconnected"
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "service": "interview-agent",
                "error": str(e)
            }
    
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Interview Agent API",
            "version": "1.0.0",
            "docs": "/docs"
        }
    
    return app


# ---------------------------------------------------------
# ASGI Entrypoint
# ---------------------------------------------------------
app = create_app()


# ---------------------------------------------------------
# Development Server
# ---------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="debug"
    )