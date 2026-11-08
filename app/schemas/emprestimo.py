"""
Schemas Pydantic para a entidade Empréstimo.

Define os DTOs de entrada e saída para solicitação,
aprovação, recusa, retirada e devolução de empréstimos.
"""

from datetime import date, datetime

from pydantic import BaseModel, Field


# --- Entrada ---


class EmprestimoCriar(BaseModel):
    """Schema de entrada para solicitação de empréstimo."""

    item_id: int = Field(..., examples=[1])
    data_devolucao_prevista: date = Field(
        ..., examples=["2024-12-31"]
    )


# --- Saída ---


class EmprestimoResposta(BaseModel):
    """Schema de saída com dados completos do empréstimo."""

    id: int
    item_id: int
    solicitante_id: int
    status: str
    data_solicitacao: datetime
    data_devolucao_prevista: date
    data_devolucao_real: datetime | None

    model_config = {"from_attributes": True}
