from fastapi import FastAPI
from fastapi.responses import JSONResponse
import logging

from src.core.logging_config import configure_logging
from src.db.supabase_client import supabase
try:
    from src.db.pg_client import get_connection
except Exception:
    get_connection = None

from src.api.routers import (
    analysis_results_router,
    admin_router,
    auth_router,
    cameras_router,
    greenhouses_router,
    image_assets_router,
    ml_results_router,
    monitoring_events_router,
    notifications_router,
    sectors_router,
    users_router,
)
from src.api.routers.streams import router as streams_router
from src.services.stream_service import StreamService
from src.api.routers.edge_ingest import router as edge_ingest_router, router_v1 as edge_ingest_router_v1
from src.api.routers.cleanup import router as cleanup_router

app = FastAPI(title="VegVision API")

configure_logging()
logger = logging.getLogger(__name__)


app.include_router(greenhouses_router)
app.include_router(sectors_router)
app.include_router(cameras_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(monitoring_events_router)
app.include_router(analysis_results_router)
app.include_router(ml_results_router)
app.include_router(image_assets_router)
app.include_router(users_router)
app.include_router(notifications_router)
app.include_router(streams_router)
app.include_router(edge_ingest_router)
app.include_router(edge_ingest_router_v1)
app.include_router(cleanup_router)


@app.get("/health")
def health():
    return JSONResponse({"status": "ok"})


@app.get("/ready")
def ready():
    checks = {"api": "ok"}
    try:
        supabase.table("job_queue").select("id").limit(1).execute()
        checks["supabase"] = "ok"
    except Exception as e:
        checks["supabase"] = f"error: {e}"

    if get_connection is not None:
        try:
            conn = get_connection()
            conn.close()
            checks["postgres"] = "ok"
        except Exception as e:
            checks["postgres"] = f"error: {e}"
    else:
        checks["postgres"] = "skipped"

    status = 200 if all(v == "ok" or v == "skipped" for v in checks.values()) else 503
    return JSONResponse(checks, status_code=status)


@app.on_event("shutdown")
def shutdown_background_workers() -> None:
    StreamService.stop_all()

