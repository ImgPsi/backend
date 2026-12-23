"""
Envio de e-mail transacional via Brevo (decisão em `CLAUDE.md` → "Stack e
decisões já tomadas"; ver addendum do ADR 0001). Hoje só a confirmação de
cadastro usa isto; quando a Fase 4 (lembretes de agendamento) e as Fases
6/7 (recibo) precisarem mandar e-mail, reaproveitem `enviar_email()` em
vez de duplicar a chamada à API — se isso crescer bastante, vale virar
um app próprio (`apps/notificacoes`), mas não adiantamos essa estrutura
agora.

Importante (ver `.env.example`): diferente do Resend, o Brevo verifica
só o endereço de remetente (não exige domínio próprio) — por isso dá
pra usar `imgpsi.app@gmail.com` como `EMAIL_REMETENTE` direto, depois de
verificá-lo uma vez em Brevo → Senders & IP → Senders. Chamamos a API
HTTP do Brevo (`https://api.brevo.com/v3/smtp/email`) em vez de SMTP
porque o Render bloqueia as portas SMTP (25/465/587) no plano Free — a
API roda por HTTPS (porta 443), que não é bloqueada.
"""

import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

BREVO_ENDPOINT = "https://api.brevo.com/v3/smtp/email"


def enviar_email(destinatario: str, assunto: str, html: str) -> bool:
    """
    "Melhor esforço": uma falha aqui nunca deve derrubar o cadastro/login
    que disparou o e-mail (a conta já foi criada; dá pra reenviar depois
    com `ReenviarVerificacaoView`) — por isso só loga e devolve `False`,
    nunca levanta exceção.
    """
    if not settings.BREVO_API_KEY:
        logger.warning("BREVO_API_KEY não configurada — e-mail para %s não enviado (%s).", destinatario, assunto)
        return False
    try:
        resposta = requests.post(
            BREVO_ENDPOINT,
            json={
                "sender": {"email": settings.EMAIL_REMETENTE},
                "to": [{"email": destinatario}],
                "replyTo": {"email": settings.EMAIL_RESPONDER_PARA},
                "subject": assunto,
                "htmlContent": html,
            },
            headers={
                "api-key": settings.BREVO_API_KEY,
                "Content-Type": "application/json",
            },
            timeout=10,
        )
        resposta.raise_for_status()
        return True
    except requests.RequestException:
        logger.exception("Falha ao enviar e-mail para %s (%s).", destinatario, assunto)
        return False


def _primeiro_nome(usuario) -> str:
    """
    O `usuario` de uma verificação pode ser tanto uma psicóloga quanto um
    paciente (ver `CadastroPsicologaView`/`CadastroPacienteView`/
    `AtivarConviteView`) — por isso o nome vem do perfil relacionado, não
    de um campo no próprio `Usuario`. Sem perfil (não deveria acontecer
    fora de teste), cai para string vazia e o template usa uma saudação
    genérica.
    """
    if hasattr(usuario, "perfil_psicologa"):
        nome_completo = usuario.perfil_psicologa.nome_completo
    elif getattr(usuario, "perfil_paciente", None):
        nome_completo = usuario.perfil_paciente.nome
    else:
        return ""
    return nome_completo.split()[0] if nome_completo else ""


def enviar_verificacao_email(usuario, *, uid: str, token: str) -> bool:
    """
    Template aprovado em conversa com a Iasmin (identidade visual roxa do
    ImgPsi — ver mockups de tela no doc de concorrentes). O link de
    verificação (com uid/token) fica só no `href` do botão e do texto
    alternativo — nunca aparece cru na tela, pra não expor o token.
    """
    link = f"{settings.FRONTEND_URL}/verificar-email/{uid}/{token}"
    primeiro_nome = _primeiro_nome(usuario)
    saudacao = f"Confirme seu acesso, {primeiro_nome}" if primeiro_nome else "Confirme seu acesso"

    html = f"""\
<div style="background:#FAF9FC; padding:32px 16px; font-family:'Poppins',Helvetica,Arial,sans-serif;">
  <div style="max-width:420px; margin:0 auto; background:#FFFFFF; border-radius:16px; overflow:hidden; border:1px solid #E8E4F3;">

    <div style="background:#7C3AED; padding:28px 24px 44px; text-align:center;">
      <span style="font-weight:600; font-size:20px; color:#FFFFFF; letter-spacing:0.2px;">ImgPsi</span>
    </div>

    <div style="margin:-28px 20px 0; background:#FFFFFF; border-radius:12px; box-shadow:0 4px 16px rgba(124,58,237,0.12); padding:28px 24px;">
      <h1 style="font-weight:600; font-size:19px; color:#21182B; text-align:center; margin:0 0 6px;">{saudacao}</h1>
      <p style="font-family:Helvetica,Arial,sans-serif; font-size:14px; line-height:1.6; color:#5E5566; text-align:center; margin:0 0 22px;">
        Falta só um passo para seu blog, sua agenda e seus pacientes ficarem organizados num só lugar.
      </p>

      <div style="text-align:center; margin-bottom:18px;">
        <a href="{link}" style="display:inline-block; background:#7C3AED; color:#FFFFFF; font-size:14px; font-weight:500; text-decoration:none; padding:12px 28px; border-radius:999px;">Confirmar meu e-mail</a>
      </div>

      <p style="font-family:Helvetica,Arial,sans-serif; font-size:12px; color:#9089A0; text-align:center; line-height:1.6; margin:0 0 18px;">
        O link expira em alguns dias. Se o botão não funcionar, <a href="{link}" style="color:#6D28D9; text-decoration:underline;">clique aqui</a>.
      </p>

      <div style="border-top:1px solid #EFEBF7; padding-top:14px;">
        <p style="font-family:Helvetica,Arial,sans-serif; font-size:12px; color:#9089A0; text-align:center; margin:0;">
          Não foi você? Pode ignorar este e-mail.
        </p>
      </div>
    </div>

    <div style="padding:20px 24px; text-align:center;">
      <p style="font-family:Helvetica,Arial,sans-serif; font-size:11px; color:#B3ABC0; margin:0 0 4px;">
        Dúvidas? Responda este e-mail ou fale com <a href="mailto:{settings.EMAIL_RESPONDER_PARA}" style="color:#6D28D9; text-decoration:none;">{settings.EMAIL_RESPONDER_PARA}</a>
      </p>
      <p style="font-family:Helvetica,Arial,sans-serif; font-size:11px; color:#C8C1D4; margin:0;">ImgPsi · feito para psicólogos no Brasil</p>
    </div>
  </div>
</div>"""
    return enviar_email(usuario.email, "Confirme seu e-mail — ImgPsi", html)
