"""
Schemas Pydantic para a entidade Avaliação.

Define os DTOs de entrada e saída para registro
de avaliações pós-empréstimo.
"""

from datetime import datetime

from pydantic import BaseModel, Field


# --- Entrada ---


class AvaliacaoCriar(BaseModel):
    """Schema de entrada para registro de avaliação."""

    emprestimo_id: int = Field(..., examples=[1])
    nota: int = Field(..., ge=1, le=5, examples=[4])
    comentario: str | None = Field(
        None, max_length=500, examples=["Ótimo estado, devolveu no prazo!"]
    )


# --- Saída ---


class AvaliacaoResposta(BaseModel):
    """Schema de saída com dados completos da avaliação."""

    id: int
    emprestimo_id: int
    avaliador_id: int
    avaliado_id: int
    nota: int
    comentario: str | None
    criada_em: datetime

    model_config = {"from_attributes": True}
