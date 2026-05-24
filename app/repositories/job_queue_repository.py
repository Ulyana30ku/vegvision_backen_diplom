from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.db.supabase_client import supabase
from app.schemas.job import JobCreate, JobRead
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)

try:
    from app.db.pg_client import get_connection
except Exception:
    get_connection = None


class JobQueueRepository:
    TABLE = "job_queue"

    def create(self, job: JobCreate) -> JobRead:
        payload = job if isinstance(job, dict) else job.model_dump(mode="json")
        try:
            response = supabase.table(self.TABLE).insert(payload).execute()
            if response.data:
                logger.info("job_repo.create: inserted job with idempotency_key=%s", payload.get("idempotency_key"))
                return JobRead(**response.data[0])
        except Exception:
            from app.db.pg_client import insert_row

            inserted = insert_row(self.TABLE, payload, json_columns={"payload"})
            logger.info("job_repo.create: inserted job via postgres with idempotency_key=%s", payload.get("idempotency_key"))
            return JobRead(**inserted)
        return None

    def get_by_idempotency_key(self, key: str) -> Optional[JobRead]:
        if not key:
            return None
        response = supabase.table(self.TABLE).select("*").eq("idempotency_key", key).execute()
        return JobRead(**response.data[0]) if response.data else None

    def move_to_dead_letter(self, job_id: UUID, last_error: str):
        # Fetch job
        response = supabase.table(self.TABLE).select("*").eq("id", str(job_id)).execute()
        if not response.data:
            return None
        job = response.data[0]

        dead = {
            "original_job_id": job.get("id"),
            "idempotency_key": job.get("idempotency_key"),
            "payload": job.get("payload"),
            "last_error": last_error,
            "attempts": job.get("attempts", 0),
        }
        supabase.table("dead_letter_jobs").insert(dead).execute()
        supabase.table(self.TABLE).delete().eq("id", str(job_id)).execute()
        logger.warning("job_repo.move_to_dead_letter: job_id=%s error=%s", job_id, last_error)
        return True

    def get_pending(self, limit: int = 50) -> List[JobRead]:
        # Simple helper to fetch pending jobs; real worker should use SELECT FOR UPDATE SKIP LOCKED
        response = supabase.table(self.TABLE).select("*").eq("status", "pending").limit(limit).execute()
        return [JobRead(**item) for item in response.data] if response.data else []

    def count_pending(self) -> int:
        try:
            response = supabase.table(self.TABLE).select("*", count="exact").eq("status", "pending").execute()
            return int(response.count) if hasattr(response, "count") and response.count is not None else (len(response.data) if response.data else 0)
        except Exception:
            # fallback
            response = supabase.table(self.TABLE).select("*").eq("status", "pending").execute()
            return len(response.data) if response.data else 0

    def get_by_id(self, id: UUID) -> Optional[JobRead]:
        """Get job by ID."""
        response = supabase.table(self.TABLE).select("*").eq("id", str(id)).execute()
        return JobRead(**response.data[0]) if response.data else None

    def update(self, id: UUID, data: dict) -> Optional[JobRead]:
        """Update job fields (pipeline_stage, pipeline_status, final_decision, last_error, etc.)."""
        # Add updated_at timestamp (don't override if already set)
        data = data.copy()
        if "updated_at" not in data:
            data["updated_at"] = datetime.utcnow().isoformat()
        response = supabase.table(self.TABLE).update(data).eq("id", str(id)).execute()
        if response.data:
            logger.info("job_repo.updated: job_id=%s fields=%s", id, list(data.keys()))
            return JobRead(**response.data[0])
        return None

    def fetch_and_lock_pending(self, limit: int = 10, worker_id: str = "worker") -> List[JobRead]:
        """Atomically select pending jobs and mark them processing using SELECT FOR UPDATE SKIP LOCKED.
        Falls back to non-transactional select if no PG connection is configured.
        """
        if get_connection is None:
            # fallback to simple select
            return self.get_pending(limit)

        sql = (
            "WITH cte AS ("
            " SELECT id FROM job_queue"
            " WHERE status = 'pending' AND (next_run_at IS NULL OR next_run_at <= now())"
            " ORDER BY next_run_at NULLS FIRST, created_at"
            " FOR UPDATE SKIP LOCKED"
            " LIMIT %s"
            " )"
            " UPDATE job_queue SET status = 'processing', locked_at = now(), locked_by = %s"
            " WHERE id IN (SELECT id FROM cte)"
            " RETURNING *;"
        )

        conn = get_connection()
        try:
            with conn.transaction():
                with conn.cursor() as cur:
                    cur.execute(sql, (limit, worker_id))
                    rows = cur.fetchall()
                    cols = [desc.name for desc in cur.description]
                    result = []
                    for row in rows:
                        item = {cols[i]: row[i] for i in range(len(cols))}
                        result.append(JobRead(**item))
                    return result
        finally:
            conn.close()
