import secrets
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "development"
    database_url: str = "sqlite:///./fraudgraph.db"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "fraudgraph_dev_pass"
    neo4j_database: str = "neo4j"
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_enabled: bool = False
    jwt_secret: str = ""
    cors_origins: str = "http://localhost:3102,http://127.0.0.1:3102"
    seed_demo_on_start: bool = False

    @model_validator(mode="after")
    def _validate_jwt_secret(self) -> "Settings":
        if self.environment.lower() == "production":
            if len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be at least 32 characters in production")
        elif not self.jwt_secret:
            self.jwt_secret = secrets.token_urlsafe(48)
        return self

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


settings = Settings()
