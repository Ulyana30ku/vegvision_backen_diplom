-- Migration: add pipeline columns and model inference + notifications tables

BEGIN;

-- Add pipeline columns to job_queue
ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS pipeline_stage text;

ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS pipeline_status text;

ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS notification_sent_at timestamptz;

ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS heavy_detection_status text;

ALTER TABLE IF EXISTS job_queue
  ADD COLUMN IF NOT EXISTS final_decision text;

-- Index on pipeline_status for quick queries
CREATE INDEX IF NOT EXISTS job_queue_pipeline_status_idx
  ON job_queue (pipeline_status);

-- Create model_inference_results table
CREATE TABLE IF NOT EXISTS model_inference_results (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id uuid NOT NULL,
  event_id uuid,
  model_name text NOT NULL,
  model_type text NOT NULL,
  status text NOT NULL,
  started_at timestamptz,
  finished_at timestamptz,
  latency_ms integer,
  response_payload jsonb,
  error_message text,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS model_inference_job_idx ON model_inference_results (job_id);
CREATE INDEX IF NOT EXISTS model_inference_name_idx ON model_inference_results (model_name);
CREATE INDEX IF NOT EXISTS model_inference_status_idx ON model_inference_results (status);

-- Create user_notifications table
CREATE TABLE IF NOT EXISTS user_notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  job_id uuid,
  event_id uuid,
  notification_type text NOT NULL,
  status text NOT NULL,
  payload jsonb,
  sent_at timestamptz,
  created_at timestamptz DEFAULT now()
);

CREATE INDEX IF NOT EXISTS user_notifications_job_idx ON user_notifications (job_id);
CREATE INDEX IF NOT EXISTS user_notifications_status_idx ON user_notifications (status);

COMMIT;
