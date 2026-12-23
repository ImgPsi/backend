"""
Token de confirmação de e-mail — Fase 1 (ver `docs/fases/01-login.md`).

Reaproveita a mesma mecânica (testada e madura) que o Django usa para
"esqueci minha senha" (`PasswordResetTokenGenerator`): não guarda nada em
banco, o token em si já carrega a prova de validade e expira sozinho
(`PASSWORD_RESET_TIMEOUT` em `config/settings.py`, hoje o padrão do
Django — 3 dias).

A diferença para o gerador padrão: o hash também depende de
`email_verificado` (e da senha). Assim, assim que o e-mail é confirmado
(ou a senha muda), qualquer link antigo (reenviado, ou clicado duas
vezes) para de bater com o hash atual e vira "inválido" sozinho — sem
precisar guardar/invalidar nada à mão.
"""

from django.contrib.auth.tokens import PasswordResetTokenGenerator


class VerificacaoEmailTokenGenerator(PasswordResetTokenGenerator):
    def _make_hash_value(self, usuario, timestamp):
        return f"{usuario.pk}{usuario.password}{usuario.email_verificado}{timestamp}{usuario.email}"


gerador_token_verificacao = VerificacaoEmailTokenGenerator()
