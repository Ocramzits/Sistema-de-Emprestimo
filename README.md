# Documentação do Projeto: Sistema de Empréstimos e Trocas Comunitárias

Este documento consolida o escopo, a arquitetura e os objetivos técnicos do projeto desenvolvido para a disciplina de Engenharia de Software II (ES2).

## 1. O Problema e a Proposta de Valor

- **O Problema:** Estudantes e residentes locais investem em bens de custo elevado e de uso esporádico (como livros académicos, ferramentas de manutenção e jogos). Após o uso inicial, estes itens permanecem ociosos, resultando em desperdício de recursos e subutilização.
- **A Solução:** Uma plataforma digital focada na economia circular, permitindo o registo de itens para empréstimo ou doação. O sistema gere pedidos, agendamentos, o estado de conservação dos bens e calcula um _score_ de reputação e pontualidade para os utilizadores.

## 2. Pilares Técnicos e Foco na Disciplina (ES2)

- **Máquina de Estados Finitos (FSM):** O ciclo de vida de um empréstimo é estritamente controlado por um padrão de projeto _State_ no backend. O fluxo segue: `Disponível` -> `Solicitado` -> `Aprovado` -> `Em Uso` -> `Devolvido` (com a ramificação temporal de `Atrasado`). Transições ilegais são bloqueadas programaticamente.
- **Consistência de Base de Dados e Concorrência:** Para mitigar _race conditions_ (por exemplo, dois utilizadores a reservarem o mesmo item no exato mesmo milissegundo), o sistema implementa bloqueios pessimistas (`SELECT FOR UPDATE`) e garante que as alterações de estado ocorrem dentro de transações ACID invioláveis no PostgreSQL.
- **Qualidade de Software (Testes Automatizados):** O desenvolvimento é ancorado numa suíte de testes robusta. Testes unitários validam 100% das regras da FSM, enquanto testes de integração (usando contentores efémeros via Testcontainers) asseguram o comportamento correto do sistema sob acessos concorrentes reais.

## 3. Modelagem da Arquitetura (Diagramas UML)

### 3.1. Diagrama de Classes

```mermaid
classDiagram
    class Utilizador {
        +Long id
        +String nome
        +Double scorePontualidade
        +solicitarEmprestimo(item, datas)
        +aprovarEmprestimo(emprestimo)
    }
    class Item {
        +Long id
        +String titulo
        +String estadoConservacao
        +Boolean disponivel
        +verificarDisponibilidade(datas)
    }
    class Emprestimo {
        +Long id
        +Date dataInicio
        +Date dataDevolucaoPrevista
        +transicionarPara(novoEstado)
    }
    class EstadoEmprestimo {
        <<interface>>
        +aprovar(emprestimo)
        +retirar(emprestimo)
        +devolver(emprestimo)
    }
    class EstadoSolicitado {
        +aprovar(emprestimo)
    }
    class EstadoAprovado {
        +retirar(emprestimo)
    }
    class EstadoEmUso {
        +devolver(emprestimo)
    }

    Utilizador "1" --> "*" Item : possui
    Utilizador "1" --> "*" Emprestimo : solicita
    Item "1" --> "*" Emprestimo : associado
    Emprestimo "1" o-- "1" EstadoEmprestimo : mantem
    EstadoEmprestimo <|.. EstadoSolicitado
    EstadoEmprestimo <|.. EstadoAprovado
    EstadoEmprestimo <|.. EstadoEmUso
```

### 3.2. Diagrama de Sequência

```mermaid
sequenceDiagram
    autonumber
    actor Solicitante
    participant API as API REST
    participant Service as EmprestimoService
    participant DB as Base de Dados
    actor Proprietario

    Solicitante->>API: POST /emprestimos (itemId, datas)
    API->>Service: criarSolicitacao()
    Service->>DB: BEGIN TRANSACTION
    Service->>DB: SELECT FOR UPDATE (Lock Pessimista)

    alt Item indisponível
        Service-->>API: Exceção
        API-->>Solicitante: 400 Bad Request
    else Item disponível
        Service->>DB: INSERT INTO Emprestimo (Estado: SOLICITADO)
        Service->>DB: COMMIT TRANSACTION
        Service-->>API: Empréstimo Criado
        API-->>Solicitante: 201 Created
    end

    Proprietario->>API: PUT /emprestimos/{id}/aprovar
    API->>Service: aprovarSolicitacao()
    Service->>Service: fsm.aprovar()
    Service->>DB: UPDATE Emprestimo (Estado: APROVADO)
    Service-->>API: Sucesso
    API-->>Proprietario: 200 OK
```

### 3.3. Diagrama de Componentes

```mermaid
flowchart TD
    subgraph Frontend [Aplicação Frontend]
        UI[Ecrã de Catálogo e Empréstimos]
    end

    subgraph Backend [Backend API REST]
        Auth[Módulo Autenticação JWT]
        Core[Módulo Gestão de Empréstimos FSM]
        Cron[Módulo Agendador de Atrasos]
        ORM[Módulo de Persistência ORM]
    end

    subgraph DB [PostgreSQL]
        Database[(Base de Dados)]
    end

    UI -->|HTTP/REST| Auth
    UI -->|HTTP/REST| Core
    Core --> ORM
    Cron --> Core
    ORM -->|SQL / Transações ACID| Database
```

### 3.4. Diagrama de Implantação

```mermaid
flowchart TD
    subgraph Cliente [Nó do Cliente]
        SPA[Navegador Web / Mobile - SPA]
    end

    subgraph ServidorApp [Servidor de Aplicação Docker]
        API[API Backend - Contentor REST]
    end

    subgraph ServidorDB [Servidor de Base de Dados Docker]
        DB[(PostgreSQL - Contentor DB)]
    end

    SPA <-->|HTTPS / JSON| API
    API <-->|TCP/IP - Porta 5432| DB
```

## 4. Metodologia de Desenvolvimento

O projeto adota um processo iterativo e incremental (Ágil), fortemente influenciado por práticas de _Extreme Programming_ (XP):

- **Priorização do Risco Técnico:** O desenvolvimento inicia-se pela implementação isolada da Máquina de Estados e pela validação dos bloqueios na base de dados (Sprint 1 e 2), deixando a camada visual (Interface) para o final.
- **Test-Driven Development (TDD):** Os testes de transição de estado são redigidos em conjunto com as regras de negócio, assegurando que nenhum estado inválido chega a ser persistido na base de dados.
