# ADR 0001 — Confirmação de e-mail obrigatória antes do login

Status: aceita
Data: 2026-12-23
Fase relacionada: Fase 1 (login e autenticação) — ver `docs/FASES.md`

## Contexto

Até aqui, cadastro de psicóloga, autocadastro de paciente e ativação de convite logavam a pessoa na hora (tokens na resposta), sem nunca confirmar que o e-mail informado era de fato alcançável por quem está cadastrando. Isso abre duas brechas: (1) alguém cadastra uma conta com o e-mail de outra pessoa (erro de digitação ou de propósito) e essa pessoa nunca fica sabendo, inclusive podendo receber recibos/notificações de terapia de outra pessoa mais adiante; (2) nenhum canal confiável de "esqueci minha senha" é possível sem já ter um e-mail confirmado — então essa decisão também destrava a Fase 2 (recuperação de senha, já citada como pendência em `docs/fases/01-login.md`).

O cliente pediu confirmação de e-mail e, à parte, perguntou sobre verificação de telefone (SMS) e validação do CRP contra o cadastro oficial do Conselho (CFP). As três foram discutidas juntas porque mexem no mesmo funil de cadastro/login.

## Decisão

1. **E-mail**: toda conta (`Usuario`) nasce com `email_verificado=False`. Login é recusado enquanto isso não virar `True`. A confirmação é por link de uso único (`/api/auth/verificar-email/`), enviado por e-mail transacional via **Resend** (um dos dois provedores já cravados em `CLAUDE.md`; Brevo ficou como alternativa não escolhida agora). Cadastro/autocadastro/ativação de convite deixam de devolver token na hora — passam a devolver uma mensagem pedindo pra confirmar o e-mail.
2. **Telefone/SMS**: **adiado**. Exigiria contratar e pagar um provedor de SMS (Twilio, Zenvia etc.) por mensagem enviada; o cliente topou deixar fora desta entrega.
3. **CRP**: **mantido só o formato** (`RR/NNNNNN`), como já era. O CFP (`cadastro.cfp.org.br`) não expõe API pública gratuita — só dá pra validar de verdade via scraping frágil (risco de quebrar/ToS) ou contratando um serviço de terceiro pago (ex.: Infosimples, cobra por consulta). O cliente decidiu não contratar isso agora; fica registrado como pendência conhecida em `docs/FASES.md` (Fase 2).

## Alternativas consideradas

- **Não bloquear login, só avisar com um banner** — mais simples, mas não resolve a brecha de segurança (conta de outra pessoa continua plenamente utilizável); descartada a pedido do cliente.
- **SMTP direto do Gmail da empresa (`imgpsi.app@gmail.com`)** — mais simples de configurar (só uma senha de app), mas limite baixo de envios/dia e risco alto de cair em spam/ser bloqueado; descartada em favor do provedor transacional já decidido no stack.
- **Contratar Infosimples (ou similar) pra validar CRP de verdade agora** — resolveria o problema de verdade, mas tem custo recorrente por consulta e mais uma integração externa pra manter; o cliente preferiu adiar.

## Consequências

- Toda conta criada antes desta mudança (se já existisse alguma em produção) precisaria ser migrada com `email_verificado=True` pra não travar logins existentes — não se aplica ainda, porque o backend não tinha usuários reais em produção além das contas de demonstração (ajustadas em `seed_demo`).
- `imgpsi.app@gmail.com` não pode ser o remetente técnico enquanto o Resend não tiver um domínio próprio da ImgPsi verificado (Resend não verifica endereço Gmail como remetente) — os e-mails saem hoje do sandbox do Resend (`onboarding@resend.dev`) com o Gmail só como `reply_to`. Quando a ImgPsi tiver domínio próprio, trocar `EMAIL_REMETENTE` e verificar o domínio no painel do Resend (sem precisar de outro ADR — é mudança de configuração, não de arquitetura).
- Se mais adiante o produto quiser verificação de telefone ou validação oficial de CRP, as duas decisões ficam registradas aqui como "adiadas por custo", não "rejeitadas" — revisitar quando o volume de usuários justificar o custo recorrente.

## Addendum (2026-12-23) — troca de Resend para Brevo

Na prática, o requisito "`imgpsi.app@gmail.com` não pode ser remetente sem domínio verificado" (linha acima) travou o uso real do Resend: ele só entrega para destinatários reais com domínio próprio verificado — sem domínio, a API só aceita enviar para o e-mail do dono da conta, não para pacientes/psicólogas de verdade. Trocamos para **Brevo**, que verifica apenas o endereço de remetente (sem exigir domínio), permitindo usar `imgpsi.app@gmail.com` direto como `EMAIL_REMETENTE`.

Essa troca também evitou um segundo problema, descoberto ao configurar o Render: ele bloqueia tráfego de saída nas portas SMTP (25/465/587) em web services do plano Free desde set/2025 — ou seja, qualquer integração via SMTP (inclusive a alternativa descartada acima, Gmail direto) não funcionaria em produção sem upgrade pago. A chamada ao Brevo é feita pela API HTTP (`https://api.brevo.com/v3/smtp/email`, porta 443), que não sofre esse bloqueio.

Não muda nada da decisão original (confirmação de e-mail obrigatória continua como está) — é só troca de provedor/transporte, registrada aqui em vez de abrir outro ADR, como já estava previsto para o caso de domínio próprio.
