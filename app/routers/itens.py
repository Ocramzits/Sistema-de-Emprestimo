"""
Router de Gestão de Itens e Catálogo.

Endpoints para CRUD e listagem de bens duráveis (RF02 e RF03).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.item import ItemAtualizar, ItemCriar, ItemResposta
from app.services.item_service import ItemService

router = APIRouter(prefix="/itens", tags=["Itens"])


@router.get(
    "",
    response_model=list[ItemResposta],
    summary="Listar itens disponíveis no catálogo",
)
async def listar_itens(
    categoria: str | None = Query(None, description="Filtrar por categoria"),
    local: str | None = Query(None, description="Filtrar por localidade"),
    busca: str | None = Query(None, description="Busca textual em título/descrição"),
    page: int = Query(1, ge=1, description="Número da página"),
    size: int = Query(20, ge=1, le=100, description="Itens por página"),
    apenas_disponiveis: bool = Query(True, description="Filtrar apenas disponíveis"),
    db: AsyncSession = Depends(get_db),
) -> list[ItemResposta]:
    """Retorna itens cadastrados com suporte a busca, filtros e paginação."""
    service = ItemService(db)
    itens = await service.listar_itens(
        categoria=categoria,
        local=local,
        busca=busca,
        page=page,
        size=size,
        apenas_disponiveis=apenas_disponiveis,
    )
    return [ItemResposta.model_validate(item) for item in itens]


@router.post(
    "",
    response_model=ItemResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar novo item",
)
async def criar_item(
    dados: ItemCriar,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> ItemResposta:
    """Cadastra um novo bem durável pertencente ao usuário autenticado."""
    service = ItemService(db)
    item = await service.cadastrar_item(dono_id=usuario_id, dados=dados)
    return ItemResposta.model_validate(item)


@router.get(
    "/{item_id}",
    response_model=ItemResposta,
    summary="Obter detalhes de um item",
)
async def obter_item(
    item_id: int,
    db: AsyncSession = Depends(get_db),
) -> ItemResposta:
    """Retorna os dados detalhados de um item específico."""
    service = ItemService(db)
    item = await service.obter_item_por_id(item_id)
    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item não encontrado"
        )
    return ItemResposta.model_validate(item)


@router.put(
    "/{item_id}",
    response_model=ItemResposta,
    summary="Atualizar dados de um item",
)
async def atualizar_item(
    item_id: int,
    dados: ItemAtualizar,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> ItemResposta:
    """Atualiza dados de um item. Somente o dono do item tem permissão."""
    service = ItemService(db)
    try:
        item = await service.atualizar_item(
            item_id=item_id, dono_id=usuario_id, dados=dados
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    return ItemResposta.model_validate(item)


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover um item do catálogo",
)
async def deletar_item(
    item_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> None:
    """Remove um item do catálogo se não houver empréstimos pendentes/ativos."""
    service = ItemService(db)
    try:
        await service.deletar_item(item_id=item_id, dono_id=usuario_id)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
