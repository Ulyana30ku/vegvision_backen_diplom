import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
    def __init__(self) -> None:
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        self.postgres_dsn = os.getenv("POSTGRES_DSN")
        self.jwt_secret = os.getenv("JWT_SECRET")
        self.jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
        self.ml_service_url = os.getenv("ML_SERVICE_URL", "http://localhost:8001")
        self.heavy_detector_url = os.getenv("HEAVY_DETECTOR_URL", "http://localhost:8100")
        self.unet_segmentation_1_url = os.getenv("UNET_SEGMENTATION_1_URL", "http://localhost:8200")
        self.unet_segmentation_2_url = os.getenv("UNET_SEGMENTATION_2_URL", "http://localhost:8201")
        self.vit_classifier_url = os.getenv("VIT_CLASSIFIER_URL", "http://localhost:8300")

        self.notification_provider = os.getenv("NOTIFICATION_PROVIDER", "stub")

        self.model_timeout_seconds = int(os.getenv("MODEL_TIMEOUT_SECONDS", "10"))
        self.model_max_retries = int(os.getenv("MODEL_MAX_RETRIES", "3"))
        self.circuit_breaker_failures = int(os.getenv("CB_FAILURES", "5"))
        self.circuit_breaker_reset_seconds = int(os.getenv("CB_RESET_SECONDS", "60"))


settings = Settings()
