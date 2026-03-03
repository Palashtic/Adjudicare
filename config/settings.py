from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Claims Adjudication Engine"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: str = "sqlite:///./claims_engine.db"

    fraud_score_threshold: float = 0.75
    max_claim_amount: float = 1_000_000.00
    default_plan_year: int = 2026

    # processing
    max_retries: int = 3
    batch_size: int = 100

    # kafka (optional — disabled by default, app runs without it)
    kafka_enabled: bool = False
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_group_id: str = "adjudicare-claims"
    kafka_auto_offset_reset: str = "earliest"

    class Config:
        env_file = ".env"
        env_prefix = "CAE_"


settings = Settings()
