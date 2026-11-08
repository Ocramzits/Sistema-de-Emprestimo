"""
Schemas Pydantic para a entidade Usuário.

Define os DTOs de entrada e saída para cadastro,
login e consulta de dados do usuário.
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


# --- Entrada ---


class UsuarioCadastro(BaseModel):
    """Schema de entrada para cadastro de novo usuário."""

    nome: str = Field(..., min_length=2, max_length=100, examples=["João Silva"])
    email: EmailStr = Field(..., examples=["joao@email.com"])
    senha: str = Field(..., min_length=6, max_length=128, examples=["senha123"])


class UsuarioLogin(BaseModel):
    """Schema de entrada para autenticação via senha."""

    email: EmailStr = Field(..., examples=["joao@email.com"])
    senha: str = Field(..., examples=["senha123"])


# --- Saída ---


class UsuarioResposta(BaseModel):
    """Schema de saída com dados públicos do usuário."""

    id: int
    nome: str
    email: str
    reputacao: float
    criado_em: datetime

    model_config = {"from_attributes": True}


class TokenResposta(BaseModel):
    """Schema de saída para o token JWT após login."""

    access_token: str
    token_type: str = "bearer"


class ReputacaoResposta(BaseModel):
    """Schema de saída para consulta de reputação de um usuário."""

    usuario_id: int
    nome: str
    reputacao: float
    total_avaliacoes: int
