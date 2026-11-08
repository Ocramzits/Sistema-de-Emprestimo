"""
Serviço de Autenticação e Usuários.

Contém a lógica de negócio para cadastro e login,
isolando as regras da camada de apresentação (routers).
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import criar_token_acesso, hash_senha, verificar_senha
from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCadastro


class AuthService:
    """Serviço responsável por cadastro e autenticação de usuários."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def cadastrar_usuario(self, dados: UsuarioCadastro) -> Usuario:
        """
        Cadastra um novo usuário na plataforma.

        Args:
            dados: Schema com nome, email e senha do novo usuário.

        Returns:
            Instância do modelo Usuario criada.

        Raises:
            ValueError: Se o e-mail já estiver cadastrado.
        """
        # Verificar duplicidade de e-mail
        resultado = await self.db.execute(
            select(Usuario).where(Usuario.email == dados.email)
        )
        if resultado.scalar_one_or_none() is not None:
            raise ValueError("E-mail já cadastrado no sistema")

        # Criar usuário com senha hasheada
        usuario = Usuario(
            nome=dados.nome,
            email=dados.email,
            senha_hash=hash_senha(dados.senha),
        )
        self.db.add(usuario)
        await self.db.commit()
        await self.db.refresh(usuario)
        return usuario

    async def autenticar_usuario(
        self, email: str, senha: str
    ) -> dict[str, str]:
        """
        Autentica um usuário e retorna o token JWT.

        Args:
            email: E-mail do usuário.
            senha: Senha em texto puro.

        Returns:
            Dicionário com access_token e token_type.

        Raises:
            ValueError: Se as credenciais forem inválidas.
        """
        resultado = await self.db.execute(
            select(Usuario).where(Usuario.email == email)
        )
        usuario = resultado.scalar_one_or_none()

        if usuario is None or not verificar_senha(senha, usuario.senha_hash):
            raise ValueError("Credenciais inválidas")

        token = criar_token_acesso(dados={"sub": str(usuario.id)})
        return {"access_token": token, "token_type": "bearer"}

    async def obter_usuario_por_id(self, usuario_id: int) -> Usuario | None:
        """Busca um usuário pelo ID."""
        resultado = await self.db.execute(
            select(Usuario).where(Usuario.id == usuario_id)
        )
        return resultado.scalar_one_or_none()
