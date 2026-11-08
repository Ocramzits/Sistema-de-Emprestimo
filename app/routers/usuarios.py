"""
Router de Usuários e Perfis Públicos.

Endpoints para consulta de perfil, reputação e histórico pessoal (RF07 e RF08).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.emprestimo import EmprestimoResposta
from app.schemas.usuario import ReputacaoResposta, UsuarioResposta
from app.services.auth_service import AuthService
from app.services.avaliacao_service import AvaliacaoService
from app.services.emprestimo_service import EmprestimoService

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get(
    "/me",
    response_model=UsuarioResposta,
    summary="Obter perfil do usuário autenticado",
)
async def obter_meu_perfil(
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> UsuarioResposta:
    """Retorna os dados cadastrais e reputação do usuário autenticado."""
    service = AuthService(db)
    usuario = await service.obter_usuario_por_id(usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado",
        )
    return UsuarioResposta.model_validate(usuario)


@router.get(
    "/me/emprestimos",
    response_model=list[EmprestimoResposta],
    summary="Histórico de empréstimos do usuário autenticado",
)
async def obter_meus_emprestimos(
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> list[EmprestimoResposta]:
    """Retorna empréstimos solicitados e concedidos pelo usuário."""
    service = EmprestimoService(db)
    emprestimos = await service.listar_emprestimos_usuario(usuario_id)
    return [EmprestimoResposta.model_validate(e) for e in emprestimos]


@router.get(
    "/{usuario_id}/reputacao",
    response_model=ReputacaoResposta,
    summary="Consultar reputação pública de um usuário",
)
async def obter_reputacao(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
) -> ReputacaoResposta:
    """Retorna a nota média consolidada e o total de avaliações do usuário."""
    service = AvaliacaoService(db)
    try:
        return await service.obter_reputacao_usuario(usuario_id)
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(e)
        )


@router.get(
    "/{usuario_id}",
    response_model=UsuarioResposta,
    summary="Consultar dados públicos de um usuário",
)
async def obter_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
) -> UsuarioResposta:
    """Retorna as informações públicas de cadastro de um usuário."""
    service = AuthService(db)
    usuario = await service.obter_usuario_por_id(usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado",
        )
    return UsuarioResposta.model_validate(usuario)
