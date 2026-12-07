from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "ZeroTrust AI Security Broker"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = 8000
    database_path: str = str(BASE_DIR / "data" / "zerotrust.db")
    audit_log_path: str = str(BASE_DIR / "data" / "audit.jsonl")
    policy_dir: str = str(BASE_DIR / "policies")

    ollama_enabled: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3.2:1b"
    ollama_timeout_seconds: float = 5.0

    adaptive_trust_enabled: bool = True
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    auth_signing_secret: str = ""
    audit_checkpoint_secret: str = ""
    dashboard_users_json: str = ""
    auth_token_ttl_minutes: int = 60
    auth_failed_login_threshold: int = 5
    auth_failed_login_lock_seconds: int = 300

    model_config = SettingsConfigDict(
        env_prefix="ZT_",
        env_file=str(BASE_DIR / ".env"),
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
