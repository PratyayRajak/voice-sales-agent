"""PostgreSQL connection manager with connection pooling."""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Optional, AsyncIterator, Dict, Any
import asyncpg
from asyncpg.pool import Pool

logger = logging.getLogger(__name__)


class PostgresManager:
    """Manages PostgreSQL connections with connection pooling."""
    
    def __init__(
        self,
        host: str,
        port: int,
        database: str,
        user: str,
        password: str,
        min_pool_size: int = 5,
        max_pool_size: int = 20,
        command_timeout: float = 60.0
    ):
        """
        Initialize PostgreSQL connection manager.
        
        Args:
            host: Database host
            port: Database port
            database: Database name
            user: Database user
            password: Database password
            min_pool_size: Minimum number of connections in pool
            max_pool_size: Maximum number of connections in pool
            command_timeout: Command timeout in seconds
        """
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.min_pool_size = min_pool_size
        self.max_pool_size = max_pool_size
        self.command_timeout = command_timeout
        self._pool: Optional[Pool] = None
        self._lock = asyncio.Lock()
    
    async def initialize(self) -> None:
        """Initialize the connection pool."""
        async with self._lock:
            if self._pool is not None:
                logger.warning("Connection pool already initialized")
                return
            
            try:
                self._pool = await asyncpg.create_pool(
                    host=self.host,
                    port=self.port,
                    database=self.database,
                    user=self.user,
                    password=self.password,
                    min_size=self.min_pool_size,
                    max_size=self.max_pool_size,
                    command_timeout=self.command_timeout
                )
                logger.info(
                    f"PostgreSQL connection pool initialized: "
                    f"{self.min_pool_size}-{self.max_pool_size} connections"
                )
            except Exception as e:
                logger.error(f"Failed to initialize PostgreSQL connection pool: {e}")
                raise
    
    async def close(self) -> None:
        """Close the connection pool."""
        async with self._lock:
            if self._pool is None:
                logger.warning("Connection pool not initialized")
                return
            
            try:
                await self._pool.close()
                self._pool = None
                logger.info("PostgreSQL connection pool closed")
            except Exception as e:
                logger.error(f"Error closing PostgreSQL connection pool: {e}")
                raise
    
    @asynccontextmanager
    async def acquire(self) -> AsyncIterator[asyncpg.Connection]:
        """
        Acquire a connection from the pool.
        
        Yields:
            Database connection
        
        Raises:
            RuntimeError: If pool is not initialized
        """
        if self._pool is None:
            raise RuntimeError("Connection pool not initialized. Call initialize() first.")
        
        async with self._pool.acquire() as connection:
            yield connection
    
    async def execute(self, query: str, *args) -> str:
        """
        Execute a query that doesn't return results.
        
        Args:
            query: SQL query
            *args: Query parameters
        
        Returns:
            Query execution status
        """
        async with self.acquire() as conn:
            return await conn.execute(query, *args)
    
    async def fetch(self, query: str, *args) -> list:
        """
        Execute a query and fetch all results.
        
        Args:
            query: SQL query
            *args: Query parameters
        
        Returns:
            List of records
        """
        async with self.acquire() as conn:
            return await conn.fetch(query, *args)
    
    async def fetchrow(self, query: str, *args) -> Optional[asyncpg.Record]:
        """
        Execute a query and fetch one result.
        
        Args:
            query: SQL query
            *args: Query parameters
        
        Returns:
            Single record or None
        """
        async with self.acquire() as conn:
            return await conn.fetchrow(query, *args)
    
    async def fetchval(self, query: str, *args) -> Any:
        """
        Execute a query and fetch a single value.
        
        Args:
            query: SQL query
            *args: Query parameters
        
        Returns:
            Single value
        """
        async with self.acquire() as conn:
            return await conn.fetchval(query, *args)
    
    def is_initialized(self) -> bool:
        """Check if the connection pool is initialized."""
        return self._pool is not None
    
    def get_pool_stats(self) -> Dict[str, Any]:
        """
        Get connection pool statistics.
        
        Returns:
            Dictionary with pool statistics
        """
        if self._pool is None:
            return {"initialized": False}
        
        return {
            "initialized": True,
            "size": self._pool.get_size(),
            "free_size": self._pool.get_idle_size(),
            "min_size": self._pool.get_min_size(),
            "max_size": self._pool.get_max_size()
        }
