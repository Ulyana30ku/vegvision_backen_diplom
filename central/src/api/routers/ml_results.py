from uuid import UUID

from fastapi import APIRouter, HTTPException

from src.schemas.ml_result import MLResultCreate, MLResultRead
from src.services.ml_result_service import MLResultService

router = APIRouter(prefix="/ml-results", tags=["ML Results"])
service = MLResultService()


@router.post("/", response_model=MLResultRead)
def create_ml_result(result: MLResultCreate):
    try:
        return service.create(result)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[MLResultRead])
def get_ml_results(limit: int = 100, offset: int = 0):
    try:
        return service.get_all(limit, offset)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{id}", response_model=MLResultRead)
def get_ml_result(id: UUID):
    try:
        result = service.get_by_id(id)
        if not result:
            raise HTTPException(status_code=404, detail="ML result not found")
        return result
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/analysis/{analysis_result_id}", response_model=list[MLResultRead])
def get_ml_results_by_analysis(analysis_result_id: UUID):
    try:
        results = service.get_by_analysis_result_id(analysis_result_id)
        if not results:
            raise HTTPException(status_code=404, detail="ML results for analysis not found")
        return results
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))
