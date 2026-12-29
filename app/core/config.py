from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "postgresql+psycopg://shoplite:shoplite@localhost:5432/shoplite"
    CORS_ORIGINS: list[str] = ["*"]

    # JWT configuration (RS256 with RSA PEM files)
    JWT_ALGORITHM: str = "RS256"
    JWT_PRIVATE_KEY: str | None = None
    JWT_PUBLIC_KEY: str | None = None
    JWT_PRIVATE_KEY_PATH: str | None = "keys/jwt_private.pem"
    JWT_PUBLIC_KEY_PATH: str | None = "keys/jwt_public.pem"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_EXPIRE_MINUTES: int | None = None  # Backward-compatible alias if read elsewhere

    @property
    def jwt_expire_minutes(self) -> int:
        return (
            self.JWT_EXPIRE_MINUTES
            if self.JWT_EXPIRE_MINUTES is not None
            else self.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        )

    def load_private_key(self) -> str:
        if self.JWT_PRIVATE_KEY:
            return self.JWT_PRIVATE_KEY.replace("\\n", "\n")
        if self.JWT_PRIVATE_KEY_PATH:
            key_path = Path(self.JWT_PRIVATE_KEY_PATH)
            if not key_path.is_absolute():
                # Resolve relative to project root (app/core/config.py -> 3 parents up)
                project_root = Path(__file__).resolve().parents[2]
                key_path = project_root / key_path
            return key_path.read_text(encoding="utf-8")
        raise ValueError("JWT private key not configured")

    def load_public_key(self) -> str:
        if self.JWT_PUBLIC_KEY:
            return self.JWT_PUBLIC_KEY.replace("\\n", "\n")
        if self.JWT_PUBLIC_KEY_PATH:
            key_path = Path(self.JWT_PUBLIC_KEY_PATH)
            if not key_path.is_absolute():
                project_root = Path(__file__).resolve().parents[2]
                key_path = project_root / key_path
            return key_path.read_text(encoding="utf-8")
        raise ValueError("JWT public key not configured")


settings = Settings()