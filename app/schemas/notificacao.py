"""
Schemas Pydantic para a entidade Notificação.

Define os DTOs de saída para listagem de notificações do usuário.
"""

from datetime import datetime

from pydantic import BaseModel


class NotificacaoResposta(BaseModel):
    """Schema de saída com dados da notificação."""

    id: int
    usuario_id: int
    emprestimo_id: int | None
    mensagem: str
    lida: bool
    criada_em: datetime

    model_config = {"from_attributes": True}
