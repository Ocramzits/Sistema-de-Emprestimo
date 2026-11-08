"""
Modelo ORM da entidade Avaliação.

Registra feedbacks numéricos (1 a 5) e comentários textuais
associados a empréstimos finalizados (status DEVOLVIDO).
"""

from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Avaliacao(Base):
    """Tabela 'avaliacao' — feedbacks pós-empréstimo entre participantes."""

    __tablename__ = "avaliacao"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    emprestimo_id: Mapped[int] = mapped_column(
        ForeignKey("emprestimo.id", ondelete="CASCADE"), nullable=False
    )
    avaliador_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    avaliado_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="CASCADE"), nullable=False
    )
    nota: Mapped[int] = mapped_column(Integer, nullable=False)
    comentario: Mapped[str | None] = mapped_column(Text, nullable=True)
    criada_em: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    # Constraint: cada usuário só pode avaliar uma vez por empréstimo
    __table_args__ = (
        UniqueConstraint(
            "emprestimo_id", "avaliador_id", name="uk_avaliacao_por_usuario"
        ),
    )

    # Relacionamentos
    emprestimo: Mapped["Emprestimo"] = relationship(
        "Emprestimo", back_populates="avaliacoes"
    )
    avaliador: Mapped["Usuario"] = relationship(
        "Usuario", foreign_keys=[avaliador_id]
    )
    avaliado: Mapped["Usuario"] = relationship(
        "Usuario", foreign_keys=[avaliado_id]
    )
