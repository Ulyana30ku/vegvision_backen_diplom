from app.db.supabase_client import supabase
from app.schemas.greenhouse import GreenhouseCreate


class GreenhouseRepository:
    def create(self, greenhouse: GreenhouseCreate):
        response = supabase.table("greenhouses").insert(greenhouse.model_dump()).execute()
        return response.data[0]

    def list_all(self):
        response = supabase.table("greenhouses").select("*").execute()
        return response.data
