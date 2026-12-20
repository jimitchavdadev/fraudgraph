from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./fraudgraph.db"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_username: str = "neo4j"
    neo4j_password: str = "fraudgraph_dev_pass"
    neo4j_database: str = "neo4j"
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_enabled: bool = False
    jwt_secret: str = "fraudgraph-dev-jwt-secret-minimum-32-bytes"
    cors_origins: str = "http://localhost:3102,http://127.0.0.1:3102"
    seed_demo_on_start: bool = True

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


settings = Settings()
