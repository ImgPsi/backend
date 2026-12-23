# CLAUDE.md — ImgPsi Backend

Contexto para qualquer sessão (humana ou agente) trabalhando neste repositório. Leia isto antes de escrever código.

## O produto, em uma frase

SaaS brasileiro para psicólogos: blog pessoal personalizável + agendamento + pagamento (Pix/cartão) + documento fiscal automático (NFS-e para CNPJ, Receita Saúde para CPF) + área clínica (prontuário LGPD + sala de vídeo). Visão completa: `README.md` deste repositório e o repositório irmão `ImgPsi/frontend`.

Duas pontas de usuário, nunca confundir:
- **Psicóloga** (cliente pagante): administra agenda, pacientes, financeiro, fiscal e personaliza o próprio blog.
- **Paciente da psicóloga**: vê horários, paga, acompanha recibos. Chega pelo link do blog — isto **não é** um app de busca de psicólogos.

## Estado atual

Este repositório **ainda não tem código Django** — só `README.md` e `LICENSE`. O frontend (`ImgPsi/frontend`) já tem o MVP completo navegável com dados simulados em memória/`localStorage`, sem nenhum servidor. O primeiro código real deste repositório nasce na **Fase 1 — Login e autenticação** (ver `docs/FASES.md` e `docs/fases/01-login.md`). Não existe banco, não existe deploy, não existe nenhum endpoint até essa fase ser iniciada.

## Regra obrigatória: documentar toda alteração

Nenhuma mudança de comportamento (não estilo/formatação) é considerada terminada sem:

1. **`CHANGELOG.md` atualizado** (seção `[Não lançado]`, formato Keep a Changelog) — o quê mudou e por quê, em uma linha.
2. **`docs/fases/NN-nome.md` da fase correspondente atualizado** — se a mudança pertence a uma fase do roadmap, marque o progresso ou feche os critérios de pronto. Se não se encaixa em nenhuma fase listada em `docs/FASES.md`, pare e decida se é um ajuste pequeno (documente só no CHANGELOG) ou se merece entrar no roadmap.
3. **Este `CLAUDE.md` atualizado**, se a mudança introduz uma convenção nova (um novo app Django, um padrão de serializer, uma lib nova) — a próxima pessoa/sessão não deve precisar ler o diff todo para descobrir a regra.
4. **ADR em `docs/decisions/`** (use `docs/decisions/template.md`) para decisão difícil de reverter: provedor de NFS-e, estratégia de multi-tenant, gateway de pagamento, formato de token. Decisão fácil de reverter não precisa de ADR.
5. **Mensagem de commit** no padrão [Conventional Commits](https://www.conventionalcommits.org/pt-br/) (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`), curta e no imperativo.

Isso vale especialmente aqui porque este backend lida com **dado sensível de saúde** (LGPD) e com **documento fiscal** — decisão não documentada aqui é decisão que vai ser tomada errado de novo depois.

## Web e mobile: não são fases separadas

A API é a mesma para as duas coisas — não existe endpoint "mobile" diferente de "web". O cliente é um único Angular responsivo, instalável como PWA. O que isso implica para o backend:

- Respostas enxutas (o cliente pode estar em conexão móvel/3G, especialmente no blog público e na tela de pagamento, normalmente abertas por link do WhatsApp).
- Nenhuma suposição sobre tamanho de tela ou tipo de input no lado da API — essa responsabilidade é 100% do frontend.
- Um app nativo empacotado (Capacitor, Fase 11 do roadmap) reaproveitaria esta mesma API sem mudança de contrato.

## Stack e decisões já tomadas

Ver `README.md` para a tabela completa (serviços gratuitos para o MVP e opções permanentes para depois). Resumo do que já está decidido e **não deve ser revisitado sem um ADR**:

| Camada | Escolha |
|---|---|
| Linguagem/Framework | Python 3.12+, Django (5.2 LTS como base) |
| API | Django REST Framework + `drf-spectacular` (Swagger em `/api/docs`) |
| Login | `djangorestframework-simplejwt` |
| CORS | `django-cors-headers`, liberando só o domínio da Vercel |
| Hospedagem | Render (plano Free no MVP) |
| Banco | Neon Postgres (plano Free) — não usar o Postgres do Render, que expira em 30 dias |
| Arquivos | Cloudinary (plano Free) — disco do Render é apagado a cada deploy |
| Estáticos | WhiteNoise |
| E-mail | **Brevo** (plano gratuito, 300 e-mails/dia) — ver `apps/accounts/emails.py` e addendum do ADR 0001. Chamado via API HTTP (não SMTP: Render bloqueia as portas SMTP no plano Free). Remetente é `imgpsi.app@gmail.com`, verificado em Brevo sem precisar de domínio próprio (trocamos do Resend, que exige domínio verificado) |
| Erros | Sentry (plano Free) |
| Qualidade | `pytest-django` + Ruff + GitHub Actions |

## Estrutura (apps Django)

```
config/            # settings, urls, wsgi/asgi
apps/
  accounts/        # usuários, perfis (psicólogo, paciente), autenticação — Fase 1
  sites/           # blog: template, cores, fontes, capa, posts — Fase 3
  scheduling/      # disponibilidade, sessões, lembretes — Fase 4
  payments/        # cobranças, webhooks, conciliação — Fase 5
  fiscal/          # NFS-e, Receita Saúde — Fases 6 e 7
  clinical/        # prontuário, evoluções, documentos — Fase 8
  plans/           # planos, assinaturas, módulos liberados — conforme necessário
```

Um app só é criado quando a fase correspondente começa — não adiantar estrutura vazia "porque vai precisar depois".

## Convenções

- **Idioma**: nomes de modelo, campo e endpoint que representam conceito de produto em **português**, espelhando o frontend (`Psicologa`, `Paciente`, `Sessao`, `Recibo` — ver `frontend/src/app/data/models.ts`). Nomes técnicos genéricos (classe base, utilitário interno) podem ficar em inglês, como é padrão em Django.
- **Nunca** usar dado real de paciente em ambiente gratuito/de teste (regra do `README.md` — vale também para fixtures e dados de exemplo neste repositório).
- Dado sensível de prontuário sempre criptografado em campo (`cryptography`/Fernet), chave fora do banco — desde o dia em que o app `clinical` nascer, não como retrofit depois.
- Confirmação de pagamento **sempre** por webhook, nunca por redirecionamento do navegador.
- Variáveis de ambiente em `.env.example`, nunca valor real commitado.

## Confirmação de e-mail (convenção da Fase 1 em diante)

Toda conta (`Usuario`) nasce com `email_verificado=False` e login é recusado até isso virar `True` (ver ADR 0001, `docs/decisions/0001-confirmacao-de-email-obrigatoria.md`). Ao criar uma conta nova em qualquer fluxo futuro (ex.: um novo jeito de cadastro na Fase 2+):

- Chame `iniciar_verificacao_de_email(usuario)` (`apps/accounts/serializers.py`) depois de criar o `Usuario` — ele gera o link e dispara o e-mail (melhor esforço, nunca derruba a criação da conta).
- **Não** devolva tokens de login na resposta a menos que `usuario.email_verificado` já seja `True` (ex.: reativação de uma conta que já tinha confirmado antes).
- Para enviar qualquer outro e-mail transacional (lembrete de agendamento, recibo...), reaproveite `apps/accounts/emails.enviar_email()` em vez de duplicar a chamada ao Resend.

## Roadmap e próximos passos

O roadmap de fases completo está em `docs/FASES.md`; o plano técnico da fase em andamento fica em `docs/fases/NN-nome.md` (hoje, `docs/fases/01-login.md`, que também é o guia de como começar este repositório do zero). Antes de criar qualquer app Django novo, confira ali se já é a fase certa.
