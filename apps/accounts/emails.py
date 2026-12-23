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


def enviar_verificacao_email(usuario, *, uid: str, token: str) -> bool:
    link = f"{settings.FRONTEND_URL}/verificar-email/{uid}/{token}"
    html = (
        "<p>Olá!</p>"
        "<p>Confirme seu e-mail no ImgPsi clicando no link abaixo:</p>"
        f'<p><a href="{link}">{link}</a></p>'
        "<p>O link expira em alguns dias. Se você não criou uma conta no ImgPsi, "
        "pode ignorar este e-mail.</p>"
    )
    return enviar_email(usuario.email, "Confirme seu e-mail — ImgPsi", html)
