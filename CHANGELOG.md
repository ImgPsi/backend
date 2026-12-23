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
- Confirmação de e-mail obrigatória antes do login (ver `docs/decisions/0001-confirmacao-de-email-obrigatoria.md`):
  - `Usuario.email_verificado` (migração `0002_usuario_email_verificado`), `False` até o link do e-mail ser confirmado.
  - `apps/accounts/tokens.py` (`VerificacaoEmailTokenGenerator`): token de uso único sem tabela própria (mesma mecânica do `PasswordResetTokenGenerator` do Django), invalidado sozinho depois de usado ou se a senha mudar.
  - `apps/accounts/emails.py`: envio via **Resend** (`enviar_email`/`enviar_verificacao_email`) — "melhor esforço", nunca derruba o cadastro se o envio falhar. Remetente hoje é o sandbox do Resend (`onboarding@resend.dev`, `EMAIL_REMETENTE`) com `reply_to` para `imgpsi.app@gmail.com` (`EMAIL_RESPONDER_PARA`), porque o Resend só verifica domínio próprio, não endereço Gmail — ver comentário no arquivo e `.env.example`.
  - `POST /api/auth/verificar-email/` (uid+token → confirma e já devolve tokens) e `POST /api/auth/reenviar-verificacao/` (limitado a 3/hora por IP, nunca revela se o e-mail existe).
  - Cadastro de psicóloga, autocadastro de paciente e ativação de convite não logam mais automaticamente: criam a conta, disparam o e-mail e devolvem `{"detail", "email", ...}` sem tokens (exceto convite de uma conta que já era verificada antes — aí loga direto).
  - Login das duas rotas (`psicologa/login/`, `paciente/login/`) passa a recusar (`400`, `{"codigo": "email_nao_verificado"}`) quem ainda não confirmou.
  - `seed_demo`: Isabela e Rafael nascem com `email_verificado=True` (senão o "entrar como demonstração" do frontend quebraria).
  - 9 novos testes (total 39) cobrindo bloqueio de login, confirmação, reuso de token, reenvio e seu limite de taxa.
  - Validação de CRP contra o cadastro oficial do Conselho (CFP): **decisão explícita de manter só o formato por enquanto** — o CFP não tem API pública gratuita (só serviços de terceiros pagos, tipo Infosimples), então não compensa o custo/risco agora. Fica como pendência conhecida (ver `docs/FASES.md`, Fase 2).
  - Verificação de telefone/SMS: **adiada** — exigiria contratar um provedor de SMS (custo por mensagem); decidido com o cliente não entrar nesta entrega.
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
