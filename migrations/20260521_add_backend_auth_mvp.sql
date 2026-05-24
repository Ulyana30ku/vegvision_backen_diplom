-- Minimal backend-only auth MVP

BEGIN;

-- Users
CREATE TABLE IF NOT EXISTS users (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email text NOT NULL,
  password_hash text,
  role text NOT NULL DEFAULT 'user',
  phone text,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS password_hash text;

ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS role text NOT NULL DEFAULT 'user';

ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS phone text;

ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS is_active boolean NOT NULL DEFAULT true;

ALTER TABLE IF EXISTS users
  ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT now();

CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique_idx
  ON users (email);

-- Notifications: keep legacy fields for worker compatibility, add minimal inbox fields.
CREATE TABLE IF NOT EXISTS notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid,
  title text,
  body text,
  read_at timestamptz,
  event_id uuid,
  job_id uuid,
  notification_type text,
  status text,
  payload jsonb,
  sent_at timestamptz,
  delivery_error text,
  created_at timestamptz NOT NULL DEFAULT now()
);

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS user_id uuid;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS title text;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS body text;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS read_at timestamptz;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS event_id uuid;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS job_id uuid;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS notification_type text;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS status text;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS payload jsonb;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS sent_at timestamptz;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS delivery_error text;

ALTER TABLE IF EXISTS notifications
  ADD COLUMN IF NOT EXISTS created_at timestamptz NOT NULL DEFAULT now();

CREATE INDEX IF NOT EXISTS notifications_user_created_idx
  ON notifications (user_id, created_at DESC);

COMMIT;