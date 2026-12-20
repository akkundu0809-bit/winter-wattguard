from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "WINTER WATTGUARD"
    app_mode: Literal["LOCAL", "AWS"] = "LOCAL"

    # AWS settings (used only when app_mode == "AWS")
    aws_region: str = "ap-south-1"
    dynamodb_table_name: str = "WinterWattGuardState"
    s3_bucket_name: str = "winter-wattguard-history"
    bedrock_model_id: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"

    # Default electrical grid parameters (Indian hostel standard)
    nominal_voltage_1ph: float = 230.0
    nominal_voltage_3ph: float = 400.0
    nominal_frequency_hz: float = 50.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
