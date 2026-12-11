# Fase 1 — Login e autenticação

Status: não iniciada · Depende de: Fase 0 (concluída)

## Objetivo

Trocar o login simulado por autenticação real, criando o backend Django do zero (hoje o repositório só tem `README.md`/`LICENSE`) e conectando ao Postgres (Neon). É a primeira fase com backend porque nenhuma outra tela funciona de verdade sem o usuário estar autenticado contra um banco real.

## Situação atual (ponto de partida)

- `frontend/src/app/data/store.ts`: `entrarPsicologa(email, senha)` e o acesso do paciente comparam contra o `DemoState` guardado no `localStorage`. Não há servidor.
- `frontend/src/app/data/models.ts`: `Login = { tipo: 'psicologa'; psiId } | { tipo: 'paciente'; psiId; pacienteId }` — dois papéis, duas telas de entrada (`/entrar` para psicóloga, `/site/:slug/acesso` para paciente).
- `frontend/src/app/data/guards.ts`: `psicologaGuard` e `pacienteGuard` leem um signal em memória — não há verificação de token.
- `frontend/src/app/pages/auth/`: `entrar.ts`, `cadastro.ts`, `acesso-paciente.ts`, `convite.ts` já têm o layout e a validação de formulário prontos; só trocam a chamada ao `Store` por uma chamada HTTP.
- `backend/`: vazio. Stack já decidida no `README.md` (Django 5.2 LTS, DRF, `simplejwt`, Neon, Render, `django-cors-headers`).

## Escopo desta fase

### Backend

1. Criar o projeto Django (`config/`) e o app `accounts`, seguindo a estrutura de `backend/README.md`.
2. Modelo de usuário: usar o `User` padrão do Django para autenticação (e-mail como `USERNAME_FIELD`) e dois modelos de perfil (`PerfilPsicologa`, ligado 1-para-1, e `Paciente`, ligado à psicóloga responsável) — reflete o `Login` com dois papéis que o frontend já espera.
3. Endpoints mínimos:
   - `POST /api/auth/login/psicologa/` — e-mail + senha → access/refresh token.
   - `POST /api/auth/login/paciente/` — e-mail + senha (ou código de convite, para o primeiro acesso) → access/refresh token.
   - `POST /api/auth/refresh/`
   - `POST /api/auth/logout/` (blacklist do refresh token).
4. `djangorestframework-simplejwt` com blacklist de refresh token habilitada.
5. `django-cors-headers` liberando só o domínio da Vercel (variável de ambiente, nunca hardcoded).
6. Variáveis de ambiente desde o início: `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` — documentar em `.env.example`.
7. Testes: pelo menos login com credencial certa, login com credencial errada, token expirado, e um paciente tentando acessar rota de psicóloga (e vice-versa).

### Frontend

1. `environment.ts` / `environment.prod.ts` com `apiUrl` (hoje não existe nenhum arquivo de ambiente, só o `Store`).
2. Interceptor HTTP para anexar o access token e tratar 401 (tentar refresh antes de redirecionar para `/entrar`).
3. `Store.entrarPsicologa` e o equivalente de paciente passam a chamar a API, guardando o token (não a senha) — a interface pública do `Store` continua igual para não obrigar a reescrever as telas que já o consomem.
4. `psicologaGuard` e `pacienteGuard` validam o token (presença + expiração), não só o signal.
5. Estado de carregamento explícito nas duas telas de entrada (`/entrar`, `/site/:slug/acesso`): o backend no plano gratuito do Render "dorme" após 15 min e leva ~1 min para acordar — sem isso a primeira tentativa de login parece travada.
6. **Mobile**: `/site/:slug/acesso` é a tela que o paciente abre pelo link que a psicóloga manda (tipicamente WhatsApp, no celular). Validar nesta fase, explicitamente em viewport ≤ 420px: teclado não cobre o botão de enviar, estado de erro é legível, o aviso de "acordando o servidor" não quebra o layout.

### Fora de escopo (fica para depois)

- Cadastro completo de psicóloga com validação de CRP contra fonte oficial (Fase 2).
- Recuperação de senha / "esqueci minha senha" (Fase 2 ou um ADR específico, porque envolve e-mail transacional).
- 2FA (`django-allauth` headless) — só entra se a validação do MVP pedir.
- Login social — fora do roadmap atual; se entrar, vira uma fase própria.

## Critérios de pronto

- [ ] Login de psicóloga funciona fim a fim contra o banco real (Neon), em desktop e em viewport mobile.
- [ ] Login/acesso de paciente funciona fim a fim, incluindo o caso de primeiro acesso por convite.
- [ ] Logout invalida o refresh token (testável: tentar reusar o token depois do logout deve falhar).
- [ ] Guards redirecionam corretamente quando o token expira no meio da sessão (não só no load inicial).
- [ ] `.env.example` cobre todas as variáveis necessárias para rodar localmente.
- [ ] `CHANGELOG.md` dos dois repositórios atualizado; status desta fase marcado como `concluída` em `docs/FASES.md`.
- [ ] Se alguma decisão difícil de reverter foi tomada (ex.: formato do token, estratégia de refresh), há um ADR em `docs/decisions/`.
