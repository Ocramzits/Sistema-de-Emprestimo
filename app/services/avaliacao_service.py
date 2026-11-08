"""
Serviço de Avaliações e Cálculo de Reputação.

Contém a lógica para registro de feedbacks entre participantes
e recálculo da reputação média de usuários (RF07).
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.avaliacao import Avaliacao
from app.models.emprestimo import Emprestimo, StatusEmprestimo
from app.models.item import Item
from app.models.usuario import Usuario
from app.schemas.avaliacao import AvaliacaoCriar
from app.schemas.usuario import ReputacaoResposta


class AvaliacaoService:
    """Serviço responsável pelo módulo de avaliações e score de reputação."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def registrar_avaliacao(
        self, avaliador_id: int, dados: AvaliacaoCriar
    ) -> Avaliacao:
        """
        Registra uma avaliação para um empréstimo finalizado (DEVOLVIDO).

        Raises:
            LookupError: Se o empréstimo não for encontrado.
            ValueError: Se o empréstimo ainda não foi devolvido.
            PermissionError: Se o avaliador não participou da transação.
            FileExistsError: Se o avaliador já avaliou este empréstimo (CT07).
        """
        # Carregar empréstimo com item
        resultado_emp = await self.db.execute(
            select(Emprestimo).where(Emprestimo.id == dados.emprestimo_id)
        )
        emprestimo = resultado_emp.scalar_one_or_none()
        if emprestimo is None:
            raise LookupError("Empréstimo não encontrado")

        resultado_item = await self.db.execute(
            select(Item).where(Item.id == emprestimo.item_id)
        )
        item = resultado_item.scalar_one_or_none()
        if item is None:
            raise LookupError("Item não encontrado")

        # Regra: Só pode avaliar empréstimo DEVOLVIDO
        if emprestimo.status != StatusEmprestimo.DEVOLVIDO.value:
            raise ValueError(
                "Apenas empréstimos devolvidos podem receber avaliação"
            )

        # Determinar quem é o avaliado
        if avaliador_id == emprestimo.solicitante_id:
            avaliado_id = item.dono_id
        elif avaliador_id == item.dono_id:
            avaliado_id = emprestimo.solicitante_id
        else:
            raise PermissionError("Você não participou deste empréstimo")

        # Regra CT07: Verificar duplicidade de avaliação
        resultado_existente = await self.db.execute(
            select(Avaliacao).where(
                Avaliacao.emprestimo_id == dados.emprestimo_id,
                Avaliacao.avaliador_id == avaliador_id,
            )
        )
        if resultado_existente.scalar_one_or_none() is not None:
            raise FileExistsError("Este empréstimo já foi avaliado por você")

        avaliacao = Avaliacao(
            emprestimo_id=dados.emprestimo_id,
            avaliador_id=avaliador_id,
            avaliado_id=avaliado_id,
            nota=dados.nota,
            comentario=dados.comentario,
        )
        self.db.add(avaliacao)
        await self.db.flush()

        # Recalcular reputação do usuário avaliado
        await self._atualizar_reputacao(avaliado_id)

        await self.db.commit()
        await self.db.refresh(avaliacao)
        return avaliacao

    async def _atualizar_reputacao(self, usuario_id: int) -> None:
        """Calcula a média de notas e atualiza a coluna reputacao do usuario."""
        resultado = await self.db.execute(
            select(func.avg(Avaliacao.nota)).where(
                Avaliacao.avaliado_id == usuario_id
            )
        )
        media = resultado.scalar_one_or_none()

        resultado_user = await self.db.execute(
            select(Usuario).where(Usuario.id == usuario_id)
        )
        usuario = resultado_user.scalar_one_or_none()
        if usuario is not None and media is not None:
            usuario.reputacao = round(float(media), 2)

    async def obter_reputacao_usuario(
        self, usuario_id: int
    ) -> ReputacaoResposta:
        """Consulta o score de reputação e contagem de avaliações de um usuário."""
        resultado_user = await self.db.execute(
            select(Usuario).where(Usuario.id == usuario_id)
        )
        usuario = resultado_user.scalar_one_or_none()
        if usuario is None:
            raise LookupError("Usuário não encontrado")

        resultado_total = await self.db.execute(
            select(func.count(Avaliacao.id)).where(
                Avaliacao.avaliado_id == usuario_id
            )
        )
        total = resultado_total.scalar_one_or_none() or 0

        return ReputacaoResposta(
            usuario_id=usuario.id,
            nome=usuario.nome,
            reputacao=usuario.reputacao,
            total_avaliacoes=total,
        )

    async def listar_avaliacoes_do_usuario(
        self, usuario_id: int
    ) -> list[Avaliacao]:
        """Lista feedbacks recebidos por um usuário."""
        resultado = await self.db.execute(
            select(Avaliacao)
            .where(Avaliacao.avaliado_id == usuario_id)
            .order_by(Avaliacao.criada_em.desc())
        )
        return list(resultado.scalars().all())
