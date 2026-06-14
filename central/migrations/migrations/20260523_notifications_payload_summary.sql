-- Ensure notifications table has inbox fields used by frontend

BEGIN;

-- Add read_at if missing (safe, idempotent)
ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS read_at timestamptz;

-- Ensure created_at exists
ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT now();

COMMIT;
