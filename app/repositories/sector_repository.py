from app.db.supabase_client import supabase


class SectorRepository:

    @staticmethod
    def create_sector(sector_data: dict):
        response = supabase.table("sectors").insert(sector_data).execute()
        return response.data[0] if response.data else None

    @staticmethod
    def get_sectors():
        response = supabase.table("sectors").select("*").execute()
        return response.data

    @staticmethod
    def get_sectors_by_greenhouse(greenhouse_id: str):
        response = supabase.table("sectors").select("*").eq("greenhouse_id", greenhouse_id).execute()
        return response.data

    @staticmethod
    def delete_sector(sector_id: str):
        response = supabase.table("sectors").delete().eq("id", sector_id).execute()
        return response.data