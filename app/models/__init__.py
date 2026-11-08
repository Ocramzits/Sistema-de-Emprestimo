"""
Pacote de modelos ORM.

Importa todos os modelos para que o SQLAlchemy os registre
na metadata da Base ao inicializar a aplicação.
"""

from app.models.avaliacao import Avaliacao  # noqa: F401
from app.models.emprestimo import Emprestimo, StatusEmprestimo  # noqa: F401
from app.models.item import Item  # noqa: F401
from app.models.notificacao import Notificacao  # noqa: F401
from app.models.usuario import Usuario  # noqa: F401
