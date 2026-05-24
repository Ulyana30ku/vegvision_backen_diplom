from uuid import UUID

from fastapi import APIRouter, HTTPException

from app.schemas.analysis_result import AnalysisResultCreate, AnalysisResultUpdate, AnalysisResultRead
from app.services.analysis_result_service import AnalysisResultService

router = APIRouter(prefix="/analysis-results", tags=["Analysis Results"])
service = AnalysisResultService()


@router.post("/", response_model=AnalysisResultRead)
def create_analysis_result(result: AnalysisResultCreate):
    try:
        return service.create(result)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[AnalysisResultRead])
def get_analysis_results(limit: int = 100, offset: int = 0):
    try:
        return service.get_all(limit, offset)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{id}", response_model=AnalysisResultRead)
def get_analysis_result(id: UUID):
    try:
        result = service.get_by_id(id)
        if not result:
            raise HTTPException(status_code=404, detail="Analysis result not found")
        return result
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/event/{event_id}", response_model=AnalysisResultRead)
def get_analysis_result_by_event(event_id: UUID):
    try:
        result = service.get_by_event_id(event_id)
        if not result:
            raise HTTPException(status_code=404, detail="Analysis result for event not found")
        return result
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.put("/{id}", response_model=AnalysisResultRead)
def update_analysis_result(id: UUID, data: AnalysisResultUpdate):
    try:
        result = service.update(id, data)
        if not result:
            raise HTTPException(status_code=404, detail="Analysis result not found")
        return result
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))
