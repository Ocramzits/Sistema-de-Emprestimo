"""
Serviço de Gestão do Catálogo de Itens.

Contém as regras de negócio para criação, consulta,
atualização e remoção de bens duráveis (RF02 e RF03).
"""

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emprestimo import Emprestimo, StatusEmprestimo
from app.models.item import Item
from app.schemas.item import ItemAtualizar, ItemCriar


class ItemService:
    """Serviço responsável pela lógica de itens e catálogo."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def cadastrar_item(self, dono_id: int, dados: ItemCriar) -> Item:
        """
        Cadastra um novo bem durável vinculado ao usuário autenticado.

        Args:
            dono_id: ID do usuário autenticado (proprietário).
            dados: Dados informados no payload de criação.

        Returns:
            Item persistido no banco de dados.
        """
        item = Item(
            dono_id=dono_id,
            titulo=dados.titulo,
            descricao=dados.descricao,
            categoria=dados.categoria,
            local=dados.local,
            disponivel=True,
        )
        self.db.add(item)
        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def listar_itens(
        self,
        categoria: str | None = None,
        local: str | None = None,
        busca: str | None = None,
        page: int = 1,
        size: int = 20,
        apenas_disponiveis: bool = True,
    ) -> list[Item]:
        """
        Lista itens com suporte a paginação e filtros combinados.

        Args:
            categoria: Filtro por categoria do bem.
            local: Filtro textual por localidade.
            busca: Busca textual em título e descrição.
            page: Número da página (a partir de 1).
            size: Quantidade de itens por página.
            apenas_disponiveis: Se True, traz apenas itens disponíveis.
        """
        query = select(Item)

        if apenas_disponiveis:
            query = query.where(Item.disponivel.is_(True))

        if categoria:
            query = query.where(Item.categoria.ilike(f"%{categoria}%"))

        if local:
            query = query.where(Item.local.ilike(f"%{local}%"))

        if busca:
            termo = f"%{busca}%"
            query = query.where(
                or_(Item.titulo.ilike(termo), Item.descricao.ilike(termo))
            )

        offset = (page - 1) * size
        query = query.order_by(Item.criado_em.desc()).offset(offset).limit(size)

        resultado = await self.db.execute(query)
        return list(resultado.scalars().all())

    async def obter_item_por_id(self, item_id: int) -> Item | None:
        """Busca um item pelo identificador único."""
        resultado = await self.db.execute(select(Item).where(Item.id == item_id))
        return resultado.scalar_one_or_none()

    async def atualizar_item(
        self, item_id: int, dono_id: int, dados: ItemAtualizar
    ) -> Item:
        """
        Atualiza campos de um item existente.

        Raises:
            LookupError: Se o item não for encontrado.
            PermissionError: Se o solicitante não for o dono do item.
        """
        item = await self.obter_item_por_id(item_id)
        if item is None:
            raise LookupError("Item não encontrado")

        if item.dono_id != dono_id:
            raise PermissionError("Você não tem permissão para alterar este item")

        campos_atualizados = dados.model_dump(exclude_unset=True)
        for campo, valor in campos_atualizados.items():
            setattr(item, campo, valor)

        await self.db.commit()
        await self.db.refresh(item)
        return item

    async def deletar_item(self, item_id: int, dono_id: int) -> None:
        """
        Remove um item do catálogo se não possuir empréstimos ativos.

        Raises:
            LookupError: Se o item não for encontrado.
            PermissionError: Se o solicitante não for o dono do item.
            ValueError: Se houver empréstimos ativos ou pendentes vinculados.
        """
        item = await self.obter_item_por_id(item_id)
        if item is None:
            raise LookupError("Item não encontrado")

        if item.dono_id != dono_id:
            raise PermissionError("Você não tem permissão para remover este item")

        # Verificar se há empréstimo em andamento ou pendente
        resultado = await self.db.execute(
            select(Emprestimo).where(
                Emprestimo.item_id == item_id,
                Emprestimo.status.in_(
                    [
                        StatusEmprestimo.PENDENTE.value,
                        StatusEmprestimo.APROVADO.value,
                        StatusEmprestimo.EM_USO.value,
                    ]
                ),
            )
        )
        if resultado.first() is not None:
            raise ValueError(
                "Não é possível remover item com empréstimos ativos ou pendentes"
            )

        await self.db.delete(item)
        await self.db.commit()
