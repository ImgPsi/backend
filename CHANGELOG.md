# Changelog — ImgPsi Backend

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Toda alteração relevante entra aqui — ver regra de documentação obrigatória no `CLAUDE.md`.

## [Não lançado]

### Adicionado
- Fase 1 — Login e autenticação: projeto Django (`config/`) e app `accounts`.
  - Modelos `Usuario` (login por e-mail), `PerfilPsicologa` e `Paciente` (com fluxo de convite).
  - Endpoints JWT (`djangorestframework-simplejwt`, com blacklist de refresh token): cadastro e login de psicóloga, login e autocadastro de paciente, consulta e ativação de convite, refresh, logout, troca de senha e "meu perfil" para cada papel.
  - Documentação OpenAPI automática em `/api/docs` (`drf-spectacular`).
  - `django-cors-headers` com origem liberada só via variável de ambiente.
  - Comando `python manage.py seed_demo` para recriar as contas de demonstração (Isabela, Rafael, convite do Carlos) no banco.
  - 30 testes automatizados (`pytest-django`) cobrindo login/cadastro/convite/refresh/logout/troca de senha e isolamento entre papéis (psicóloga não acessa rota de paciente e vice-versa).
  - `.env.example`, `pyproject.toml` (ruff, lint limpo) e `pytest.ini`.
- `CLAUDE.md` com regras, convenções e processo de documentação do projeto.
- `docs/FASES.md` com o roteiro de fases de implementação, começando pelo login.
- `docs/fases/01-login.md` com o plano técnico detalhado da Fase 1, atualizado para refletir o que foi implementado.
- `docs/decisions/template.md` para registrar decisões arquiteturais (ADR).

### Implantado
- Deploy em produção: Render (`https://imgpsi.onrender.com`, Swagger em `/api/docs/`) + Neon (Postgres).

## [0.0.0] — Repositório criado

### Adicionado
- `README.md` com a ideia do produto, stack escolhida e roadmap inicial.
- `LICENSE`.
