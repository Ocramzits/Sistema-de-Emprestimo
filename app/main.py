"""
Ponto de entrada da aplicação FastAPI.

Configura a instância da aplicação, registra os routers
e inicializa o banco de dados na startup.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.database import Base, engine
from app.routers import auth, avaliacoes, emprestimos, itens, notificacoes, usuarios


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação.

    Na inicialização, cria todas as tabelas do banco de dados
    caso ainda não existam.
    """
    # Importar todos os modelos para registrar na metadata
    import app.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield


app = FastAPI(
    title="Plataforma de Compartilhamento de Bens Duráveis",
    description=(
        "API REST para empréstimo e compartilhamento de bens duráveis "
        "em comunidades fechadas. Projeto da disciplina de "
        "Engenharia de Software II — UFPI/CSHNB."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Registrar routers
app.include_router(auth.router)
app.include_router(usuarios.router)
app.include_router(itens.router)
app.include_router(emprestimos.router)
app.include_router(avaliacoes.router)
app.include_router(notificacoes.router)




