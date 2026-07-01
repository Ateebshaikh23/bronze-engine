-- ==========================================================
-- NZ SPORTS BRONZE ENGINE
-- Metadata Tables
-- ==========================================================

CREATE SCHEMA IF NOT EXISTS bronze;

------------------------------------------------------------
-- Schema Registry
------------------------------------------------------------

CREATE TABLE IF NOT EXISTS bronze.schema_registry
(
    schema_id       BIGSERIAL PRIMARY KEY,

    schema_hash     VARCHAR(64) UNIQUE NOT NULL,

    dataset         TEXT NOT NULL,

    bronze_table    TEXT NOT NULL,

    column_count    INTEGER NOT NULL,

    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

------------------------------------------------------------
-- File Catalog
------------------------------------------------------------

CREATE TABLE IF NOT EXISTS bronze.file_catalog
(
    file_id BIGSERIAL PRIMARY KEY,

    checksum VARCHAR(64) UNIQUE NOT NULL,

    filename TEXT NOT NULL,

    source_path TEXT NOT NULL,

    dataset TEXT NOT NULL,

    extension TEXT,

    file_size BIGINT,

    schema_hash VARCHAR(64),

    bronze_table TEXT,

    rows_loaded INTEGER DEFAULT 0,

    status VARCHAR(20),

    pipeline_version VARCHAR(20),

    error_message TEXT,

    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

------------------------------------------------------------
-- Indexes
------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_schema_hash
ON bronze.schema_registry(schema_hash);

CREATE INDEX IF NOT EXISTS idx_bronze_table
ON bronze.schema_registry(bronze_table);

CREATE INDEX IF NOT EXISTS idx_checksum
ON bronze.file_catalog(checksum);

CREATE INDEX IF NOT EXISTS idx_status
ON bronze.file_catalog(status);

CREATE INDEX IF NOT EXISTS idx_dataset
ON bronze.file_catalog(dataset);