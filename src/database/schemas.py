"""
Database schemas for PostgreSQL tables.

This module defines the SQL schemas for:
- Qualification data storage
- Conversation outcomes and analytics
"""

# Schema for qualification_data table
QUALIFICATION_DATA_SCHEMA = """
CREATE TABLE IF NOT EXISTS qualification_data (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    name VARCHAR(255),
    email VARCHAR(255),
    phone VARCHAR(50),
    education_level VARCHAR(50),
    target_degree VARCHAR(255),
    target_countries TEXT[],
    target_universities TEXT[],
    timeline VARCHAR(50),
    intended_start_date VARCHAR(100),
    budget_range VARCHAR(50),
    primary_concerns TEXT[],
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Indexes for common queries
    CONSTRAINT qualification_data_session_id_key UNIQUE (session_id)
);

CREATE INDEX IF NOT EXISTS idx_qualification_data_session_id 
    ON qualification_data(session_id);
CREATE INDEX IF NOT EXISTS idx_qualification_data_email 
    ON qualification_data(email);
CREATE INDEX IF NOT EXISTS idx_qualification_data_created_at 
    ON qualification_data(created_at);
"""

# Schema for conversation_outcomes table
CONVERSATION_OUTCOMES_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversation_outcomes (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) UNIQUE NOT NULL,
    outcome_type VARCHAR(50) NOT NULL,
    duration_seconds INTEGER NOT NULL,
    qualification_complete BOOLEAN NOT NULL DEFAULT FALSE,
    scheduled_call BOOLEAN NOT NULL DEFAULT FALSE,
    appointment_id VARCHAR(255),
    crm_lead_id VARCHAR(255),
    final_sentiment FLOAT DEFAULT 0.0,
    total_turns INTEGER DEFAULT 0,
    interruption_count INTEGER DEFAULT 0,
    objections_raised TEXT[],
    objections_resolved TEXT[],
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Foreign key to qualification_data
    CONSTRAINT fk_qualification_data 
        FOREIGN KEY (session_id) 
        REFERENCES qualification_data(session_id)
        ON DELETE CASCADE,
    
    -- Indexes for analytics queries
    CONSTRAINT conversation_outcomes_session_id_key UNIQUE (session_id)
);

CREATE INDEX IF NOT EXISTS idx_conversation_outcomes_session_id 
    ON conversation_outcomes(session_id);
CREATE INDEX IF NOT EXISTS idx_conversation_outcomes_outcome_type 
    ON conversation_outcomes(outcome_type);
CREATE INDEX IF NOT EXISTS idx_conversation_outcomes_created_at 
    ON conversation_outcomes(created_at);
CREATE INDEX IF NOT EXISTS idx_conversation_outcomes_scheduled_call 
    ON conversation_outcomes(scheduled_call);
"""

# Schema for conversation_metrics table (for analytics)
CONVERSATION_METRICS_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversation_metrics (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    metric_type VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    metadata JSONB,
    recorded_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Foreign key to qualification_data
    CONSTRAINT fk_qualification_data_metrics 
        FOREIGN KEY (session_id) 
        REFERENCES qualification_data(session_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_conversation_metrics_session_id 
    ON conversation_metrics(session_id);
CREATE INDEX IF NOT EXISTS idx_conversation_metrics_type 
    ON conversation_metrics(metric_type);
CREATE INDEX IF NOT EXISTS idx_conversation_metrics_recorded_at 
    ON conversation_metrics(recorded_at);
CREATE INDEX IF NOT EXISTS idx_conversation_metrics_metadata 
    ON conversation_metrics USING GIN (metadata);
"""

# Schema for pipeline_latency table (for performance monitoring)
PIPELINE_LATENCY_SCHEMA = """
CREATE TABLE IF NOT EXISTS pipeline_latency (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    stt_latency_ms FLOAT NOT NULL,
    llm_latency_ms FLOAT NOT NULL,
    tts_latency_ms FLOAT NOT NULL,
    end_to_end_latency_ms FLOAT NOT NULL,
    interruption_detection_ms FLOAT,
    interruption_stop_ms FLOAT,
    recorded_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Foreign key to qualification_data
    CONSTRAINT fk_qualification_data_latency 
        FOREIGN KEY (session_id) 
        REFERENCES qualification_data(session_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_pipeline_latency_session_id 
    ON pipeline_latency(session_id);
CREATE INDEX IF NOT EXISTS idx_pipeline_latency_recorded_at 
    ON pipeline_latency(recorded_at);
CREATE INDEX IF NOT EXISTS idx_pipeline_latency_end_to_end 
    ON pipeline_latency(end_to_end_latency_ms);
"""

# Schema for conversation_events table (for detailed analytics)
CONVERSATION_EVENTS_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversation_events (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    event_data JSONB NOT NULL,
    phase VARCHAR(50),
    sentiment_score FLOAT,
    occurred_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Foreign key to qualification_data
    CONSTRAINT fk_qualification_data_events 
        FOREIGN KEY (session_id) 
        REFERENCES qualification_data(session_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_conversation_events_session_id 
    ON conversation_events(session_id);
CREATE INDEX IF NOT EXISTS idx_conversation_events_type 
    ON conversation_events(event_type);
CREATE INDEX IF NOT EXISTS idx_conversation_events_occurred_at 
    ON conversation_events(occurred_at);
CREATE INDEX IF NOT EXISTS idx_conversation_events_phase 
    ON conversation_events(phase);
CREATE INDEX IF NOT EXISTS idx_conversation_events_data 
    ON conversation_events USING GIN (event_data);
"""

# Schema for error_logs table (for error tracking)
ERROR_LOGS_SCHEMA = """
CREATE TABLE IF NOT EXISTS error_logs (
    id SERIAL PRIMARY KEY,
    session_id VARCHAR(255),
    error_type VARCHAR(100) NOT NULL,
    error_message TEXT NOT NULL,
    error_context JSONB,
    stack_trace TEXT,
    occurred_at TIMESTAMP NOT NULL DEFAULT NOW(),
    
    -- Foreign key to qualification_data (nullable for system-level errors)
    CONSTRAINT fk_qualification_data_errors 
        FOREIGN KEY (session_id) 
        REFERENCES qualification_data(session_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_error_logs_session_id 
    ON error_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_error_logs_type 
    ON error_logs(error_type);
CREATE INDEX IF NOT EXISTS idx_error_logs_occurred_at 
    ON error_logs(occurred_at);
"""

# Combined schema creation script
ALL_SCHEMAS = [
    QUALIFICATION_DATA_SCHEMA,
    CONVERSATION_OUTCOMES_SCHEMA,
    CONVERSATION_METRICS_SCHEMA,
    PIPELINE_LATENCY_SCHEMA,
    CONVERSATION_EVENTS_SCHEMA,
    ERROR_LOGS_SCHEMA,
]

# Drop tables script (for testing/reset)
DROP_ALL_TABLES = """
DROP TABLE IF EXISTS error_logs CASCADE;
DROP TABLE IF EXISTS conversation_events CASCADE;
DROP TABLE IF EXISTS pipeline_latency CASCADE;
DROP TABLE IF EXISTS conversation_metrics CASCADE;
DROP TABLE IF EXISTS conversation_outcomes CASCADE;
DROP TABLE IF EXISTS qualification_data CASCADE;
"""
