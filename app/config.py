from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
class Settings(BaseSettings):
    # AWS Credentials — .env ফাইলে রাখো, কখনো code-এ hardcode করো না!
    AWS_ACCESS_KEY_ID: str
    AWS_SECRET_ACCESS_KEY: str
    AWS_REGION: str = "us-east-1"

    # App settings
    MAX_INPUT_IMAGES: int = 3          # সর্বোচ্চ ৩টা input image
    MAX_GALLERY_IMAGES: int = 500      # একবারে সর্বোচ্চ ৫০০ gallery image
    SIMILARITY_THRESHOLD: float = 80.0  # 80% মিললে same person
    MAX_FILE_SIZE_MB: int = 5           # একটা image সর্বোচ্চ ৫ MB

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
    )


settings = Settings()
