"""
Módulo de conexão com o banco de dados.

Configura o engine assíncrono do SQLAlchemy, a fábrica de sessões
e a classe base para os modelos ORM.
"""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

# Engine assíncrono — connect_args necessário para SQLite
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False}
    if "sqlite" in settings.DATABASE_URL
    else {},
)

# Fábrica de sessões assíncronas
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Classe base declarativa para todos os modelos ORM."""

    pass


async def get_db() -> AsyncSession:
    """
    Dependency do FastAPI que fornece uma sessão de banco de dados.

    Garante que a sessão seja fechada após o uso, mesmo em caso de erro.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
