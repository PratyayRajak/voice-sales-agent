"""
Database migration utilities for PostgreSQL.

This module provides functions to create, upgrade, and manage database schemas.
"""

import logging
from typing import Optional
from .postgres_manager import PostgresManager
from .schemas import ALL_SCHEMAS, DROP_ALL_TABLES

logger = logging.getLogger(__name__)


class DatabaseMigration:
    """Handles database migrations and schema management."""
    
    def __init__(self, postgres_manager: PostgresManager):
        """
        Initialize database migration handler.
        
        Args:
            postgres_manager: PostgreSQL connection manager
        """
        self.postgres_manager = postgres_manager
    
    async def create_all_tables(self) -> None:
        """
        Create all database tables if they don't exist.
        
        This is idempotent - it can be run multiple times safely.
        """
        logger.info("Starting database schema creation...")
        
        try:
            for i, schema in enumerate(ALL_SCHEMAS, 1):
                logger.info(f"Executing schema {i}/{len(ALL_SCHEMAS)}...")
                await self.postgres_manager.execute(schema)
            
            logger.info("All database schemas created successfully")
        except Exception as e:
            logger.error(f"Error creating database schemas: {e}")
            raise
    
    async def drop_all_tables(self) -> None:
        """
        Drop all database tables.
        
        WARNING: This will delete all data! Use only for testing or reset.
        """
        logger.warning("Dropping all database tables...")
        
        try:
            await self.postgres_manager.execute(DROP_ALL_TABLES)
            logger.info("All database tables dropped successfully")
        except Exception as e:
            logger.error(f"Error dropping database tables: {e}")
            raise
    
    async def reset_database(self) -> None:
        """
        Drop and recreate all database tables.
        
        WARNING: This will delete all data! Use only for testing or reset.
        """
        logger.warning("Resetting database...")
        await self.drop_all_tables()
        await self.create_all_tables()
        logger.info("Database reset complete")
    
    async def check_table_exists(self, table_name: str) -> bool:
        """
        Check if a table exists in the database.
        
        Args:
            table_name: Name of the table to check
            
        Returns:
            True if table exists, False otherwise
        """
        query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = $1
            );
        """
        result = await self.postgres_manager.fetchval(query, table_name)
        return result
    
    async def get_table_info(self, table_name: str) -> list:
        """
        Get column information for a table.
        
        Args:
            table_name: Name of the table
            
        Returns:
            List of column information dictionaries
        """
        query = """
            SELECT 
                column_name,
                data_type,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = $1
            ORDER BY ordinal_position;
        """
        return await self.postgres_manager.fetch(query, table_name)
    
    async def verify_schema(self) -> dict:
        """
        Verify that all required tables exist.
        
        Returns:
            Dictionary with table names as keys and existence status as values
        """
        required_tables = [
            'qualification_data',
            'conversation_outcomes',
            'conversation_metrics',
            'pipeline_latency',
            'conversation_events',
            'error_logs'
        ]
        
        status = {}
        for table in required_tables:
            exists = await self.check_table_exists(table)
            status[table] = exists
            logger.info(f"Table '{table}': {'EXISTS' if exists else 'MISSING'}")
        
        return status
    
    async def initialize_database(self) -> None:
        """
        Initialize the database by creating all tables if they don't exist.
        
        This is the main entry point for database setup.
        """
        logger.info("Initializing database...")
        
        # Check current schema status
        status = await self.verify_schema()
        
        # If any tables are missing, create all tables
        if not all(status.values()):
            logger.info("Some tables are missing. Creating all tables...")
            await self.create_all_tables()
        else:
            logger.info("All required tables already exist")
        
        # Verify again
        status = await self.verify_schema()
        if all(status.values()):
            logger.info("Database initialization complete")
        else:
            missing_tables = [table for table, exists in status.items() if not exists]
            raise RuntimeError(f"Database initialization failed. Missing tables: {missing_tables}")


async def run_migrations(postgres_manager: PostgresManager, reset: bool = False) -> None:
    """
    Run database migrations.
    
    Args:
        postgres_manager: PostgreSQL connection manager
        reset: If True, drop and recreate all tables (WARNING: deletes all data)
    """
    migration = DatabaseMigration(postgres_manager)
    
    if reset:
        logger.warning("Reset flag is set. This will delete all data!")
        await migration.reset_database()
    else:
        await migration.initialize_database()


async def verify_database(postgres_manager: PostgresManager) -> bool:
    """
    Verify that the database schema is properly set up.
    
    Args:
        postgres_manager: PostgreSQL connection manager
        
    Returns:
        True if all tables exist, False otherwise
    """
    migration = DatabaseMigration(postgres_manager)
    status = await migration.verify_schema()
    return all(status.values())
