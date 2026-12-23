# Fases de implementação — ImgPsi

> Este arquivo existe **igual nos dois repositórios** (`frontend` e `backend`) porque descreve o produto como um todo, não uma camada isolada. Ao editar, atualize os dois.
>
> Estado hoje (referência): backend Django criado (app `accounts`), com login/cadastro/convite/logout/troca de senha/confirmação de e-mail reais e testados (`pytest`, 39 testes). Frontend fala com essa API para autenticação (`Store` + `AuthApi` + `TokenStorage`); o resto (site, agenda, pacientes…) ainda é simulado em `localStorage`, ligando nas próximas fases. Falta rodar o par frontend+backend juntos num navegador de verdade e fazer o deploy real (Neon/Render/Vercel) — ver `docs/fases/01-login.md`.
>
> Regra fixa para **todas** as fases abaixo: **web e mobile são obrigatórios na mesma entrega**, não fases separadas. Não existe app nativo separado — "mobile" é o mesmo Angular, responsivo, rodando como PWA instalável (ver `frontend/public/manifest.webmanifest`). Um app nativo empacotado (Capacitor) só entra em avaliação na Fase 11, e mesmo assim consumiria a mesma API. Cada fase só é considerada concluída se a tela/fluxo novo foi validado em viewport mobile (≤ 420px) **e** desktop.

## Como usar este roteiro

1. Antes de começar uma fase, confirme que a anterior está com status `concluída` ou que a exceção está justificada.
2. Ao concluir uma fase, crie/atualize `docs/fases/NN-nome.md` com o que foi decidido e o que ficou de fora, e marque o status aqui.
3. Toda fase que troca dado simulado por dado real precisa: endpoint(s) no backend, migração de banco, teste manual nos dois formatos de tela, e atualização do `CHANGELOG.md`.
4. Regras gerais de código, commit e documentação estão no `CLAUDE.md` de cada repositório — este arquivo só define *o quê* e *em que ordem*.

## Status

| Fase | Nome | Status |
|---|---|---|
| 0 | Fundação e padrões | concluída |
| 1 | Login e autenticação | implementada — falta testar localmente ponta a ponta e fazer o deploy |
| 2 | Cadastro, perfil e pacientes | não iniciada |
| 3 | Blog público e "Meu site" | não iniciada |
| 4 | Agendamento | não iniciada |
| 5 | Pagamento (Pix/cartão) — regime PJ | não iniciada |
| 6 | Documento fiscal — NFS-e (PJ) | não iniciada |
| 7 | Documento fiscal — Receita Saúde assistido (PF) | não iniciada |
| 8 | Prontuário clínico (LGPD/CFP) | não iniciada |
| 9 | Sala de vídeo | não iniciada |
| 10 | Multiprofissional / Clínica | não iniciada |
| 11 | Mobile nativo e PWA avançado | não iniciada |

---

## Fase 0 — Fundação e padrões *(concluída nesta entrega)*

- `CLAUDE.md` em `frontend/` e `backend/` com regras, convenções e a obrigatoriedade de documentação.
- `docs/FASES.md` (este arquivo) como roteiro único das próximas fases.
- `CHANGELOG.md` em cada repositório (formato Keep a Changelog).
- `docs/decisions/template.md` para registrar decisões arquiteturais (ADR) quando uma fase tomar uma decisão difícil de reverter.
- Detalhamento de **cada fase** fica em `docs/fases/NN-nome.md`, criado quando a fase é iniciada (há um primeiro exemplo em `01-login.md`, já detalhado, porque é a próxima fase).

## Fase 1 — Login e autenticação

Objetivo: sair do login simulado (`Store.entrarPsicologa`/`entrarPaciente`, senha em `localStorage`) para autenticação real, com o backend Django criado do zero e banco Postgres (Neon) conectado.

Status: **implementada** (backend com 30 testes automatizados passando; frontend compilando e com build de desenvolvimento verde). Falta: rodar o par localmente num navegador de verdade (`ng serve` + `python manage.py runserver`) para validar os fluxos visualmente, inclusive em viewport mobile, e fazer o primeiro deploy real (Neon + Render + trocar `environment.prod.ts`).

O que entrou:
- Projeto Django criado (`config/`, app `accounts`), seguindo a estrutura sugerida no `README.md` do backend.
- Modelo de usuário (`Usuario`, login por e-mail) + dois perfis (`PerfilPsicologa`, `Paciente`), cobrindo os dois papéis que o frontend já esperava (`Login` em `models.ts`).
- Endpoints reais: login e cadastro de psicóloga, login e autocadastro de paciente (a partir do blog), ativação de convite (`/convite/:codigo`), refresh, logout (com blacklist de refresh token) e troca de senha. Todos documentados em `/api/docs` (`drf-spectacular`).
- CORS liberado só para o domínio do frontend (`django-cors-headers`), variáveis de ambiente em `.env.example`.
- Comando `seed_demo` recria as contas de demonstração (`isabela@exemplo.com`, `rafael@exemplo.com`, convite `convite-carlos`) no banco real.
- Frontend: `Store` chama a API (`AuthApi` + `HttpClient`) nos métodos de conta e acesso, que viraram `async` mas mantiveram nome e parâmetros. Token JWT guardado em `TokenStorage`, separado do `DemoState`; um interceptor HTTP renova o access token sozinho num 401. Guards continuam a mesma lógica, agora validando um token de verdade.
- Confirmação de e-mail obrigatória antes do login (ver `backend/docs/decisions/0001-confirmacao-de-email-obrigatoria.md`): cadastro/autocadastro/convite não logam mais na hora, e-mail de confirmação via Resend, link `/verificar-email/:uid/:token` no frontend. Validação de CRP contra o Conselho e verificação de telefone (SMS) ficaram **adiadas por decisão explícita** (sem API pública gratuita do CFP e custo por SMS, respectivamente) — ver o mesmo ADR.
- Tela de carregamento (texto + botão desabilitado) em `/entrar` e `/site/:slug/acesso`, avisando que a primeira chamada pode demorar (Render gratuito "dorme").
- O restante do perfil da psicóloga/paciente (site, agenda, atendimento…) continua simulado localmente — ver nota em `CLAUDE.md` dos dois repositórios sobre como o `id` real do backend "reivindica" o registro de demonstração que já existia.

Não entrou (fica para a Fase 2): validar o CRP contra o cadastro oficial do Conselho (hoje só confere o formato `RR/NNNNNN`), recuperação de senha, 2FA, e o CRUD completo de pacientes pela psicóloga (`adicionarPaciente` ainda é só local). Ver detalhamento técnico em `docs/fases/01-login.md`.

## Fase 2 — Cadastro, perfil e pacientes

- Validar o CRP contra o cadastro oficial do Conselho (hoje só o formato é checado, na Fase 1).
- Persistir no banco o que hoje é simulado em `Perfil`, `Atendimento` e `Paciente` (`frontend/src/app/data/models.ts`) além do que a Fase 1 já cobriu (nome, e-mail, CPF, CRP).
- CRUD de pacientes pela psicóloga (`/psicologa/pacientes`, `/novo`, `/:id`) via API — hoje `adicionarPaciente` só cria um registro local; é essa fase que cria o convite de verdade no backend.
- Recuperação de senha ("esqueci minha senha") e, se fizer sentido, 2FA.
- Upload de foto de perfil ainda local (reduzido no navegador) — Cloudinary entra na Fase 3 junto com as imagens do blog, para não duplicar trabalho.

## Fase 3 — Blog público e "Meu site"

- App `sites` no backend: `SiteConfig` e `Post` (hoje em `models.ts`) viram modelos reais.
- Upload de imagens para Cloudinary (ver `README.md` do backend), substituindo as *data URLs* salvas no `localStorage`.
- Blog público (`/site/:slug`) passa a buscar dados da API — aqui a performance mobile importa mais que em qualquer outra fase, porque é a porta de entrada de pacientes vindos de link/WhatsApp. Medir tempo de carregamento em 3G simulado.
- Avaliar SEO (Angular SSR) só se a validação de produto mostrar que psicólogas dependem de busca orgânica; não é bloqueante do MVP.

## Fase 4 — Agendamento

- App `scheduling`: disponibilidade, sessões (`Sessao`), cancelamento com motivo obrigatório.
- Lembretes automáticos via GitHub Actions agendado chamando endpoint da API (ver README do backend) — e-mail (Brevo/Resend) + link `wa.me` pronto.
- Tela `/paciente/agendar` (calendário + horários livres) é a mais sensível a mobile: validar touch targets e o calendário em tela pequena antes de fechar a fase.

## Fase 5 — Pagamento (Pix/cartão) — regime PJ

- App `payments`: cobrança, conciliação com sessão.
- MVP: simulado → depois Mercado Pago sandbox, confirmação sempre por webhook (nunca confiar em redirecionamento do navegador).
- Fluxo de pagamento (`/paciente/pagar/:id`) é tipicamente feito no celular (link vindo de WhatsApp) — o QR Pix e o formulário de cartão têm que caber sem zoom horizontal.

## Fase 6 — Documento fiscal — NFS-e (regime PJ)

- App `fiscal`: emissão real via API (Focus NFe, PlugNotas, eNotas ou Nuvem Fiscal — decisão registrada como ADR antes de integrar).
- Painel `/psicologa/fiscal` passa a refletir status real (pendente/transmitido) vindo da API fiscal, não mais um clique simulado.

## Fase 7 — Documento fiscal — Receita Saúde assistido (regime PF)

- Sem API pública de terceiros: a API só pré-preenche os dados e guarda o status que a psicóloga confirma manualmente no app oficial da Receita Federal (login gov.br dela).
- Deixar isso explícito na interface (não prometer emissão automática para quem é CPF).

## Fase 8 — Prontuário clínico (LGPD / CFP)

- App `clinical`: evoluções de sessão, hoje em `/psicologa/sessoes/:id`.
- Criptografia de campo para dado sensível (`cryptography`/Fernet, chave fora do banco), log de auditoria de acesso (`django-auditlog` ou `django-simple-history`), guarda mínima de 5 anos.
- Consentimento específico do paciente antes de o prontuário passar a existir de verdade (hoje é só texto simulado).

## Fase 9 — Sala de vídeo

- Link do Jitsi Meet gerado por sessão (`/psicologa/sessao` e `/paciente/sala/:id`), conforme Resolução CFP nº 9/2024.
- Testar explicitamente em navegador mobile (permissão de câmera/microfone se comporta diferente de desktop).

## Fase 10 — Multiprofissional / Clínica

- Plano "Clínica": múltiplos profissionais, papéis de acesso, agendas separadas.
- Decisão de multi-tenant (schema compartilhado com `psicologo_id` vs. `django-tenants`) registrada como ADR antes de implementar — é uma decisão cara de reverter.

## Fase 11 — Mobile nativo e PWA avançado

- Só depois de validar que o PWA (instalável, já existente) não é suficiente.
- Avaliar Capacitor para lojas (App Store/Play Store), push notification nativo para lembretes de sessão.
- Reaproveita a mesma API das fases anteriores — não é um projeto separado.
