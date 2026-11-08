"""
Módulo de segurança e criptografia.

Contém funções utilitárias para:
- Hash e verificação de senhas com bcrypt
- Criação e decodificação de tokens JWT
- Dependency do FastAPI para extrair o usuário autenticado
"""

from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

# Contexto de criptografia para senhas (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Esquema OAuth2 com endpoint de login
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def hash_senha(senha: str) -> str:
    """Gera o hash bcrypt de uma senha em texto puro."""
    return pwd_context.hash(senha)


def verificar_senha(senha_pura: str, senha_hash: str) -> bool:
    """Verifica se uma senha em texto puro corresponde ao hash armazenado."""
    return pwd_context.verify(senha_pura, senha_hash)


def criar_token_acesso(dados: dict, expira_em: timedelta | None = None) -> str:
    """
    Cria um token JWT assinado com os dados fornecidos.

    Args:
        dados: Dicionário com os claims do token (ex: {"sub": "user_id"}).
        expira_em: Tempo de vida do token. Se não informado, usa o padrão da config.

    Returns:
        Token JWT codificado como string.
    """
    a_codificar = dados.copy()
    if expira_em:
        expiracao = datetime.now(timezone.utc) + expira_em
    else:
        expiracao = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    a_codificar.update({"exp": expiracao})
    token = jwt.encode(
        a_codificar, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return token


def decodificar_token(token: str) -> dict:
    """
    Decodifica e valida um token JWT.

    Raises:
        HTTPException 401: Se o token for inválido ou expirado.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def obter_usuario_atual(token: str = Depends(oauth2_scheme)) -> int:
    """
    Dependency do FastAPI que extrai o ID do usuário autenticado a partir do token JWT.

    Returns:
        ID do usuário (int) extraído do claim 'sub' do token.

    Raises:
        HTTPException 401: Se o token não contiver o claim 'sub' ou for inválido.
    """
    payload = decodificar_token(token)
    usuario_id: str | None = payload.get("sub")
    if usuario_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido: identificação do usuário ausente",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return int(usuario_id)
