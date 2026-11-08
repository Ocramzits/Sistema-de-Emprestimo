"""
Modelo ORM da entidade Notificação.

Registra avisos persistidos no banco de dados para consumo
assíncrono pela interface cliente.
"""

from datetime import datetime, timezone

from sqlalchemy import Boolean, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Notificacao(Base):
    """Tabela 'notificacao' — avisos transacionais para os usuários."""

    __tablename__ = "notificacao"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    emprestimo_id: Mapped[int | None] = mapped_column(
        ForeignKey("emprestimo.id", ondelete="SET NULL"), nullable=True
    )
    mensagem: Mapped[str] = mapped_column(String(255), nullable=False)
    lida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    criada_em: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Relacionamentos
    usuario: Mapped["Usuario"] = relationship(
        "Usuario", back_populates="notificacoes"
    )
    emprestimo: Mapped["Emprestimo | None"] = relationship(
        "Emprestimo", back_populates="notificacoes"
    )
