BEGIN;

CREATE INDEX IF NOT EXISTS idx_job_queue_status_created
  ON job_queue (status, created_at);

CREATE INDEX IF NOT EXISTS idx_monitoring_events_created
  ON monitoring_events (created_at);

CREATE INDEX IF NOT EXISTS idx_image_assets_event
  ON image_assets (event_id);

CREATE INDEX IF NOT EXISTS idx_analysis_results_source_job
  ON analysis_results (source_job_id);

CREATE INDEX IF NOT EXISTS idx_ml_results_source_job
  ON ml_results (source_job_id);

CREATE INDEX IF NOT EXISTS idx_notifications_created
  ON notifications (created_at);

CREATE INDEX IF NOT EXISTS idx_model_inference_created
  ON model_inference_results (created_at);

CREATE INDEX IF NOT EXISTS idx_dead_letter_created
  ON dead_letter_jobs (created_at);

COMMIT;
