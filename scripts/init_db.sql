-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- For fuzzy text search

-- Create indexes after initial migration
-- These will be added by Django migrations but shown here for reference

-- Stock prices partitioning setup
-- This would be done via a management command in production, but here is the SQL for reference

CREATE TABLE IF NOT EXISTS stock_prices_template (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_id UUID NOT NULL,
    price NUMERIC(18, 6) NOT NULL,
    volume BIGINT DEFAULT 0,
    source VARCHAR(20) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create monthly partitions (example for 2024)
-- In production, use a management command to create these dynamically

-- Function to automatically create partitions
CREATE OR REPLACE FUNCTION create_monthly_partition()
RETURNS TRIGGER AS $$
DECLARE
    partition_date TEXT;
    partition_name TEXT;
    start_date TEXT;
    end_date TEXT;
BEGIN
    partition_date := TO_CHAR(NEW.timestamp, 'YYYY_MM');
    partition_name := 'stock_prices_' || partition_date;
    start_date := TO_CHAR(DATE_TRUNC('month', NEW.timestamp), 'YYYY-MM-DD');
    end_date := TO_CHAR(DATE_TRUNC('month', NEW.timestamp) + INTERVAL '1 month', 'YYYY-MM-DD');
    
    -- Check if partition exists, create if not
    IF NOT EXISTS (
        SELECT 1 FROM pg_class WHERE relname = partition_name
    ) THEN
        EXECUTE format(
            'CREATE TABLE IF NOT EXISTS %I PARTITION OF stock_prices FOR VALUES FROM (%L) TO (%L)',
            partition_name, start_date, end_date
        );
        
        -- Create indexes on the partition
        EXECUTE format(
            'CREATE INDEX IF NOT EXISTS %I ON %I (stock_id, timestamp DESC)',
            partition_name || '_stock_time_idx', partition_name
        );
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;