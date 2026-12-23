# Fase 1 — Login e autenticação

Status: **implementada, backend em produção** · Depende de: Fase 0 (concluída)

Backend com 39 testes automatizados (`pytest`) passando, lint limpo (`ruff`), schema OpenAPI gerando sem erro. Frontend com `tsc --noEmit` e `ng build` (desenvolvimento) verdes. Testado manualmente contra um `runserver` real com `curl` (login de psicóloga e de paciente, ponta a ponta). Backend publicado no Render (`https://imgpsi.onrender.com`, Swagger em `/api/docs/`) e `environment.prod.ts` do frontend já aponta para lá. **Falta**: publicar o frontend na Vercel e testar o par em produção num navegador de verdade (incluindo viewport mobile) — ver critérios de pronto no fim deste arquivo.

## Objetivo

Trocar o login simulado por autenticação real, criando o backend Django do zero (hoje o repositório só tem `README.md`/`LICENSE`) e conectando ao Postgres (Neon). É a primeira fase com backend porque nenhuma outra tela funciona de verdade sem o usuário estar autenticado contra um banco real.

## Situação de partida (antes desta fase)

- `frontend/src/app/data/store.ts`: `entrarPsicologa(email, senha)` e o acesso do paciente comparavam contra o `DemoState` guardado no `localStorage`. Não havia servidor.
- `frontend/src/app/data/models.ts`: `Login = { tipo: 'psicologa'; psiId } | { tipo: 'paciente'; psiId; pacienteId }` — dois papéis, duas telas de entrada (`/entrar` para psicóloga, `/site/:slug/acesso` para paciente).
- `frontend/src/app/data/guards.ts`: `psicologaGuard` e `pacienteGuard` liam um signal em memória — não havia verificação de token.
- `backend/`: vazio. Stack já decidida no `README.md` (Django 5.2 LTS, DRF, `simplejwt`, Neon, Render, `django-cors-headers`).

## O que foi implementado

### Backend (`apps/accounts`)

- Modelo `Usuario` (login por e-mail, sem `username`) + `PerfilPsicologa` (nome, CPF, CRP, slug) + `Paciente` (ligado à psicóloga, com `convite_codigo`/`ativo` para o fluxo de convite).
- Endpoints, todos sob `/api/auth/` (documentados em `/api/docs`, `drf-spectacular`):
  - `POST psicologa/cadastro/`, `POST psicologa/login/`, `GET psicologa/perfil/` (exige token de psicóloga)
  - `POST paciente/login/`, `POST paciente/cadastro/` (autocadastro a partir do blog), `GET paciente/convite/<codigo>/` (dados para a tela de convite), `POST paciente/convite/ativar/`, `GET paciente/perfil/` (exige token de paciente)
  - `POST refresh/`, `POST logout/` (blacklist do refresh token), `POST senha/` (trocar senha autenticado)
- Toda resposta de login/cadastro de paciente inclui um resumo da psicóloga (`id`, `nomeCompleto`, `slug`, `crp`) — o frontend precisa disso para manter um registro local consistente (ver abaixo).
- CRP validado só no **formato** (`RR/NNNNNN`) — confronto com o cadastro oficial do Conselho é Fase 2.
- Comando `python manage.py seed_demo` recria as contas de demonstração direto no banco: `isabela@exemplo.com` / `demo123` (psicóloga, slug `isabela-maria`), `rafael@exemplo.com` / `demo123` (paciente ativo) e o convite pendente `convite-carlos`.
- Testes em `apps/accounts/tests/test_auth.py`: login certo/errado dos dois papéis, cadastro (inclusive geração de slug único), convite (ativação e impossibilidade de reuso), refresh, logout invalidando o refresh token, paciente barrado em rota de psicóloga e vice-versa, troca de senha, confirmação de e-mail (bloqueio de login, confirmação, reuso de token, reenvio e seu limite de taxa).

### Confirmação de e-mail (ver ADR 0001)

- `Usuario.email_verificado` (default `False`); login recusado (`400`, `codigo: "email_nao_verificado"`) enquanto não for `True`.
- Cadastro de psicóloga, autocadastro de paciente e ativação de convite não logam mais na hora — criam a conta, disparam o e-mail de confirmação (Resend) e devolvem uma mensagem pedindo pra confirmar, sem tokens. Exceção: ativação de convite de uma conta que já estava verificada de antes (reativação) loga direto.
- `POST /api/auth/verificar-email/` (`uid` + `token` do link) confirma e já devolve tokens — evita mais uma volta e-mail → tela de login. `POST /api/auth/reenviar-verificacao/` reenvia (limitado a 3/hora por IP) e nunca revela se o e-mail existe ou já foi confirmado.
- Token de uso único via `apps/accounts/tokens.py` (mesma mecânica do "esqueci minha senha" do Django) — não precisa de tabela própria, e se autoinvalida depois de usado ou se a senha mudar.

### Frontend

- `src/environments/environment.ts`/`environment.prod.ts` com `apiUrl` (produção ainda aponta para um placeholder — falta o deploy real no Render, ver `backend/README.md`).
- `src/app/data/token-storage.ts`: guarda os tokens JWT (separado do `DemoState`), decodifica o token para derivar `login` (sem round-trip à API) e persiste em `localStorage` numa chave própria.
- `src/app/data/auth-api.ts`: chamadas HTTP de autenticação, só consumidas pelo `Store`.
- `src/app/data/auth-interceptor.ts`: anexa o access token e tenta um refresh automático num 401 antes de desistir.
- `Store` (`data/store.ts`): os métodos de "Contas e acesso" (`entrarPsicologa`, `cadastrarPsicologa`, `entrarPaciente`, `cadastrarPaciente`, `ativarConvite`, `trocarSenha`, `conviteInfo`) viraram `async`, mas mantiveram nome e parâmetros — as telas que os chamam agora usam `await`. `entrarDemo` virou um atalho que chama o login real com as credenciais de demonstração, em vez de forjar um login local.
- **Ponte com os dados simulados**: o resto do perfil (site, agenda, atendimento, notas de sessão…) ainda não existe no backend (Fase 2+). Ao logar/cadastrar de verdade, o `Store` cria ou atualiza um registro local sob o **id real** devolvido pela API — e se já existir um registro de demonstração com o mesmo slug (psicóloga) ou mesmo e-mail/código de convite (paciente), ele é "reivindicado" (só troca o id), em vez de duplicado. É assim que a conta de demonstração da Isabela continua com toda a agenda/pacientes simulados depois do primeiro login real.
- Guards (`psicologaGuard`, `pacienteGuard`) não precisaram mudar — já liam `store.login()`, que agora deriva do token de verdade.
- Estado de carregamento (texto + botão desabilitado) em `/entrar` e `/site/:slug/acesso`, avisando que a primeira chamada pode demorar (Render gratuito "dorme" após 15 min sem tráfego).

### Fora de escopo (fica para depois)

- Validar o CRP contra o cadastro oficial do Conselho (Fase 2) — hoje só o formato é checado. **Decisão explícita (ADR 0001)**: o CFP não tem API pública gratuita; manter assim até valer a pena contratar um serviço pago (ex.: Infosimples) ou o volume de cadastros justificar o risco de um scraper próprio.
- Verificação de telefone por SMS — **decisão explícita (ADR 0001)**: adiada, exigiria contratar um provedor de SMS com custo por mensagem.
- Recuperação de senha / "esqueci minha senha" — agora **destravada** (já existe e-mail transacional via Resend, ver confirmação de e-mail acima), mas ainda não implementada; entra como próximo passo natural da Fase 2.
- 2FA (`django-allauth` headless) — só entra se a validação do MVP pedir.
- Login social — fora do roadmap atual; se entrar, vira uma fase própria.
- CRUD completo de pacientes pela psicóloga (`adicionarPaciente` continua só local) — Fase 2.

## Critérios de pronto

- [x] Backend: suíte de testes cobrindo login certo/errado, cadastro, convite, refresh, logout, acesso cruzado entre papéis e confirmação de e-mail — `pytest` verde (39/39).
- [x] Backend: testado manualmente com `curl` contra um `runserver` real (login de psicóloga e de paciente retornam token válido).
- [x] Frontend: `tsc --noEmit` e `ng build --configuration development` sem erros depois da integração.
- [ ] Login de psicóloga e acesso/cadastro de paciente funcionando fim a fim num navegador de verdade (`ng serve` + `runserver`), em desktop **e** em viewport mobile (≤ 420px) — ainda não rodado interativamente.
- [ ] Guards redirecionando corretamente quando o token expira no meio da sessão (não só no load inicial) — lógica implementada (token+refresh decodificados), mas sem teste manual ainda.
- [x] `.env.example` do backend cobre as variáveis necessárias para rodar localmente.
- [x] Deploy do backend: Neon (Postgres) + Render (`https://imgpsi.onrender.com/api`), `environment.prod.ts` atualizado com a URL real.
- [ ] Deploy do frontend na Vercel e teste fim a fim contra o backend em produção.
- [x] `CHANGELOG.md` dos dois repositórios atualizado.
- [x] Nenhuma decisão difícil de reverter ficou sem ADR — `docs/decisions/0001-confirmacao-de-email-obrigatoria.md` cobre a confirmação de e-mail obrigatória e as decisões de adiar SMS e validação oficial de CRP.
