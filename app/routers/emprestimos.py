"""
Router de Empréstimos e Máquina de Estados Finitos (FSM).

Endpoints para gerenciar o ciclo de vida de empréstimos (RF04, RF05, RF06).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.emprestimo import EmprestimoCriar, EmprestimoResposta
from app.services.emprestimo_service import EmprestimoService

router = APIRouter(prefix="/emprestimos", tags=["Empréstimos"])


@router.post(
    "",
    response_model=EmprestimoResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Solicitar novo empréstimo",
)
async def solicitar_emprestimo(
    dados: EmprestimoCriar,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """
    Solicita o empréstimo de um item disponível.

    - CT03: Retorna 400 se o usuário tentar solicitar seu próprio item.
    - CT04: Retorna 409 se o item estiver indisponível.
    """
    service = EmprestimoService(db)
    try:
        emprestimo = await service.solicitar_emprestimo(
            solicitante_id=usuario_id, dados=dados
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    return EmprestimoResposta.model_validate(emprestimo)


@router.get(
    "",
    response_model=list[EmprestimoResposta],
    summary="Listar empréstimos do usuário autenticado",
)
async def listar_meus_emprestimos(
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> list[EmprestimoResposta]:
    """Lista todos os empréstimos onde o usuário é solicitante ou proprietário."""
    service = EmprestimoService(db)
    emprestimos = await service.listar_emprestimos_usuario(usuario_id)
    return [EmprestimoResposta.model_validate(e) for e in emprestimos]


@router.get(
    "/{emprestimo_id}",
    response_model=EmprestimoResposta,
    summary="Obter detalhes de um empréstimo",
)
async def obter_emprestimo(
    emprestimo_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """Retorna os dados de um empréstimo específico."""
    service = EmprestimoService(db)
    emprestimo = await service.obter_emprestimo_por_id(emprestimo_id)
    if emprestimo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Empréstimo não encontrado",
        )
    return EmprestimoResposta.model_validate(emprestimo)


@router.put(
    "/{emprestimo_id}/aprovar",
    response_model=EmprestimoResposta,
    summary="Aprovar solicitação de empréstimo",
)
async def aprovar_emprestimo(
    emprestimo_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """
    Proprietário aprova o pedido de empréstimo.

    - CT05: Retorna 403 se o usuário não for o proprietário do bem.
    """
    service = EmprestimoService(db)
    try:
        emprestimo = await service.aprovar_emprestimo(
            emprestimo_id=emprestimo_id, usuario_id=usuario_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return EmprestimoResposta.model_validate(emprestimo)


@router.put(
    "/{emprestimo_id}/recusar",
    response_model=EmprestimoResposta,
    summary="Recusar solicitação de empréstimo",
)
async def recusar_emprestimo(
    emprestimo_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """Proprietário recusa o pedido de empréstimo."""
    service = EmprestimoService(db)
    try:
        emprestimo = await service.recusar_emprestimo(
            emprestimo_id=emprestimo_id, usuario_id=usuario_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return EmprestimoResposta.model_validate(emprestimo)


@router.put(
    "/{emprestimo_id}/retirar",
    response_model=EmprestimoResposta,
    summary="Confirmar retirada do item",
)
async def confirmar_retirada(
    emprestimo_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """Confirma que o solicitante retirou o bem físico (transição para EM_USO)."""
    service = EmprestimoService(db)
    try:
        emprestimo = await service.confirmar_retirada(
            emprestimo_id=emprestimo_id, usuario_id=usuario_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return EmprestimoResposta.model_validate(emprestimo)


@router.put(
    "/{emprestimo_id}/devolver",
    response_model=EmprestimoResposta,
    summary="Confirmar devolução do bem",
)
async def confirmar_devolucao(
    emprestimo_id: int,
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> EmprestimoResposta:
    """
    Confirma a devolução do item físico (CT06).

    - Transiciona para DEVOLVIDO.
    - Restaura a disponibilidade do item no catálogo.
    """
    service = EmprestimoService(db)
    try:
        emprestimo = await service.confirmar_devolucao(
            emprestimo_id=emprestimo_id, usuario_id=usuario_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return EmprestimoResposta.model_validate(emprestimo)
