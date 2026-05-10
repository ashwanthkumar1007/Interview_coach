"""
Database configuration settings.
Manages database connections, vector store, and LangGraph checkpointer.
"""

import logging
from typing import Optional
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool

# Import psycopg (v3) for PostgresSaver
try:
    import psycopg
    from langgraph.checkpoint.postgres import PostgresSaver
    HAS_PSYCOPG3 = True
except ImportError:
    HAS_PSYCOPG3 = False
    logging.warning("psycopg3 not installed. PostgresSaver will not be available.")

from interview_agent.core.config import settings


class DatabaseConfig:
    """
    Centralized database configuration and connection management.
    Handles PostgreSQL connections, connection pooling, and LangGraph checkpointer.
    """
    
    _instance: Optional['DatabaseConfig'] = None
    
    def __new__(cls):
        """Singleton pattern to ensure single database configuration instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize database configuration only once."""
        if hasattr(self, '_initialized'):
            return
            
        self.host = settings.DB_HOST
        self.port = settings.DB_PORT
        self.user = settings.DB_USER
        self.password = settings.DB_PASSWORD
        self.database = settings.DB_NAME
        
        # Connection strings
        self.connection_string = self._create_connection_string()
        self.sync_connection_string = self._create_sync_connection_string()
        
        # Connection pool for synchronous operations
        self._connection_pool: Optional[ThreadedConnectionPool] = None
        
        # PGEngine for async operations (LangChain)
        self.pg_engine = None
        
        # PostgresSaver for LangGraph state management
        self._checkpointer: Optional[PostgresSaver] = None
        self._checkpointer_conn = None  # Store the persistent psycopg connection
        
        self._initialized = True
        logging.info("DatabaseConfig initialized")
        
    def _create_connection_string(self) -> str:
        """
        Creates async database connection string for SQLAlchemy/LangChain.
        
        Returns:
            str: Async PostgreSQL connection string using asyncpg driver
        """
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    def _create_sync_connection_string(self) -> str:
        """
        Creates synchronous database connection string for psycopg2/PostgresSaver.
        
        Returns:
            str: Sync PostgreSQL connection string
        """
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
        
    async def initialize_pg_engine(self):
        """
        Initializes PGEngine for async LangChain operations.

        Returns:
            PGEngine: Configured PGEngine instance
        """
        if self.pg_engine is not None:
            logging.info("PGEngine already initialized")
            return self.pg_engine
            
        from langchain_postgres import PGEngine
        
        logging.info("Initializing PGEngine...")
        self.pg_engine = PGEngine.from_connection_string(url=self.connection_string)
        logging.info("✅ PGEngine initialized successfully")
        return self.pg_engine
    
    def initialize_checkpointer(self) -> PostgresSaver:
        """
        Initializes PostgresSaver checkpointer for LangGraph state management.
        Creates a persistent psycopg connection that stays open for app lifetime.
        
        Returns:
            PostgresSaver: Configured checkpointer instance
            
        Raises:
            Exception: If checkpointer initialization fails
        """
        if self._checkpointer is not None:
            logging.info("Checkpointer already initialized")
            return self._checkpointer
        
        if not HAS_PSYCOPG3:
            raise RuntimeError(
                "psycopg (v3) is required for PostgresSaver. "
                "Install it with: pip install 'psycopg[binary]'"
            )
            
        try:
            logging.info("Initializing PostgresSaver checkpointer...")
            
            # Create a persistent psycopg connection (not psycopg2)
            # This connection will stay open for the application lifetime
            self._checkpointer_conn = psycopg.connect(
                self.sync_connection_string,
                autocommit=True  # Important for checkpointer operations
            )
            
            # Initialize checkpointer with the persistent connection
            self._checkpointer = PostgresSaver(self._checkpointer_conn)
            
            # Setup checkpoint tables
            self._checkpointer.setup()
            
            logging.info("✅ PostgresSaver checkpointer initialized with persistent connection")
            return self._checkpointer
            
        except Exception as e:
            logging.error(f"❌ Failed to initialize checkpointer: {e}")
            if self._checkpointer_conn:
                self._checkpointer_conn.close()
                self._checkpointer_conn = None
            raise
    
    def get_checkpointer(self) -> PostgresSaver:
        """
        Get the initialized checkpointer instance.
        
        Returns:
            PostgresSaver: The checkpointer instance
            
        Raises:
            RuntimeError: If checkpointer hasn't been initialized
        """
        if self._checkpointer is None:
            raise RuntimeError(
                "Checkpointer not initialized. Call initialize_checkpointer() first."
            )
        return self._checkpointer
    
    def initialize_connection_pool(
        self, 
        min_connections: int = 2, 
        max_connections: int = 10
    ) -> ThreadedConnectionPool:
        """
        Initializes connection pool for efficient connection management.
        
        Args:
            min_connections: Minimum number of connections in pool
            max_connections: Maximum number of connections in pool
            
        Returns:
            ThreadedConnectionPool: Configured connection pool
        """
        if self._connection_pool is not None:
            logging.info("Connection pool already initialized")
            return self._connection_pool
            
        try:
            logging.info(
                f"Initializing connection pool (min={min_connections}, max={max_connections})..."
            )
            
            self._connection_pool = ThreadedConnectionPool(
                minconn=min_connections,
                maxconn=max_connections,
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                dbname=self.database
            )
            
            logging.info("✅ Connection pool initialized")
            return self._connection_pool
            
        except Exception as e:
            logging.error(f"❌ Failed to initialize connection pool: {e}")
            raise
    
    def get_connection(self):
        """
        Get a connection from the pool or create a new one.
        
        Returns:
            connection: psycopg2 connection object
        """
        try:
            if self._connection_pool:
                conn = self._connection_pool.getconn()
                logging.debug("Connection retrieved from pool")
            else:
                conn = psycopg2.connect(
                    host=self.host,
                    port=self.port,
                    user=self.user,
                    password=self.password,
                    dbname=self.database,
                    cursor_factory=RealDictCursor
                )
                logging.debug("New connection created")
            
            return conn
            
        except Exception as e:
            logging.error(f"❌ Failed to get database connection: {e}")
            raise
    
    def release_connection(self, conn):
        """
        Release connection back to pool or close it.
        
        Args:
            conn: Connection to release
        """
        try:
            if self._connection_pool:
                self._connection_pool.putconn(conn)
                logging.debug("Connection returned to pool")
            else:
                conn.close()
                logging.debug("Connection closed")
                
        except Exception as e:
            logging.error(f"❌ Failed to release connection: {e}")

    def get_cursor(self):
        """
        Get a cursor from a connection. Caller must properly manage resources.
        
        Returns:
            tuple: (connection, cursor) - Both must be closed after use
        """
        conn = self.get_connection()
        cursor = conn.cursor()
        return conn, cursor
    
    async def health_check(self) -> bool:
        """
        Verify database connectivity.
        
        Returns:
            bool: True if database is accessible
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            cursor.close()
            self.release_connection(conn)
            
            logging.info("✅ Database health check passed")
            return result is not None
            
        except Exception as e:
            logging.error(f"❌ Database health check failed: {e}")
            return False
    
    def close_all(self):
        """
        Close all database connections and cleanup resources.
        Should be called during application shutdown.
        """
        logging.info("Closing all database connections...")
        
        # Close checkpointer connection (psycopg3)
        if self._checkpointer_conn is not None:
            try:
                self._checkpointer_conn.close()
                logging.info("✅ Checkpointer connection closed")
            except Exception as e:
                logging.error(f"Error closing checkpointer connection: {e}")
        
        # Close connection pool (psycopg2)
        if self._connection_pool:
            self._connection_pool.closeall()
            logging.info("✅ Connection pool closed")
        
        # PGEngine cleanup if needed
        if self.pg_engine:
            # Add cleanup logic if PGEngine provides it
            logging.info("✅ PGEngine cleanup completed")
        
        logging.info("All database connections closed")


# Singleton instance
db_config = DatabaseConfig()