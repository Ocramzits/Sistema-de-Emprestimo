"""
Schemas Pydantic para a entidade Item.

Define os DTOs de entrada e saída para cadastro,
atualização, listagem e detalhamento de itens.
"""

from datetime import datetime

from pydantic import BaseModel, Field


# --- Entrada ---


class ItemCriar(BaseModel):
    """Schema de entrada para cadastro de novo item."""

    titulo: str = Field(
        ..., min_length=3, max_length=120, examples=["Furadeira Bosch"]
    )
    descricao: str | None = Field(
        None, max_length=1000, examples=["Furadeira de impacto 700W"]
    )
    categoria: str = Field(
        ..., min_length=2, max_length=50, examples=["Ferramentas"]
    )
    local: str = Field(
        ..., min_length=2, max_length=100, examples=["Campus UFPI - Picos"]
    )


class ItemAtualizar(BaseModel):
    """Schema de entrada para atualização parcial de um item."""

    titulo: str | None = Field(None, min_length=3, max_length=120)
    descricao: str | None = Field(None, max_length=1000)
    categoria: str | None = Field(None, min_length=2, max_length=50)
    local: str | None = Field(None, min_length=2, max_length=100)


# --- Saída ---


class ItemResposta(BaseModel):
    """Schema de saída com dados completos do item."""

    id: int
    dono_id: int
    titulo: str
    descricao: str | None
    categoria: str
    local: str
    disponivel: bool
    criado_em: datetime

    model_config = {"from_attributes": True}


# --- Filtros ---


class ItemFiltros(BaseModel):
    """Schema para filtros de busca no catálogo de itens."""

    categoria: str | None = None
    local: str | None = None
    busca: str | None = None
    page: int = Field(1, ge=1)
    size: int = Field(20, ge=1, le=100)
