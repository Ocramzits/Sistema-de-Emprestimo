"""
Serviço de Gestão do Ciclo de Vida de Empréstimos.

Implementa a Máquina de Estados Finitos (FSM) e as regras de negócio
para solicitação, aprovação, recusa, retirada e devolução (RF04, RF05, RF06).
"""

from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emprestimo import Emprestimo, StatusEmprestimo, TRANSICOES_VALIDAS
from app.models.item import Item
from app.models.notificacao import Notificacao
from app.schemas.emprestimo import EmprestimoCriar


class EmprestimoService:
    """Serviço com regras de negócio e FSM para empréstimos."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def solicitar_emprestimo(
        self, solicitante_id: int, dados: EmprestimoCriar
    ) -> Emprestimo:
        """
        Cria uma solicitação de empréstimo com status PENDENTE.

        Raises:
            LookupError: Se o item não for encontrado.
            ValueError: Se o usuário tentar solicitar seu próprio item (CT03).
            PermissionError: Se o item já estiver indisponível (CT04).
        """
        # Obter item
        resultado_item = await self.db.execute(
            select(Item).where(Item.id == dados.item_id)
        )
        item = resultado_item.scalar_one_or_none()
        if item is None:
            raise LookupError("Item não encontrado")

        # Regra CT03: não pode solicitar seu próprio item
        if item.dono_id == solicitante_id:
            raise ValueError("Você não pode solicitar o seu próprio item")

        # Regra CT04: item deve estar disponível
        if not item.disponivel:
            raise PermissionError("Item indisponível para empréstimo")

        emprestimo = Emprestimo(
            item_id=dados.item_id,
            solicitante_id=solicitante_id,
            status=StatusEmprestimo.PENDENTE.value,
            data_devolucao_prevista=dados.data_devolucao_prevista,
        )
        self.db.add(emprestimo)
        await self.db.flush()

        # Notificar dono do item
        notificacao = Notificacao(
            usuario_id=item.dono_id,
            emprestimo_id=emprestimo.id,
            mensagem=f"Novo pedido de empréstimo para o item '{item.titulo}'",
        )
        self.db.add(notificacao)

        await self.db.commit()
        await self.db.refresh(emprestimo)
        return emprestimo

    async def _obter_emprestimo_e_item(
        self, emprestimo_id: int
    ) -> tuple[Emprestimo, Item]:
        """Auxiliar para carregar empréstimo e item associado."""
        resultado = await self.db.execute(
            select(Emprestimo).where(Emprestimo.id == emprestimo_id)
        )
        emprestimo = resultado.scalar_one_or_none()
        if emprestimo is None:
            raise LookupError("Empréstimo não encontrado")

        resultado_item = await self.db.execute(
            select(Item).where(Item.id == emprestimo.item_id)
        )
        item = resultado_item.scalar_one_or_none()
        if item is None:
            raise LookupError("Item associado não encontrado")

        return emprestimo, item

    def _validar_transicao(
        self, status_atual_str: str, proximo_status: StatusEmprestimo
    ) -> None:
        """Valida se a transição de estado é permitida pela FSM."""
        status_atual = StatusEmprestimo(status_atual_str)
        transicoes_permitidas = TRANSICOES_VALIDAS.get(status_atual, [])
        if proximo_status not in transicoes_permitidas:
            raise ValueError(
                f"Transição inválida de '{status_atual.value}' para '{proximo_status.value}'"
            )

    async def aprovar_emprestimo(
        self, emprestimo_id: int, usuario_id: int
    ) -> Emprestimo:
        """
        Aprova solicitação de empréstimo. Exclusivo para o dono do item.

        Raises:
            LookupError: Se o empréstimo não existir.
            PermissionError: Se o solicitante não for o dono do item (CT05).
            ValueError: Se o estado atual não permitir aprovação.
        """
        emprestimo, item = await self._obter_emprestimo_e_item(emprestimo_id)

        # Regra CT05: apenas o dono pode aprovar
        if item.dono_id != usuario_id:
            raise PermissionError("Acesso não autorizado para este item")

        self._validar_transicao(emprestimo.status, StatusEmprestimo.APROVADO)

        # Atualizar status e disponibilidade
        emprestimo.status = StatusEmprestimo.APROVADO.value
        item.disponivel = False

        # Notificar solicitante
        notificacao = Notificacao(
            usuario_id=emprestimo.solicitante_id,
            emprestimo_id=emprestimo.id,
            mensagem=f"Seu pedido de empréstimo para '{item.titulo}' foi aprovado!",
        )
        self.db.add(notificacao)

        await self.db.commit()
        await self.db.refresh(emprestimo)
        return emprestimo

    async def recusar_emprestimo(
        self, emprestimo_id: int, usuario_id: int
    ) -> Emprestimo:
        """
        Recusa solicitação de empréstimo. Exclusivo para o dono do item.

        Raises:
            LookupError: Se o empréstimo não existir.
            PermissionError: Se o solicitante não for o dono do item.
            ValueError: Se o estado atual não permitir recusa.
        """
        emprestimo, item = await self._obter_emprestimo_e_item(emprestimo_id)

        if item.dono_id != usuario_id:
            raise PermissionError("Acesso não autorizado para este item")

        self._validar_transicao(emprestimo.status, StatusEmprestimo.RECUSADO)

        emprestimo.status = StatusEmprestimo.RECUSADO.value

        # Notificar solicitante
        notificacao = Notificacao(
            usuario_id=emprestimo.solicitante_id,
            emprestimo_id=emprestimo.id,
            mensagem=f"Seu pedido de empréstimo para '{item.titulo}' foi recusado.",
        )
        self.db.add(notificacao)

        await self.db.commit()
        await self.db.refresh(emprestimo)
        return emprestimo

    async def confirmar_retirada(
        self, emprestimo_id: int, usuario_id: int
    ) -> Emprestimo:
        """
        Registra a retirada do bem pelo solicitante ou confirmação pelo dono.
        """
        emprestimo, item = await self._obter_emprestimo_e_item(emprestimo_id)

        if usuario_id not in (item.dono_id, emprestimo.solicitante_id):
            raise PermissionError("Acesso não autorizado para este empréstimo")

        self._validar_transicao(emprestimo.status, StatusEmprestimo.EM_USO)

        emprestimo.status = StatusEmprestimo.EM_USO.value

        notificacao = Notificacao(
            usuario_id=item.dono_id if usuario_id == emprestimo.solicitante_id else emprestimo.solicitante_id,
            emprestimo_id=emprestimo.id,
            mensagem=f"Retirada do item '{item.titulo}' confirmada. Empréstimo em andamento.",
        )
        self.db.add(notificacao)

        await self.db.commit()
        await self.db.refresh(emprestimo)
        return emprestimo

    async def confirmar_devolucao(
        self, emprestimo_id: int, usuario_id: int
    ) -> Emprestimo:
        """
        Confirma a devolução do bem físico, restaurando disponibilidade (CT06).
        """
        emprestimo, item = await self._obter_emprestimo_e_item(emprestimo_id)

        if usuario_id not in (item.dono_id, emprestimo.solicitante_id):
            raise PermissionError("Acesso não autorizado para este empréstimo")

        self._validar_transicao(emprestimo.status, StatusEmprestimo.DEVOLVIDO)

        emprestimo.status = StatusEmprestimo.DEVOLVIDO.value
        emprestimo.data_devolucao_real = datetime.now(timezone.utc)
        item.disponivel = True

        # Notificar ambas as partes para avaliação
        self.db.add(
            Notificacao(
                usuario_id=item.dono_id,
                emprestimo_id=emprestimo.id,
                mensagem=f"O item '{item.titulo}' foi devolvido! Não se esqueça de avaliar a experiência.",
            )
        )
        self.db.add(
            Notificacao(
                usuario_id=emprestimo.solicitante_id,
                emprestimo_id=emprestimo.id,
                mensagem=f"Devolução de '{item.titulo}' confirmada! Deixe uma avaliação para o proprietário.",
            )
        )

        await self.db.commit()
        await self.db.refresh(emprestimo)
        return emprestimo

    async def obter_emprestimo_por_id(
        self, emprestimo_id: int
    ) -> Emprestimo | None:
        """Retorna empréstimo pelo id."""
        resultado = await self.db.execute(
            select(Emprestimo).where(Emprestimo.id == emprestimo_id)
        )
        return resultado.scalar_one_or_none()

    async def listar_emprestimos_usuario(
        self, usuario_id: int
    ) -> list[Emprestimo]:
        """Lista todos os empréstimos onde o usuário é solicitante ou proprietário do item."""
        resultado = await self.db.execute(
            select(Emprestimo)
            .join(Item, Emprestimo.item_id == Item.id)
            .where(
                or_(
                    Emprestimo.solicitante_id == usuario_id,
                    Item.dono_id == usuario_id,
                )
            )
            .order_by(Emprestimo.data_solicitacao.desc())
        )
        return list(resultado.scalars().all())
