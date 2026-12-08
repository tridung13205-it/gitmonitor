from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str
    TZ: str = "Asia/Ho_Chi_Minh"
    ENV: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()
