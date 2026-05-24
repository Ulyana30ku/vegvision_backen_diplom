from supabase import Client, create_client

from app.core.config import settings


if not settings.supabase_url or not settings.supabase_key:
    raise ValueError("SUPABASE_URL and SUPABASE_KEY must be set in environment")


supabase: Client = create_client(settings.supabase_url, settings.supabase_key)
