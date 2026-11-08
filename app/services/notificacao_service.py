"""
Serviço de Gestão de Notificações.

Contém a lógica para consulta e atualização de status
de avisos gerados pelo fluxo transacional (RF08).
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notificacao import Notificacao


class NotificacaoService:
    """Serviço responsável por listar e marcar notificações."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def listar_notificacoes(
        self, usuario_id: int, apenas_nao_lidas: bool = False
    ) -> list[Notificacao]:
        """Retorna histórico de notificações de um usuário."""
        query = select(Notificacao).where(Notificacao.usuario_id == usuario_id)
        if apenas_nao_lidas:
            query = query.where(Notificacao.lida.is_(False))

        query = query.order_by(Notificacao.criada_em.desc())
        resultado = await self.db.execute(query)
        return list(resultado.scalars().all())

    async def marcar_como_lida(
        self, notificacao_id: int, usuario_id: int
    ) -> Notificacao:
        """
        Marca uma notificação como lida.

        Raises:
            LookupError: Se a notificação não existir.
            PermissionError: Se a notificação pertencer a outro usuário.
        """
        resultado = await self.db.execute(
            select(Notificacao).where(Notificacao.id == notificacao_id)
        )
        notificacao = resultado.scalar_one_or_none()
        if notificacao is None:
            raise LookupError("Notificação não encontrada")

        if notificacao.usuario_id != usuario_id:
            raise PermissionError("Acesso não autorizado a esta notificação")

        notificacao.lida = True
        await self.db.commit()
        await self.db.refresh(notificacao)
        return notificacao
