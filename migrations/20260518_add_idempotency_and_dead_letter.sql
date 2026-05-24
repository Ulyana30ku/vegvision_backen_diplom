-- Migration: add idempotency_key to job_queue, add source_job_id to analysis_results and ml_results,
-- create unique indexes for idempotency/source_job to prevent duplicates, and create dead_letter_jobs table.

BEGIN;

-- Add idempotency_key to job_queue
ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS idempotency_key text;

-- Unique index on idempotency_key when not null
CREATE UNIQUE INDEX IF NOT EXISTS job_queue_idempotency_key_idx
  ON job_queue (idempotency_key)
  WHERE idempotency_key IS NOT NULL;

-- Add locked columns for SKIP LOCKED workflow
ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS locked_at timestamptz;

ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS locked_by text;

-- Index to speed up pending job selection
CREATE INDEX IF NOT EXISTS job_queue_status_next_run_idx
  ON job_queue (status, next_run_at);

-- Add source_job_id to analysis_results
ALTER TABLE IF EXISTS analysis_results
  ADD COLUMN IF NOT EXISTS source_job_id uuid;

CREATE UNIQUE INDEX IF NOT EXISTS analysis_results_source_job_id_idx
  ON analysis_results (source_job_id)
  WHERE source_job_id IS NOT NULL;

-- Add source_job_id to ml_results and unique constraint per (source_job_id, model_name)
ALTER TABLE IF EXISTS ml_results
  ADD COLUMN IF NOT EXISTS source_job_id uuid;

CREATE UNIQUE INDEX IF NOT EXISTS ml_results_source_job_model_idx
  ON ml_results (source_job_id, model_name)
  WHERE source_job_id IS NOT NULL;

-- Create dead_letter_jobs table
CREATE TABLE IF NOT EXISTS dead_letter_jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  original_job_id uuid,
  idempotency_key text,
  payload jsonb,
  last_error text,
  attempts int DEFAULT 0,
  created_at timestamptz DEFAULT now(),
  failed_at timestamptz DEFAULT now()
);

COMMIT;
