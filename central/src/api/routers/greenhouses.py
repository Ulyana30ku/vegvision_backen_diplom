from fastapi import APIRouter, HTTPException

from src.schemas.greenhouse import GreenhouseCreate, GreenhouseResponse
from src.services.greenhouse_service import GreenhouseService

router = APIRouter(prefix="/greenhouses", tags=["Greenhouses"])
service = GreenhouseService()


@router.post("/", response_model=GreenhouseResponse)
def create_greenhouse(greenhouse: GreenhouseCreate):
    try:
        return service.create_greenhouse(greenhouse)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/", response_model=list[GreenhouseResponse])
def get_greenhouses():
    return service.get_greenhouses()