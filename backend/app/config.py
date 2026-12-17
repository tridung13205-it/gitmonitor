from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    DATABASE_URL: str
    SECRET_KEY: str
    GITHUB_TOKEN_ENCRYPTION_KEY: str
    TZ: str = "Asia/Ho_Chi_Minh"
    ENV: str = "development"
    # Token chỉ dùng phía máy chủ để tăng hạn mức GitHub API.
    GITHUB_TOKEN: str | None = None
    # Danh sách origin frontend, phân tách bằng dấu phẩy; không dùng ký tự *.
    CORS_ORIGINS: str = "https://gitmonitor-delta.vercel.app"


settings = Settings()
