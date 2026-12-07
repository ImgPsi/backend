# ImgPsi — Backend

API do **ImgPsi**, plataforma "tudo em um" para psicólogos brasileiros: blog pessoal personalizável, agenda online, pagamento (Pix e cartão), documento fiscal automático (NFS-e ou Receita Saúde) e área clínica (prontuário eletrônico e sala de vídeo).

> Repositório irmão: [ImgPsi/frontend](https://github.com/ImgPsi/frontend) (Angular).
>
> **Status:** o frontend já tem um MVP navegável com todas as telas, funcionando com dados simulados no navegador. Este backend vem em seguida para substituir esses dados simulados pela API.

---

## A ideia

O psicólogo hoje junta três ou quatro ferramentas que não conversam entre si: o site (Wix ou um freelancer), a agenda e os pacientes (PsicoManager, Sinappsy…), o Pix cobrado à mão e a parte fiscal resolvida com a prefeitura ou o contador. O ImgPsi junta tudo isso num produto só, com módulos que se ligam e desligam conforme o plano.

### Duas visões do produto

| Quem | O que faz |
|---|---|
| **Psicólogo** (cliente do ImgPsi, usuário principal) | Administra agenda, horários e consultas; personaliza o blog (cores, fontes, imagem de capa, texto sobre si e sua abordagem, posts); acompanha pagamentos, documentos fiscais e prontuários. |
| **Paciente do psicólogo** | Vê horários livres, valores, próximas consultas, pagamentos pendentes e notas fiscais/recibos. |

O ImgPsi **não é um app de busca de psicólogos**. O paciente chega pelo link do blog que o próprio profissional divulga (ex.: `isabelamaria.imgpsi.com.br`).

### Módulos

1. **Blog pessoal com templates**: página pública do psicólogo, com cores, fontes e conteúdos personalizáveis.
2. **Agendamento online**: horários livres, lembretes automáticos (WhatsApp/e-mail), agenda unificada.
3. **Pagamento**: Pix, cartão e cobrança antecipada, com conciliação automática entre o que foi agendado e o que foi pago.
4. **Documento fiscal automático**: o sistema identifica o regime do profissional:
   - **CNPJ** → emite **NFS-e** por API fiscal;
   - **CPF** → prepara o recibo do **Receita Saúde** (obrigatório desde 01/01/2025). Não existe API pública de terceiros para emitir o Receita Saúde: o app pré-preenche os dados e o psicólogo confirma no app oficial, com o login gov.br dele.
5. **Área clínica**: prontuário eletrônico (LGPD + Resolução CFP nº 5/2025) e sala de vídeo (Resolução CFP nº 9/2024).

### Planos previstos

| Plano | Inclui |
|---|---|
| Básico | Blog + agendamento com lembretes |
| Profissional | + pagamento online (Pix/cartão) + lembretes por WhatsApp |
| Completo | + nota fiscal automática + prontuário + sala de vídeo + domínio próprio |
| Clínica | + múltiplos profissionais e agendas, papéis de acesso |

---

## Stack definida

| Camada | Escolha |
|---|---|
| Linguagem | Python 3.12+ |
| Framework | Django. A versão estável mais recente é a 6.1 (ago/2026). A 5.2 é LTS, com suporte até abr/2028, e a 6.2 LTS está prevista para abr/2027. |
| Hospedagem (início) | [Render](https://render.com): Web Service |
| Frontend | Angular no [Vercel](https://vercel.com) (repositório separado) |

### Atenção ao plano gratuito do Render

O plano Free serve para validar o MVP, mas não para atender pacientes reais:

- O serviço **dorme após 15 minutos sem tráfego** e leva cerca de **1 minuto** para acordar na próxima requisição.
- O **sistema de arquivos é efêmero**: uploads (fotos do blog, anexos) **se perdem** a cada deploy ou reinício. Por isso é obrigatório usar armazenamento de objetos (veja abaixo).
- O **Postgres gratuito expira 30 dias após a criação** (1 GB, sem backup). Para dados reais é preciso migrar para um plano pago ou para outro provedor.

---

## Escolhas para o MVP (gratuitas e simples)

O objetivo agora é entregar o MVP sem custo e com o mínimo de peças. Soluções permanentes e escaláveis ficam para depois da validação (veja a próxima seção).

| Necessidade | Escolha no MVP | Por quê |
|---|---|---|
| API | **Django REST Framework** | Padrão de mercado, muita documentação |
| Documentação da API | **drf-spectacular** (Swagger em `/api/docs`) | Gera o contrato que o frontend consome |
| Login | **djangorestframework-simplejwt** | JWT simples entre Vercel e Render |
| CORS | **django-cors-headers** | Liberar só o domínio da Vercel |
| Hospedagem | **Render, plano Free** | Deploy direto do GitHub |
| Banco de dados | **Neon, plano Free** | Postgres sem prazo de expiração (1 GB por projeto; desliga sozinho quando ocioso). Evita o Postgres grátis do Render, que expira em 30 dias. |
| Fotos do blog | **Cloudinary, plano Free** | Upload e redimensionamento prontos; o disco do Render é apagado a cada deploy |
| Arquivos estáticos | **WhiteNoise** | Sem serviço extra |
| Lembretes de sessão | **GitHub Actions agendado** chamando um endpoint da API | Grátis e sem worker; a chamada também "acorda" o Render |
| WhatsApp | **Link `wa.me`** com a mensagem pronta | Sem API paga; a psicóloga envia com um toque |
| E-mail | **Brevo** ou **Resend** (planos gratuitos) | Confirmação de agendamento e recibos |
| Pagamento | **Simulado** no MVP; depois **Mercado Pago (sandbox)** | Testar o fluxo Pix/cartão sem cobrar de verdade |
| Documento fiscal | **Simulado** (status pendente → transmitido) | Receita Saúde não tem API; NFS-e entra depois |
| Sala de vídeo | **Link do Jitsi Meet** gerado por sessão | Gratuito, abre no navegador |
| Erros | **Sentry, plano Free** | Avisa quando algo quebra em produção |
| Qualidade | **pytest-django + Ruff + GitHub Actions** | Grátis para repositórios no GitHub |

> Limites de planos gratuitos mudam com frequência: confira na página de cada serviço antes de configurar.

## Depois do MVP: opções permanentes e escaláveis

| Tema | Opções |
|---|---|
| Hospedagem da API | Render (plano pago, sem "dormir"), Railway, Fly.io |
| Banco de dados | Neon (plano pago), Render Postgres (pago), Supabase |
| Arquivos | Cloudflare R2, AWS S3 (via `django-storages`), com bucket privado e URLs assinadas para documentos clínicos |
| Tarefas em segundo plano | Celery + Redis, Django-Q2, Dramatiq |
| Pagamento | Asaas (também emite NFS-e), Mercado Pago, Pagar.me (split para o plano Clínica), Efí, Stripe. Confirmação sempre por webhook. |
| NFS-e | Focus NFe, PlugNotas (TecnoSpeed), eNotas, Nuvem Fiscal |
| WhatsApp automático | WhatsApp Cloud API (Meta, oficial), Twilio, Zenvia. Evitar APIs não oficiais (risco de bloqueio do número). |
| Vídeo | Daily.co, Whereby (embed), Jitsi próprio, LiveKit |
| Login social / 2FA | `django-allauth` (headless) |
| Multi-tenant | Schema compartilhado com `psicologo_id` (mais simples) ou `django-tenants` |

### Segurança e LGPD (vale desde o MVP)

- Não usar dados reais de pacientes enquanto o ambiente for gratuito/de teste.
- Criptografia de campos sensíveis do prontuário (ex.: `cryptography`/Fernet), com a chave fora do banco.
- Log de auditoria de acesso ao prontuário (`django-auditlog` ou `django-simple-history`).
- Guarda mínima de 5 anos para documentos e prontuários; consentimento específico do paciente.

---

## Arquitetura (visão geral)

```mermaid
flowchart LR
  P[Paciente] -->|blog / agenda / pagamento| FE[Frontend Angular - Vercel]
  PS[Psicólogo] -->|painel| FE
  FE -->|REST/JSON| API[Django API - Render]
  API --> DB[(PostgreSQL)]
  API --> ST[(Storage de arquivos)]
  API --> Q[Fila / worker]
  Q --> WA[WhatsApp / e-mail]
  Q --> NF[API de NFS-e]
  PAY[Gateway de pagamento] -->|webhook| API
  API --> VID[Sala de vídeo]
```

## Estrutura sugerida (apps Django)

```
config/            # settings, urls, wsgi/asgi
apps/
  accounts/        # usuários, perfis (psicólogo, paciente), autenticação
  sites/           # blog: template, cores, fontes, capa, posts
  scheduling/      # disponibilidade, sessões, lembretes
  payments/        # cobranças, webhooks, conciliação
  fiscal/          # NFS-e, Receita Saúde (pré-preenchimento e status)
  clinical/        # prontuário, evoluções, documentos
  plans/           # planos, assinaturas, módulos liberados
```

## Rodando localmente (quando o projeto for criado)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # preencher SECRET_KEY, DATABASE_URL etc.
python manage.py migrate
python manage.py runserver
```

## Deploy no Render (referência)

| Campo | Valor |
|---|---|
| Build Command | `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` |
| Start Command | `gunicorn config.wsgi:application` |
| Variáveis | `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL` (string de conexão do Neon), `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (domínio da Vercel), `CLOUDINARY_URL` |

CORS: `django-cors-headers`, liberando só o domínio do frontend.

## Roadmap

| Fase | Entrega |
|---|---|
| 0 — Validação | Entrevistas com psicólogos, protótipo clicável |
| 1 — MVP | Blog com templates + agendamento com lembretes |
| 2 — Pagamento e fiscal PJ | Pix/cartão, cobrança antecipada, NFS-e via API |
| 3 — Fiscal PF e prontuário | Fluxo assistido do Receita Saúde, prontuário LGPD/CFP |
| 4 — Clínica | Sala de vídeo, domínio próprio, múltiplos profissionais |

## Licença

Veja [LICENSE](LICENSE).
