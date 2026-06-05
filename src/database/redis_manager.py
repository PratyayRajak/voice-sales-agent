"""Redis connection manager for session state management."""

import json
import logging
from typing import Optional, Dict, Any
import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool

logger = logging.getLogger(__name__)


class RedisManager:
    """Manages Redis connections for session state storage."""
    
    def __init__(
        self,
        host: str,
        port: int,
        db: int = 0,
        password: Optional[str] = None,
        max_connections: int = 50,
        socket_timeout: float = 5.0,
        socket_connect_timeout: float = 5.0,
        decode_responses: bool = False
    ):
        """
        Initialize Redis connection manager.
        
        Args:
            host: Redis host
            port: Redis port
            db: Redis database number
            password: Redis password (optional)
            max_connections: Maximum number of connections in pool
            socket_timeout: Socket timeout in seconds
            socket_connect_timeout: Socket connect timeout in seconds
            decode_responses: Whether to decode responses to strings
        """
        self.host = host
        self.port = port
        self.db = db
        self.password = password
        self.max_connections = max_connections
        self.socket_timeout = socket_timeout
        self.socket_connect_timeout = socket_connect_timeout
        self.decode_responses = decode_responses
        self._pool: Optional[ConnectionPool] = None
        self._client: Optional[redis.Redis] = None
    
    async def initialize(self) -> None:
        """Initialize the Redis connection pool and client."""
        if self._client is not None:
            logger.warning("Redis client already initialized")
            return
        
        try:
            self._pool = ConnectionPool(
                host=self.host,
                port=self.port,
                db=self.db,
                password=self.password,
                max_connections=self.max_connections,
                socket_timeout=self.socket_timeout,
                socket_connect_timeout=self.socket_connect_timeout,
                decode_responses=self.decode_responses
            )
            
            self._client = redis.Redis(connection_pool=self._pool)
            
            # Test connection
            await self._client.ping()
            
            logger.info(
                f"Redis connection pool initialized: "
                f"host={self.host}, port={self.port}, db={self.db}, "
                f"max_connections={self.max_connections}"
            )
        except Exception as e:
            logger.error(f"Failed to initialize Redis connection pool: {e}")
            raise
    
    async def close(self) -> None:
        """Close the Redis connection pool."""
        if self._client is None:
            logger.warning("Redis client not initialized")
            return
        
        try:
            await self._client.close()
            if self._pool:
                await self._pool.disconnect()
            self._client = None
            self._pool = None
            logger.info("Redis connection pool closed")
        except Exception as e:
            logger.error(f"Error closing Redis connection pool: {e}")
            raise
    
    def _ensure_initialized(self) -> None:
        """Ensure the client is initialized."""
        if self._client is None:
            raise RuntimeError("Redis client not initialized. Call initialize() first.")
    
    async def set(
        self,
        key: str,
        value: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> None:
        """
        Set a key-value pair in Redis.
        
        Args:
            key: Redis key
            value: Dictionary value to store (will be JSON serialized)
            ttl: Time-to-live in seconds (optional)
        """
        self._ensure_initialized()
        
        try:
            serialized_value = json.dumps(value)
            if ttl:
                await self._client.setex(key, ttl, serialized_value)
            else:
                await self._client.set(key, serialized_value)
            logger.debug(f"Set key: {key} with TTL: {ttl}")
        except Exception as e:
            logger.error(f"Error setting key {key}: {e}")
            raise
    
    async def get(self, key: str) -> Optional[Dict[str, Any]]:
        """
        Get a value from Redis.
        
        Args:
            key: Redis key
        
        Returns:
            Dictionary value or None if key doesn't exist
        """
        self._ensure_initialized()
        
        try:
            value = await self._client.get(key)
            if value is None:
                return None
            
            # Decode if bytes
            if isinstance(value, bytes):
                value = value.decode('utf-8')
            
            return json.loads(value)
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON for key {key}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting key {key}: {e}")
            raise
    
    async def delete(self, key: str) -> bool:
        """
        Delete a key from Redis.
        
        Args:
            key: Redis key
        
        Returns:
            True if key was deleted, False if key didn't exist
        """
        self._ensure_initialized()
        
        try:
            result = await self._client.delete(key)
            logger.debug(f"Deleted key: {key}, result: {result}")
            return result > 0
        except Exception as e:
            logger.error(f"Error deleting key {key}: {e}")
            raise
    
    async def exists(self, key: str) -> bool:
        """
        Check if a key exists in Redis.
        
        Args:
            key: Redis key
        
        Returns:
            True if key exists, False otherwise
        """
        self._ensure_initialized()
        
        try:
            result = await self._client.exists(key)
            return result > 0
        except Exception as e:
            logger.error(f"Error checking existence of key {key}: {e}")
            raise
    
    async def expire(self, key: str, ttl: int) -> bool:
        """
        Set expiration time for a key.
        
        Args:
            key: Redis key
            ttl: Time-to-live in seconds
        
        Returns:
            True if expiration was set, False if key doesn't exist
        """
        self._ensure_initialized()
        
        try:
            result = await self._client.expire(key, ttl)
            logger.debug(f"Set expiration for key: {key}, TTL: {ttl}")
            return result
        except Exception as e:
            logger.error(f"Error setting expiration for key {key}: {e}")
            raise
    
    async def ttl(self, key: str) -> int:
        """
        Get remaining time-to-live for a key.
        
        Args:
            key: Redis key
        
        Returns:
            TTL in seconds, -1 if key exists but has no expiration, -2 if key doesn't exist
        """
        self._ensure_initialized()
        
        try:
            return await self._client.ttl(key)
        except Exception as e:
            logger.error(f"Error getting TTL for key {key}: {e}")
            raise
    
    async def keys(self, pattern: str = "*") -> list:
        """
        Get all keys matching a pattern.
        
        Args:
            pattern: Key pattern (default: "*" for all keys)
        
        Returns:
            List of matching keys
        """
        self._ensure_initialized()
        
        try:
            keys = await self._client.keys(pattern)
            # Decode bytes to strings if necessary
            if keys and isinstance(keys[0], bytes):
                keys = [k.decode('utf-8') for k in keys]
            return keys
        except Exception as e:
            logger.error(f"Error getting keys with pattern {pattern}: {e}")
            raise
    
    def is_initialized(self) -> bool:
        """Check if the Redis client is initialized."""
        return self._client is not None
    
    async def ping(self) -> bool:
        """
        Ping Redis to check connection.
        
        Returns:
            True if connection is alive
        """
        self._ensure_initialized()
        
        try:
            return await self._client.ping()
        except Exception as e:
            logger.error(f"Redis ping failed: {e}")
            return False
