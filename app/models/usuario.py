"""
Modelo ORM da entidade Usuário.

Representa um usuário cadastrado na plataforma, com credenciais
de autenticação e score de reputação calculado.
"""

from datetime import datetime, timezone

from sqlalchemy import Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Usuario(Base):
    """Tabela 'usuario' — armazena dados cadastrais e reputação."""

    __tablename__ = "usuario"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(
        String(120), nullable=False, unique=True, index=True
    )
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    reputacao: Mapped[float] = mapped_column(
        Float, nullable=False, default=5.0
    )
    criado_em: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relacionamentos
    itens: Mapped[list["Item"]] = relationship(
        "Item", back_populates="dono", cascade="all, delete-orphan"
    )
    notificacoes: Mapped[list["Notificacao"]] = relationship(
        "Notificacao", back_populates="usuario", cascade="all, delete-orphan"
    )
