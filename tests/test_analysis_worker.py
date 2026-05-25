import uuid
from datetime import datetime
from unittest.mock import Mock

import pytest

from app.workers.analysis_worker import AnalysisWorker
from app.integrations.ml_client import MLServiceError
from app.schemas.job import JobRead


def make_job(attempts=0):
    return JobRead(
        id=uuid.uuid4(),
        event_id=uuid.uuid4(),
        storage_path="raw/x.jpg",
        idempotency_key=None,
        payload={},
        status="pending",
        attempts=attempts,
        next_run_at=None,
        locked_at=None,
        locked_by=None,
        created_at=datetime.utcnow(),
    )


def test_worker_retry_and_backoff(monkeypatch):
    worker = AnalysisWorker(ml_service_url="http://localhost:8001", poll_interval=0.01, max_attempts=2)


    job = make_job(attempts=0)

    # Mock job_service
    job_service = Mock()
    job_service.fetch_and_lock_pending.return_value = [job]
    job_service.update = Mock()
    job_service.move_to_dead_letter = Mock()


    calls = {"n": 0}

    def analyze_fail_once(storage_path, event_id):
        if calls["n"] == 0:
            calls["n"] += 1
            raise MLServiceError("timeout")
        return {"final_diagnosis": "ok", "confidence": 0.9, "model_name": "m"}

    worker.job_service = job_service
    worker.ml_client.analyze_image = analyze_fail_once


    worker._process_job(job)


    assert job_service.update.call_count >= 1


    worker._process_job(job)


    completed_calls = [c for c in job_service.update.call_args_list if any('completed' in str(a) for a in c[0][1].values())]
    assert completed_calls


def test_worker_dead_letter_on_max_attempts(monkeypatch):
    worker = AnalysisWorker(ml_service_url="http://localhost:8001", poll_interval=0.01, max_attempts=1)
    job = make_job(attempts=0)

    job_service = Mock()
    job_service.fetch_and_lock_pending.return_value = [job]
    job_service.update = Mock()
    job_service.move_to_dead_letter = Mock()

    def always_fail(storage_path, event_id):
        raise MLServiceError("fatal")

    worker.job_service = job_service
    worker.ml_client.analyze_image = always_fail

    worker._process_job(job)

    assert job_service.move_to_dead_letter.called


def test_duplicate_safe_result_creation(monkeypatch):
    worker = AnalysisWorker(ml_service_url="http://localhost:8001")
    job = make_job()


    payload = {"final_diagnosis": "ok", "confidence": 0.8, "model_name": "m", "model_outputs": {}}
    worker.ml_client.analyze_image = Mock(return_value=payload)


    analysis_service = Mock()
    existing_analysis = Mock()
    existing_analysis.id = uuid.uuid4()
    analysis_service.create = Mock(return_value=existing_analysis)

    ml_service = Mock()
    ml_service.create = Mock(return_value=Mock(id=uuid.uuid4()))

    job_service = Mock()
    job_service.update = Mock()

    worker.analysis_service = analysis_service
    worker.ml_result_service = ml_service
    worker.job_service = job_service

    worker._process_job(job)


    assert analysis_service.create.called
    assert ml_service.create.called
