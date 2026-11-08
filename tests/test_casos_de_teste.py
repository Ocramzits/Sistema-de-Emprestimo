"""
Suíte de Testes Automatizados dos Casos de Teste Oficiais (CT01 a CT08).

Verifica a conformidade rigorosa com a Tabela de Casos de Teste (Seção 10 do demandas.md).
"""

import pytest
from httpx import AsyncClient


async def registrar_e_logar(
    client: AsyncClient, nome: str, email: str, senha: str
) -> tuple[int, dict[str, str]]:
    """Função auxiliar para registrar um usuário e retornar ID e headers de autenticação."""
    res_cad = await client.post(
        "/auth/cadastro",
        json={"nome": nome, "email": email, "senha": senha},
    )
    assert res_cad.status_code == 201
    user_id = res_cad.json()["id"]

    res_login = await client.post(
        "/auth/login",
        json={"email": email, "senha": senha},
    )
    assert res_login.status_code == 200
    token = res_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    return user_id, headers


@pytest.mark.asyncio
async def test_ct01_cadastro_email_duplicado(client: AsyncClient):
    """
    CT01: Autenticação / Cadastro
    Procedimento: Envio de payload para POST /auth/cadastro com e-mail já existente.
    Resultado Esperado: HTTP 409 Conflict com mensagem explicativa de duplicidade.
    """
    payload = {"nome": "Lucas Melo", "email": "duplicado@ufpi.edu.br", "senha": "senha123"}
    res1 = await client.post("/auth/cadastro", json=payload)
    assert res1.status_code == 201

    res2 = await client.post("/auth/cadastro", json=payload)
    assert res2.status_code == 409
    assert res2.json()["detail"] == "E-mail já cadastrado no sistema"


@pytest.mark.asyncio
async def test_ct02_login_senha_incorreta(client: AsyncClient):
    """
    CT02: Autenticação / Login
    Procedimento: Envio de credenciais com senha incorreta para POST /auth/login.
    Resultado Esperado: HTTP 401 Unauthorized sem vazar se o erro é usuário ou senha.
    """
    await client.post(
        "/auth/cadastro",
        json={"nome": "Ana Souza", "email": "ana@ufpi.edu.br", "senha": "correta123"},
    )
    res = await client.post(
        "/auth/login",
        json={"email": "ana@ufpi.edu.br", "senha": "senha_errada"},
    )
    assert res.status_code == 401
    assert res.json()["detail"] == "Credenciais inválidas"


@pytest.mark.asyncio
async def test_ct03_solicitar_proprio_item(client: AsyncClient):
    """
    CT03: Solicitação de Empréstimo
    Procedimento: Usuário tenta solicitar empréstimo de um item que pertence a ele mesmo.
    Resultado Esperado: HTTP 400 Bad Request com 'Você não pode solicitar o seu próprio item'.
    """
    user_id, headers = await registrar_e_logar(
        client, "Carlos Lima", "carlos@ufpi.edu.br", "senha123"
    )

    # Cadastra item
    res_item = await client.post(
        "/itens",
        json={
            "titulo": "Furadeira de Impacto",
            "descricao": "Furadeira Bosch 750W",
            "categoria": "Ferramentas",
            "local": "Campus CSHNB",
        },
        headers=headers,
    )
    assert res_item.status_code == 201
    item_id = res_item.json()["id"]

    # Carlos tenta solicitar seu próprio item
    res_emp = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-01"},
        headers=headers,
    )
    assert res_emp.status_code == 400
    assert res_emp.json()["detail"] == "Você não pode solicitar o seu próprio item"


@pytest.mark.asyncio
async def test_ct04_reserva_item_indisponivel(client: AsyncClient):
    """
    CT04: Reserva e Concorrência
    Procedimento: Usuário tenta solicitar item marcado com disponivel = FALSE.
    Resultado Esperado: HTTP 409 Conflict com 'Item indisponível para empréstimo'.
    """
    _, headers_dono = await registrar_e_logar(
        client, "Dono Item", "dono@ufpi.edu.br", "senha123"
    )
    _, headers_user1 = await registrar_e_logar(
        client, "User 1", "user1@ufpi.edu.br", "senha123"
    )
    _, headers_user2 = await registrar_e_logar(
        client, "User 2", "user2@ufpi.edu.br", "senha123"
    )

    # Dono cria item
    res_item = await client.post(
        "/itens",
        json={
            "titulo": "Projetor Epson",
            "categoria": "Audiovisual",
            "local": "Bloco B",
        },
        headers=headers_dono,
    )
    item_id = res_item.json()["id"]

    # User 1 solicita
    res_emp1 = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-01"},
        headers=headers_user1,
    )
    emp1_id = res_emp1.json()["id"]

    # Dono aprova o pedido do User 1 (deixa o item indisponível)
    res_aprov = await client.put(
        f"/emprestimos/{emp1_id}/aprovar", headers=headers_dono
    )
    assert res_aprov.status_code == 200

    # User 2 tenta solicitar o mesmo item agora indisponível
    res_emp2 = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-05"},
        headers=headers_user2,
    )
    assert res_emp2.status_code == 409
    assert res_emp2.json()["detail"] == "Item indisponível para empréstimo"


@pytest.mark.asyncio
async def test_ct05_autorizacao_aprovacao_indevida(client: AsyncClient):
    """
    CT05: Autorização / FSM
    Procedimento: Usuário B tenta aprovar solicitação de um item pertencente ao Usuário A.
    Resultado Esperado: HTTP 403 Forbidden com 'Acesso não autorizado para este item'.
    """
    _, headers_dono = await registrar_e_logar(
        client, "Dono Verdadeiro", "dono_verdadeiro@ufpi.edu.br", "senha123"
    )
    _, headers_intruso = await registrar_e_logar(
        client, "Intruso", "intruso@ufpi.edu.br", "senha123"
    )
    _, headers_solicitante = await registrar_e_logar(
        client, "Solicitante", "solicitante@ufpi.edu.br", "senha123"
    )

    # Dono cria item
    res_item = await client.post(
        "/itens",
        json={
            "titulo": "Livro Clean Architecture",
            "categoria": "Livros",
            "local": "Biblioteca CSHNB",
        },
        headers=headers_dono,
    )
    item_id = res_item.json()["id"]

    # Solicitante cria pedido
    res_emp = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-10"},
        headers=headers_solicitante,
    )
    emp_id = res_emp.json()["id"]

    # Intruso tenta aprovar
    res_aprov = await client.put(
        f"/emprestimos/{emp_id}/aprovar", headers=headers_intruso
    )
    assert res_aprov.status_code == 403
    assert res_aprov.json()["detail"] == "Acesso não autorizado para este item"


@pytest.mark.asyncio
async def test_ct06_ciclo_de_vida_devolucao(client: AsyncClient):
    """
    CT06: Ciclo de Vida / Devolução
    Procedimento: Confirmação da devolução de um empréstimo em status EM_USO.
    Resultado Esperado: Transiciona para DEVOLVIDO e item.disponivel volta a TRUE.
    """
    _, headers_dono = await registrar_e_logar(
        client, "Dono Devolucao", "dono_dev@ufpi.edu.br", "senha123"
    )
    _, headers_solicitante = await registrar_e_logar(
        client, "Sol Devolucao", "sol_dev@ufpi.edu.br", "senha123"
    )

    # Criar item
    res_item = await client.post(
        "/itens",
        json={
            "titulo": "Serra Tico-Tico",
            "categoria": "Ferramentas",
            "local": "CSHNB",
        },
        headers=headers_dono,
    )
    item_id = res_item.json()["id"]

    # Solicitar
    res_emp = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-20"},
        headers=headers_solicitante,
    )
    emp_id = res_emp.json()["id"]

    # Aprovar
    await client.put(f"/emprestimos/{emp_id}/aprovar", headers=headers_dono)

    # Retirar (passa para EM_USO)
    res_ret = await client.put(
        f"/emprestimos/{emp_id}/retirar", headers=headers_solicitante
    )
    assert res_ret.status_code == 200
    assert res_ret.json()["status"] == "EM_USO"

    # Confirmar devolução
    res_dev = await client.put(
        f"/emprestimos/{emp_id}/devolver", headers=headers_dono
    )
    assert res_dev.status_code == 200
    assert res_dev.json()["status"] == "DEVOLVIDO"
    assert res_dev.json()["data_devolucao_real"] is not None

    # Verificar que o item voltou a ficar disponível
    res_check = await client.get(f"/itens/{item_id}")
    assert res_check.status_code == 200
    assert res_check.json()["disponivel"] is True


@pytest.mark.asyncio
async def test_ct07_avaliacao_duplicidade(client: AsyncClient):
    """
    CT07: Avaliação / Duplicidade
    Procedimento: Usuário tenta enviar uma segunda avaliação para o mesmo emprestimo_id.
    Resultado Esperado: HTTP 409 Conflict com 'Este empréstimo já foi avaliado por você'.
    """
    _, headers_dono = await registrar_e_logar(
        client, "Dono Avaliacao", "dono_av@ufpi.edu.br", "senha123"
    )
    _, headers_solicitante = await registrar_e_logar(
        client, "Sol Avaliacao", "sol_av@ufpi.edu.br", "senha123"
    )

    # Ciclo completo até DEVOLVIDO
    res_item = await client.post(
        "/itens",
        json={"titulo": "Multímetro", "categoria": "Ferramentas", "local": "UFPI"},
        headers=headers_dono,
    )
    item_id = res_item.json()["id"]

    res_emp = await client.post(
        "/emprestimos",
        json={"item_id": item_id, "data_devolucao_prevista": "2026-12-15"},
        headers=headers_solicitante,
    )
    emp_id = res_emp.json()["id"]

    await client.put(f"/emprestimos/{emp_id}/aprovar", headers=headers_dono)
    await client.put(f"/emprestimos/{emp_id}/retirar", headers=headers_solicitante)
    await client.put(f"/emprestimos/{emp_id}/devolver", headers=headers_dono)

    # Primeira avaliação enviada pelo solicitante
    res_av1 = await client.post(
        "/avaliacoes",
        json={"emprestimo_id": emp_id, "nota": 5, "comentario": "Excelente!"},
        headers=headers_solicitante,
    )
    assert res_av1.status_code == 201

    # Segunda avaliação pelo mesmo solicitante para o mesmo empréstimo
    res_av2 = await client.post(
        "/avaliacoes",
        json={"emprestimo_id": emp_id, "nota": 4, "comentario": "Mudando de ideia"},
        headers=headers_solicitante,
    )
    assert res_av2.status_code == 409
    assert res_av2.json()["detail"] == "Este empréstimo já foi avaliado por você"


@pytest.mark.asyncio
async def test_ct08_validacao_de_entrada_nota_invalida(client: AsyncClient):
    """
    CT08: Validação de Entrada
    Procedimento: Envio de nota de avaliação com valor 6 (fora do intervalo de 1 a 5).
    Resultado Esperado: HTTP 422 Unprocessable Entity com erro de validação.
    """
    _, headers = await registrar_e_logar(
        client, "User Valida", "valida@ufpi.edu.br", "senha123"
    )

    res = await client.post(
        "/avaliacoes",
        json={"emprestimo_id": 1, "nota": 6, "comentario": "Nota 6 inválida"},
        headers=headers,
    )
    assert res.status_code == 422
