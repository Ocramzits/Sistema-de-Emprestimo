"""
Router de Notificações do Usuário.

Endpoints para consulta e marcação de alertas transacionais (RF08).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.notificacao import NotificacaoResposta
from app.services.notificacao_service import NotificacaoService

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])


@router.get(
    "",
    response_model=list[NotificacaoResposta],
    summary="Listar notificações do usuário autenticado",
)
async def listar_notificacoes(
    apenas_nao_lidas: bool = Query(
        False, description="Exibir apenas notificações pendentes de leitura"
    ),
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> list[NotificacaoResposta]:
    """Retorna o histórico de avisos transacionais do usuário."""
    service = NotificacaoService(db)
    notificacoes = await service.listar_notificacoes(
        usuario_id=usuario_id, apenas_nao_lidas=apenas_nao_lidas
    )
    return [NotificacaoResposta.model_validate(n) for n in notificacoes]


@router.put(
    "/{notificacao_id}/ler",
    response_model=NotificacaoResposta,
    summary="Marcar notificação como lida",
)
async def marcar_como_lida(
    notificacao_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> NotificacaoResposta:
    """Atualiza o status de leitura de uma notificação."""
    service = NotificacaoService(db)
    try:
        notificacao = await service.marcar_como_lida(
            notificacao_id=notificacao_id, usuario_id=usuario_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    return NotificacaoResposta.model_validate(notificacao)
