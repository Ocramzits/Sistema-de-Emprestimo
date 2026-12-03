# Plataforma de Compartilhamento e Empréstimo de Bens Duráveis

> **Projeto Final da Disciplina de Engenharia de Software II (ESII)**  
> **Universidade Federal do Piauí (UFPI) — Campus Senador Helvídio Nunes de Barros (CSHNB) — Picos/PI**  
> **Professor:** Me. Raí Araújo de Miranda  
> **Equipe de Desenvolvimento:**
>
> - Domingos de Melo
> - Guylherme Santos
> - Marco Antônio

---

## 1. Visão Geral da Solução

Uma plataforma digital de **economia circular hiperlocal** voltada para o compartilhamento, empréstimo e devolução de bens duráveis (ferramentas, livros acadêmicos, equipamentos audiovisuais) entre usuários de uma mesma comunidade institucional ou geográfica.

A plataforma resolve o desperdício gerado por itens ociosos e a barreira financeira de aquisição temporária por meio de:

- **Catálogo local categorizado** com busca e filtros;
- **Ciclo de vida formal de empréstimos** controlado por Máquina de Estados Finitos (FSM);
- **Sistema de Reputação Comunitária** (métrica calculada via média de notas de 1 a 5);
- **Notificações transacionais persistidas** no banco de dados.

---

## 2. Arquitetura de Software

O back-end adota o padrão de **Arquitetura em Camadas (Layered Architecture)** no modelo de **Monólito Modular**:

- **Apresentação / API (`app/routers/`):** Controladores FastAPI responsáveis pela recepção HTTP, validação de esquemas via Pydantic e respostas RESTful.
- **Negócio / Domínio (`app/services/`):** Regras de negócio isoladas, validação de estados da FSM, cálculo de médias de reputação e controle de regras de empréstimo.
- **Persistência / Dados (`app/models/`):** Entidades mapeadas via SQLAlchemy ORM assíncrono.
- **Infraestrutura / Core (`app/core/`):** Configurações centralizadas, engine de banco de dados e utilitários criptográficos (senhas com bcrypt e tokens JWT).

---

## 3. Matriz de Rastreabilidade de Requisitos

| Requisito | Funcionalidade do Sistema | Rota HTTP da API                                                   | Módulo / Camada de Serviço                  |
| :-------- | :------------------------ | :----------------------------------------------------------------- | :------------------------------------------ |
| **RF01**  | Cadastro e Login          | `POST /auth/cadastro`<br>`POST /auth/login`                        | `AuthService`                               |
| **RF02**  | Gestão de Itens           | `POST /itens`<br>`PUT /itens/{id}`<br>`DELETE /itens/{id}`         | `ItemService`                               |
| **RF03**  | Catálogo e Filtros        | `GET /itens`                                                       | `ItemService`                               |
| **RF04**  | Solicitação de Empréstimo | `POST /emprestimos`                                                | `EmprestimoService`                         |
| **RF05**  | Aceite / Recusa           | `PUT /emprestimos/{id}/aprovar`<br>`PUT /emprestimos/{id}/recusar` | `EmprestimoService` (FSM)                   |
| **RF06**  | Devolução do Bem          | `PUT /emprestimos/{id}/devolver`                                   | `EmprestimoService` (FSM)                   |
| **RF07**  | Avaliação e Score         | `POST /avaliacoes`<br>`GET /usuarios/{id}/reputacao`               | `AvaliacaoService`                          |
| **RF08**  | Histórico e Alertas       | `GET /usuarios/me/emprestimos`<br>`GET /notificacoes`              | `EmprestimoService`<br>`NotificacaoService` |

---

## 4. Tabela de Casos de Teste Oficiais (CT01 a CT08)

Todos os casos de teste possuem cobertura automatizada com **100% de aprovação** e **72% de cobertura de código**:

| Caso de Teste | Funcionalidade Avaliada   | Procedimento de Entrada                                           | Resultado Esperado                                                             |   Situação   |
| :-----------: | :------------------------ | :---------------------------------------------------------------- | :----------------------------------------------------------------------------- | :----------: |
|   **CT01**    | Autenticação / Cadastro   | Payload para `POST /auth/cadastro` com e-mail já existente.       | Resposta HTTP 409 Conflict: `"E-mail já cadastrado no sistema"`.               | **APROVADO** |
|   **CT02**    | Autenticação / Login      | Credenciais com senha incorreta para `POST /auth/login`.          | Resposta HTTP 401 Unauthorized: `"Credenciais inválidas"`.                     | **APROVADO** |
|   **CT03**    | Solicitação de Empréstimo | Usuário tenta solicitar item de sua própria titularidade.         | Resposta HTTP 400 Bad Request: `"Você não pode solicitar o seu próprio item"`. | **APROVADO** |
|   **CT04**    | Reserva e Concorrência    | Usuário solicita item com `disponivel = FALSE`.                   | Resposta HTTP 409 Conflict: `"Item indisponível para empréstimo"`.             | **APROVADO** |
|   **CT05**    | Autorização / FSM         | Terceiro tenta aprovar empréstimo de item que não lhe pertence.   | Resposta HTTP 403 Forbidden: `"Acesso não autorizado para este item"`.         | **APROVADO** |
|   **CT06**    | Ciclo de Vida / Devolução | Confirmação da devolução de um empréstimo em status `EM_USO`.     | Status passa para `DEVOLVIDO` e `disponivel` do item volta para `TRUE`.        | **APROVADO** |
|   **CT07**    | Avaliação / Duplicidade   | Usuário tenta enviar segunda avaliação para o mesmo empréstimo.   | Resposta HTTP 409 Conflict: `"Este empréstimo já foi avaliado por você"`.      | **APROVADO** |
|   **CT08**    | Validação de Entrada      | Envio de nota de avaliação com valor 6 (fora do intervalo 1 a 5). | Resposta HTTP 422 Unprocessable Entity com erro de validação.                  | **APROVADO** |

---

## 5. Como Executar o Projeto Localmente

### 5.1 Pré-requisitos

- Python 3.10 ou superior
- Git

### 5.2 Passo a Passo de Instalação

```bash
# 1. Clonar o repositório
git clone <url-do-repositorio>
cd "Sistema de Emprestimo"

# 2. Criar e ativar o ambiente virtual Python
python3 -m venv venv
source venv/bin/activate  # No Windows: venv\Scripts\activate

# 3. Instalar as dependências do projeto
pip install -r requirements.txt

# 4. Configurar as variáveis de ambiente
cp .env.example .env

# 5. Iniciar o servidor de desenvolvimento
uvicorn app.main:app --reload --port 8000
```

### 5.3 Documentação Interativa da API

Com o servidor em execução, abra no navegador:

- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 6. Execução da Suíte de Testes Automatizados

Para executar os testes com relatório de cobertura de código:

```bash
# Executar todos os testes
pytest -v

# Executar testes com relatório detalhado de cobertura
pytest --cov=app tests/
```

---

## 7. Estrutura do Repositório

```text
├── app/
│   ├── core/           # Configurações, banco assíncrono e segurança JWT/bcrypt
│   ├── models/         # Modelos ORM (Usuario, Item, Emprestimo, Avaliacao, Notificacao)
│   ├── schemas/        # Schemas Pydantic / DTOs de entrada e saída
│   ├── services/       # Regras de negócio, FSM e cálculo de reputação
│   ├── routers/        # Controladores REST (Auth, Itens, Empréstimos, Avaliações, Notificações, Usuários)
│   └── main.py         # Entrypoint da aplicação FastAPI
├── tests/              # Fixtures e testes automatizados oficiais (CT01 a CT08)
├── diagramas/          # Diagramas de arquitetura, classes, sequência e componentes
├── relatorio/          # Artigo acadêmico SBC em LaTeX
├── requirements.txt    # Lista de dependências Python
├── pytest.ini          # Configurações de execução do pytest
└── README.md           # Guia de documentação e execução
```
