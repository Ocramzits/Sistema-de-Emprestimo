"""
Modelo ORM da entidade Empréstimo.

Controla o ciclo de vida de um empréstimo através de uma
Máquina de Estados Finitos (FSM) com os estados:
PENDENTE → APROVADO → EM_USO → DEVOLVIDO
PENDENTE → RECUSADO
PENDENTE → CANCELADO
"""

import enum
from datetime import date, datetime, timezone

from sqlalchemy import Date, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class StatusEmprestimo(str, enum.Enum):
    """Estados possíveis do ciclo de vida de um empréstimo."""

    PENDENTE = "PENDENTE"
    APROVADO = "APROVADO"
    RECUSADO = "RECUSADO"
    EM_USO = "EM_USO"
    DEVOLVIDO = "DEVOLVIDO"
    CANCELADO = "CANCELADO"


# Mapa de transições válidas da FSM
TRANSICOES_VALIDAS: dict[StatusEmprestimo, list[StatusEmprestimo]] = {
    StatusEmprestimo.PENDENTE: [
        StatusEmprestimo.APROVADO,
        StatusEmprestimo.RECUSADO,
        StatusEmprestimo.CANCELADO,
    ],
    StatusEmprestimo.APROVADO: [StatusEmprestimo.EM_USO],
    StatusEmprestimo.EM_USO: [StatusEmprestimo.DEVOLVIDO],
    StatusEmprestimo.RECUSADO: [],
    StatusEmprestimo.DEVOLVIDO: [],
    StatusEmprestimo.CANCELADO: [],
}


class Emprestimo(Base):
    """Tabela 'emprestimo' — controla transações de empréstimo com FSM."""

    __tablename__ = "emprestimo"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("item.id", ondelete="RESTRICT"), nullable=False
    )
    solicitante_id: Mapped[int] = mapped_column(
        ForeignKey("usuario.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default=StatusEmprestimo.PENDENTE.value
    )
    data_solicitacao: Mapped[datetime] = mapped_column(
        nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    data_devolucao_prevista: Mapped[date] = mapped_column(
        Date, nullable=False
    )
    data_devolucao_real: Mapped[datetime | None] = mapped_column(
        nullable=True
    )

    # Relacionamentos
    item: Mapped["Item"] = relationship(
        "Item", back_populates="emprestimos"
    )
    solicitante: Mapped["Usuario"] = relationship("Usuario")
    avaliacoes: Mapped[list["Avaliacao"]] = relationship(
        "Avaliacao", back_populates="emprestimo"
    )
    notificacoes: Mapped[list["Notificacao"]] = relationship(
        "Notificacao", back_populates="emprestimo"
    )
