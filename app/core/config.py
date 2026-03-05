from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # ── Database ────────────────────────────────────────────────────────────
    # SQLite for local dev; override via .env for production PostgreSQL
    DATABASE_URL: str = "sqlite+aiosqlite:///./balaji_medicos.db"

    # ── WhatsApp Cloud API ──────────────────────────────────────────────────
    WHATSAPP_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""
    WHATSAPP_VERIFY_TOKEN: str = "balaji_verify"

    # ── OpenAI (Prescription LLM) ───────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    # ── Google Cloud Vision (OCR) ───────────────────────────────────────────
    GOOGLE_APPLICATION_CREDENTIALS: str = "./google-credentials.json"

    # ── Admin Panel ─────────────────────────────────────────────────────────
    ADMIN_SECRET_KEY: str = "change_this_to_a_random_secret"

    # ── Uploads ─────────────────────────────────────────────────────────────
    UPLOADS_DIR: str = "./uploads"


settings = Settings()
