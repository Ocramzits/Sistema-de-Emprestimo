"""
Router de Autenticação.

Endpoints para cadastro e login de usuários (RF01).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import obter_usuario_atual
from app.schemas.usuario import (
    TokenResposta,
    UsuarioCadastro,
    UsuarioLogin,
    UsuarioResposta,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/cadastro",
    response_model=UsuarioResposta,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar novo usuário",
)
async def cadastrar(
    dados: UsuarioCadastro, db: AsyncSession = Depends(get_db)
) -> UsuarioResposta:
    """
    Cria uma nova conta de usuário na plataforma.

    - **nome**: Nome completo do usuário (2-100 caracteres)
    - **email**: E-mail único para autenticação
    - **senha**: Senha com no mínimo 6 caracteres
    """
    service = AuthService(db)
    try:
        usuario = await service.cadastrar_usuario(dados)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(e)
        )
    return UsuarioResposta.model_validate(usuario)


@router.post(
    "/login",
    response_model=TokenResposta,
    summary="Realizar login",
)
async def login(
    dados: UsuarioLogin, db: AsyncSession = Depends(get_db)
) -> TokenResposta:
    """
    Autentica o usuário e retorna um token JWT.

    O token deve ser enviado no cabeçalho `Authorization: Bearer <token>`
    para acessar rotas protegidas.
    """
    service = AuthService(db)
    try:
        resultado = await service.autenticar_usuario(dados.email, dados.senha)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResposta(**resultado)


@router.get(
    "/me",
    response_model=UsuarioResposta,
    summary="Obter dados do usuário autenticado",
)
async def obter_perfil(
    usuario_id: int = Depends(obter_usuario_atual),
    db: AsyncSession = Depends(get_db),
) -> UsuarioResposta:
    """Retorna os dados cadastrais e a reputação do usuário logado."""
    service = AuthService(db)
    usuario = await service.obter_usuario_por_id(usuario_id)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado",
        )
    return UsuarioResposta.model_validate(usuario)
