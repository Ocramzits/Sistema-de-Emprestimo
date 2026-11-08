"""
Módulo de configurações da aplicação.

Carrega variáveis de ambiente usando Pydantic Settings
para garantir tipagem e validação das configurações.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configurações globais da aplicação carregadas do arquivo .env."""

    # Banco de Dados
    DATABASE_URL: str = "sqlite+aiosqlite:///./database.db"

    # Segurança JWT
    SECRET_KEY: str = "chave-secreta-dev-local-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
