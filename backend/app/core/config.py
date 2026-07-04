from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, RedisDsn, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    @property
    def json_logs(self) -> bool:
        return self.environment == "production"

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_allowed_origins(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip().strip('"').strip("'")
            if not stripped:
                return []
            if stripped.startswith("["):
                import json

                try:
                    return json.loads(stripped)
                except json.JSONDecodeError:
                    inner = stripped.strip("[]")
                    return [
                        part.strip().strip('"')
                        for part in inner.split(",")
                        if part.strip().strip('"')
                    ]
            return [part.strip() for part in stripped.split(",") if part.strip()]
        return value

    database_url: str
    redis_url: RedisDsn = "redis://localhost:6379/0"

    jwt_secret_key: str = Field(min_length=32)
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # S3 — LocalStack locally, real AWS optional
    aws_endpoint_url: str | None = None
    aws_access_key_id: str = "test"
    aws_secret_access_key: str = "test"
    aws_s3_bucket: str = "college-portal-uploads"
    aws_s3_region: str = "ap-south-1"

    # Cloudinary — production uploads
    cloudinary_cloud_name: str | None = None
    cloudinary_api_key: str | None = None
    cloudinary_api_secret: str | None = None

    # OAuth2 — Google
    google_client_id: str | None = None

    # OAuth2 — Apple
    apple_client_id: str | None = None
    apple_team_id: str | None = None
    apple_key_id: str | None = None
    apple_private_key: str | None = None

    # Firebase FCM
    firebase_credentials_json: str | None = None

    # Razorpay
    razorpay_key_id: str | None = None
    razorpay_key_secret: str | None = None
    razorpay_webhook_secret: str | None = None

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_storage: Literal["redis", "memory"] = "redis"

    @property
    def oauth_configured(self) -> bool:
        return bool(self.google_client_id or self.apple_client_id)

    @property
    def firebase_configured(self) -> bool:
        return bool(self.firebase_credentials_json)


@lru_cache
def get_settings() -> Settings:
    return Settings()
