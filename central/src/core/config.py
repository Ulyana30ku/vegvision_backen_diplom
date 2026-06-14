import os

from dotenv import load_dotenv


load_dotenv()


def _env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default
    value = value.strip()
    return value if value else default


class Settings:
    def __init__(self) -> None:
        self.supabase_url = _env("SUPABASE_URL")
        self.supabase_key = _env("SUPABASE_KEY")
        self.postgres_dsn = _env("POSTGRES_DSN")
        self.jwt_secret = _env("JWT_SECRET")
        self.jwt_algorithm = _env("JWT_ALGORITHM", "HS256")
        self.jwt_expire_minutes = int(_env("JWT_EXPIRE_MINUTES", "60"))
        self.ml_service_url = _env("ML_SERVICE_URL", "http://158.160.178.153:8001")
        self.heavy_detector_url = _env("HEAVY_DETECTOR_URL", "http://158.160.178.153:8100")
        self.unet_segmentation_1_url = _env("UNET_SEGMENTATION_1_URL", "http://158.160.178.153:8200")
        self.unet_segmentation_2_url = _env("UNET_SEGMENTATION_2_URL", "http://158.160.178.153:8201")
        self.vit_classifier_url = _env("VIT_CLASSIFIER_URL", "http://158.160.178.153:8300")
        self.classifier_container_url = _env("CLASSIFIER_CONTAINER_URL", "http://158.160.178.153:8300")

        self.notification_provider = _env("NOTIFICATION_PROVIDER", "stub")

        self.model_timeout_seconds = int(_env("MODEL_TIMEOUT_SECONDS", "10"))
        self.model_max_retries = int(_env("MODEL_MAX_RETRIES", "3"))
        self.circuit_breaker_failures = int(_env("CB_FAILURES", "5"))
        self.circuit_breaker_reset_seconds = int(_env("CB_RESET_SECONDS", "60"))

        self.skip_heavy_detector = _env("SKIP_HEAVY_DETECTOR", "false").lower() == "true"
        self.use_combined_ml2_pipeline = _env("USE_COMBINED_ML2_PIPELINE", "false").lower() == "true"


settings = Settings()
