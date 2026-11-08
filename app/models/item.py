"""
Modelo ORM da entidade Item.

Representa um bem durável cadastrado por um usuário,
com controle de disponibilidade para empréstimos.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Item(Base):
    """Tabela 'item' — armazena bens duráveis disponíveis para empréstimo."""

    __tablename__ = "item"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    dono_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    titulo: Mapped[str] = mapped_column(String(120), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    categoria: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )
    local: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )
    disponivel: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    criado_em: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relacionamentos
    dono: Mapped["Usuario"] = relationship("Usuario", back_populates="itens")
    emprestimos: Mapped[list["Emprestimo"]] = relationship(
        "Emprestimo", back_populates="item"
    )
