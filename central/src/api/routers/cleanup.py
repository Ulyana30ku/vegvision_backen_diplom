from fastapi import APIRouter, Query
from datetime import datetime, timedelta
from src.db.pg_client import fetch_one, fetch_all, execute
from src.db.supabase_client import supabase
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/internal", tags=["Internal"])


@router.get("/health/db-size")
def db_size():
    try:
        row = fetch_one(
            "SELECT pg_size_pretty(pg_database_size(current_database())) AS size, "
            "pg_database_size(current_database()) AS bytes"
        )
        size_bytes = row["bytes"] if row else 0
        threshold = 400 * 1024 * 1024
        status = "ok"
        if size_bytes > threshold:
            status = "warning"
            logger.warning("db.size.warning: %s > 400 MB", row["size"])
        return {
            "status": status,
            "size": row["size"],
            "bytes": size_bytes,
            "threshold": "400 MB",
        }
    except Exception as e:
        logger.error("db.size.check_failed: %s", e)
        return {"status": "error", "error": str(e)}


@router.post("/cleanup/job-queue")
def cleanup_job_queue(days_to_keep: int = Query(2, ge=1, le=30)):
    cutoff = datetime.utcnow() - timedelta(days=days_to_keep)
    terminal_statuses = ("completed", "failed", "rejected_or_no_issue")

    jobs_deleted = fetch_all(
        """DELETE FROM job_queue
           WHERE status = ANY(%s)
             AND created_at < %s
           RETURNING id, event_id""",
        (terminal_statuses, cutoff.isoformat()),
    )

    analysis_deleted = fetch_all(
        """DELETE FROM analysis_results
           WHERE source_job_id IS NOT NULL
             AND source_job_id NOT IN (SELECT id FROM job_queue)
           RETURNING id""",
        (),
    )

    ml_deleted = fetch_all(
        """DELETE FROM ml_results
           WHERE source_job_id IS NOT NULL
             AND source_job_id NOT IN (SELECT id FROM job_queue)
           RETURNING id""",
        (),
    )

    events_deleted = fetch_all(
        """DELETE FROM monitoring_events
           WHERE created_at < %s
             AND id NOT IN (
                 SELECT DISTINCT COALESCE(event_id, '00000000-0000-0000-0000-000000000000')
                 FROM job_queue
                 WHERE status IN ('pending', 'processing')
             )
           RETURNING id""",
        (cutoff.isoformat(),),
    )

    assets_deleted = fetch_all(
        """DELETE FROM image_assets
           WHERE event_id NOT IN (SELECT id FROM monitoring_events)
           RETURNING id""",
        (),
    )

    result = {
        "deleted_jobs": len(jobs_deleted),
        "deleted_analysis_results": len(analysis_deleted),
        "deleted_ml_results": len(ml_deleted),
        "deleted_events": len(events_deleted),
        "deleted_assets": len(assets_deleted),
    }
    logger.info("cleanup.job_queue: %s", result)
    return result


@router.post("/cleanup/images")
def cleanup_images(days_to_keep: int = Query(2, ge=1, le=30)):
    cutoff = datetime.utcnow() - timedelta(days=days_to_keep)

    by_age = fetch_all(
        """DELETE FROM image_assets
           WHERE created_at < %s
           RETURNING id""",
        (cutoff.isoformat(),),
    )

    orphaned = fetch_all(
        """DELETE FROM image_assets
           WHERE event_id NOT IN (SELECT id FROM monitoring_events)
           RETURNING id""",
        (),
    )

    result = {
        "deleted_by_age": len(by_age),
        "deleted_orphaned": len(orphaned),
        "total": len(by_age) + len(orphaned),
    }
    logger.info("cleanup.images: %s", result)
    return result


@router.post("/cleanup")
def cleanup_old_records(
    days_ml: int = Query(3, ge=1, le=30),
    days_notif: int = Query(7, ge=1, le=90),
):
    deleted = {}

    for table, date_col, days in [
        ("model_inference_results", "created_at", days_ml),
        ("notifications", "created_at", days_notif),
        ("dead_letter_jobs", "created_at", days_notif),
    ]:
        cutoff = datetime.utcnow() - timedelta(days=days)
        try:
            rows = fetch_all(
                f"""DELETE FROM {table} WHERE {date_col} < %s RETURNING id""",
                (cutoff.isoformat(),),
            )
            deleted[table] = len(rows)
            logger.info("cleanup.deleted: table=%s count=%s", table, deleted[table])
        except Exception as e:
            logger.error("cleanup.failed: table=%s error=%s", table, e)
            deleted[table] = 0

    return {"deleted": deleted}
