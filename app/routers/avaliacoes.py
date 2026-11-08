"""
Router de Avaliações e Reputação.

Endpoints para envio de notas pós-empréstimo e consulta de reputação (RF07).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.avaliacao import AvaliacaoCriar, AvaliacaoResposta
from app.services.avaliacao_service import AvaliacaoService

router = APIRouter(prefix="/avaliacoes", tags=["Avaliações"])


@router.post(
    "",
    response_model=AvaliacaoResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar avaliação de um empréstimo finalizado",
)
async def registrar_avaliacao(
    dados: AvaliacaoCriar,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> AvaliacaoResposta:
    """
    Registra uma nota de 1 a 5 e comentário após a devolução.

    - CT07: Retorna 409 se o usuário já tiver avaliado o empréstimo.
    - CT08: Retorna 422 automaticamente se a nota estiver fora de 1..5.
    """
    service = AvaliacaoService(db)
    try:
        avaliacao = await service.registrar_avaliacao(
            avaliador_id=usuario_id, dados=dados
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except FileExistsError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return AvaliacaoResposta.model_validate(avaliacao)


@router.get(
    "/usuario/{usuario_id}",
    response_model=list[AvaliacaoResposta],
    summary="Listar avaliações recebidas por um usuário",
)
async def listar_avaliacoes_usuario(
    usuario_id: int,
    db: AsyncSession = Depends(get_db),
) -> list[AvaliacaoResposta]:
    """Retorna todas as avaliações públicas recebidas por determinado usuário."""
    service = AvaliacaoService(db)
    avaliacoes = await service.listar_avaliacoes_do_usuario(usuario_id)
    return [AvaliacaoResposta.model_validate(a) for a in avaliacoes]
