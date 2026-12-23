"""
Serializers de autenticação (Fase 1).

Cada fluxo de login/cadastro monta os tokens JWT com claims próprios —
`tipo`, `psi_id`, `paciente_id` — espelhando o tipo `Login` do frontend
(`frontend/src/app/data/models.ts`), para o Angular conseguir reconstruir
o estado de login só decodificando o access token, sem outra chamada.
"""

import re

from django.contrib.auth import authenticate
from django.db.models import F, Value
from django.db.models.functions import Replace
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Paciente, PerfilPsicologa, Usuario
from .tokens import gerador_token_verificacao

CRP_RE = re.compile(r"^\d{2}/\d{4,6}$")
# Aceita com ou sem pontuação (000.000.000-00 ou só os 11 dígitos) — a
# pontuação em si é descartada logo depois, ver `_validar_formato_cpf`.
CPF_RE = re.compile(r"^\d{3}\.?\d{3}\.?\d{3}-?\d{2}$")


def _normalizar_cpf(valor: str) -> str:
    return re.sub(r"\D", "", valor or "")


def _cpf_valido(cpf: str) -> bool:
    """
    Confere os dois dígitos verificadores pelo algoritmo oficial da
    Receita Federal. O formato sozinho (`CPF_RE`) não pega um CPF como
    "111.111.111-11": mesma quantidade de dígitos, formato certo, mas
    matematicamente inválido (e mesmo assim um erro comum de digitação,
    tipo repetir o mesmo número).
    """
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    def _digito_verificador(parcial: str) -> str:
        peso = len(parcial) + 1
        soma = sum(int(digito) * (peso - indice) for indice, digito in enumerate(parcial))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    return cpf[-2:] == _digito_verificador(cpf[:9]) + _digito_verificador(cpf[:10])


def _validar_formato_cpf(valor: str) -> str:
    """
    Levanta `ValidationError` se o CPF não bater no formato ou nos
    dígitos verificadores. Devolve só os dígitos (sem pontuação), que é
    o que passa a ser gravado — ver `_cpf_em_uso` para a comparação
    contra CPF antigo que ainda esteja salvo formatado (ex.: `seed_demo`).
    """
    valor = (valor or "").strip()
    if not CPF_RE.match(valor):
        raise serializers.ValidationError("CPF no formato 000.000.000-00 (ou só os números).")
    cpf = _normalizar_cpf(valor)
    if not _cpf_valido(cpf):
        raise serializers.ValidationError("CPF inválido — confira os números digitados.")
    return cpf


def _cpf_em_uso(queryset, cpf: str) -> bool:
    """Compara ignorando pontuação, pra pegar duplicata mesmo contra um CPF salvo formatado."""
    sem_pontuacao = queryset.annotate(
        cpf_normalizado=Replace(
            Replace(Replace(F("cpf"), Value("."), Value("")), Value("-"), Value("")), Value(" "), Value("")
        )
    )
    return sem_pontuacao.filter(cpf_normalizado=cpf).exists()


def _tokens_para(usuario: Usuario, claims: dict) -> dict:
    refresh = RefreshToken.for_user(usuario)
    for chave, valor in claims.items():
        refresh[chave] = valor
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


def _exigir_email_verificado(usuario: Usuario) -> None:
    if not usuario.email_verificado:
        raise serializers.ValidationError(
            {"detail": "Confirme seu e-mail antes de entrar.", "codigo": "email_nao_verificado"}
        )


def iniciar_verificacao_de_email(usuario: Usuario) -> None:
    """
    Gera o link de uso único e dispara o e-mail (melhor esforço — ver
    `emails.enviar_email`). Chamado logo após criar a conta (cadastro de
    psicóloga/paciente, ativação de convite) e por
    `ReenviarVerificacaoSerializer`.
    """
    # Import local: evita puxar a dependência `requests` em todo lugar que importa este módulo.
    from .emails import enviar_verificacao_email

    uid = urlsafe_base64_encode(force_bytes(usuario.pk))
    token = gerador_token_verificacao.make_token(usuario)
    enviar_verificacao_email(usuario, uid=uid, token=token)


def _resumo_psicologa(psicologa: PerfilPsicologa) -> dict:
    """
    Incluído em toda resposta de login/cadastro de paciente — o frontend
    usa isso para manter um registro local da psicóloga sob o mesmo id
    real da API (ver `Store.garantirPsicologaLocal` no frontend), já que
    o paciente não tem outro jeito de saber o `nomeCompleto`/`slug` dela.
    """
    return {"id": psicologa.id, "nomeCompleto": psicologa.nome_completo, "slug": psicologa.slug, "crp": psicologa.crp}


# ---------------------------------------------------------------------------
# Psicóloga
# ---------------------------------------------------------------------------
class LoginPsicologaSerializer(serializers.Serializer):
    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, dados):
        usuario = authenticate(email=dados["email"].strip().lower(), password=dados["senha"])
        if usuario is None or not hasattr(usuario, "perfil_psicologa"):
            raise serializers.ValidationError("E-mail ou senha incorretos.")
        _exigir_email_verificado(usuario)
        dados["usuario"] = usuario
        return dados

    def tokens(self) -> dict:
        usuario: Usuario = self.validated_data["usuario"]
        perfil = usuario.perfil_psicologa
        return {
            **_tokens_para(usuario, {"tipo": "psicologa", "psi_id": perfil.id}),
            "psicologa": {"id": perfil.id, "nomeCompleto": perfil.nome_completo, "slug": perfil.slug},
        }


class CadastroPsicologaSerializer(serializers.Serializer):
    nome_completo = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    cpf = serializers.CharField(max_length=14)
    crp = serializers.CharField(max_length=20)
    senha = serializers.CharField(min_length=6, write_only=True, trim_whitespace=False)

    def validate_nome_completo(self, valor):
        if len(valor.strip().split()) < 2:
            raise serializers.ValidationError("Informe o nome completo.")
        return valor.strip()

    def validate_email(self, valor):
        valor = valor.strip().lower()
        if Usuario.objects.filter(email=valor).exists():
            raise serializers.ValidationError("Já existe uma conta com esse e-mail.")
        return valor

    def validate_cpf(self, valor):
        cpf = _validar_formato_cpf(valor)
        if _cpf_em_uso(PerfilPsicologa.objects.all(), cpf):
            raise serializers.ValidationError("Já existe uma conta com esse CPF.")
        return cpf

    def validate_crp(self, valor):
        valor = valor.strip()
        if not CRP_RE.match(valor):
            raise serializers.ValidationError("CRP no formato região/número (ex.: 02/123456).")
        if PerfilPsicologa.objects.filter(crp=valor).exists():
            raise serializers.ValidationError("Já existe uma conta com esse CRP.")
        return valor

    def create(self, dados) -> tuple[Usuario, PerfilPsicologa]:
        slug_base = slugify(dados["nome_completo"]) or "psicologa"
        slug = slug_base
        n = 2
        while PerfilPsicologa.objects.filter(slug=slug).exists():
            slug = f"{slug_base}-{n}"
            n += 1
        usuario = Usuario.objects.create_user(email=dados["email"], password=dados["senha"])
        perfil = PerfilPsicologa.objects.create(
            usuario=usuario,
            nome_completo=dados["nome_completo"],
            cpf=dados["cpf"],
            crp=dados["crp"],
            slug=slug,
        )
        return usuario, perfil

    def tokens(self, usuario: Usuario, perfil: PerfilPsicologa) -> dict:
        return {
            **_tokens_para(usuario, {"tipo": "psicologa", "psi_id": perfil.id}),
            "psicologa": {"id": perfil.id, "nomeCompleto": perfil.nome_completo, "slug": perfil.slug},
        }


# ---------------------------------------------------------------------------
# Paciente
# ---------------------------------------------------------------------------
class LoginPacienteSerializer(serializers.Serializer):
    slug = serializers.SlugField()
    email = serializers.EmailField()
    senha = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, dados):
        try:
            psicologa = PerfilPsicologa.objects.get(slug=dados["slug"])
        except PerfilPsicologa.DoesNotExist:
            raise serializers.ValidationError("Psicóloga não encontrada.")
        usuario = authenticate(email=dados["email"].strip().lower(), password=dados["senha"])
        paciente = getattr(usuario, "perfil_paciente", None) if usuario else None
        if not usuario or not paciente or paciente.psicologa_id != psicologa.id or not paciente.ativo:
            raise serializers.ValidationError("E-mail ou senha incorretos.")
        _exigir_email_verificado(usuario)
        dados["usuario"] = usuario
        dados["paciente"] = paciente
        return dados

    def tokens(self) -> dict:
        usuario: Usuario = self.validated_data["usuario"]
        paciente: Paciente = self.validated_data["paciente"]
        return {
            **_tokens_para(usuario, {"tipo": "paciente", "psi_id": paciente.psicologa_id, "paciente_id": paciente.id}),
            "paciente": {"id": paciente.id, "nome": paciente.nome},
            "psicologa": _resumo_psicologa(paciente.psicologa),
        }


class CadastroPacienteSerializer(serializers.Serializer):
    """Autocadastro feito pelo próprio paciente a partir do blog (`/site/:slug/acesso`)."""

    slug = serializers.SlugField()
    nome = serializers.CharField(max_length=150)
    cpf = serializers.CharField(max_length=14)
    nascimento = serializers.DateField()
    telefone = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    senha = serializers.CharField(min_length=6, write_only=True, trim_whitespace=False)
    responsavel_nome = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    responsavel_cpf = serializers.CharField(max_length=14, required=False, allow_blank=True, default="")

    def validate_cpf(self, valor):
        return _validar_formato_cpf(valor)

    def validate_responsavel_cpf(self, valor):
        # Opcional (só existe quando o paciente é menor) — sem checar duplicidade:
        # o mesmo responsável pode ter mais de um filho cadastrado.
        return _validar_formato_cpf(valor) if valor else valor

    def validate(self, dados):
        try:
            psicologa = PerfilPsicologa.objects.get(slug=dados["slug"])
        except PerfilPsicologa.DoesNotExist:
            raise serializers.ValidationError("Psicóloga não encontrada.")
        email = dados["email"].strip().lower()
        pacientes_ativos = Paciente.objects.filter(psicologa=psicologa, ativo=True)
        if pacientes_ativos.filter(email=email).exists():
            raise serializers.ValidationError('Você já tem cadastro com esse e-mail. Use a opção "Entrar".')
        # Mesmo CPF em duas psicólogas diferentes é normal (a mesma pessoa pode ser
        # paciente de mais de uma profissional) — por isso a checagem é só dentro
        # desta psicóloga, igual à de e-mail logo acima.
        if _cpf_em_uso(pacientes_ativos, dados["cpf"]):
            raise serializers.ValidationError('Você já tem cadastro com esse CPF. Use a opção "Entrar".')
        dados["email"] = email
        dados["psicologa"] = psicologa
        return dados

    def create(self, dados) -> tuple[Usuario, Paciente]:
        usuario = Usuario.objects.create_user(email=dados["email"], password=dados["senha"])
        paciente = Paciente.objects.create(
            usuario=usuario,
            psicologa=dados["psicologa"],
            nome=dados["nome"].strip(),
            cpf=dados["cpf"],
            nascimento=dados["nascimento"],
            telefone=dados["telefone"],
            email=dados["email"],
            responsavel_nome=dados.get("responsavel_nome") or "",
            responsavel_cpf=dados.get("responsavel_cpf") or "",
            ativo=True,
        )
        return usuario, paciente

    def tokens(self, usuario: Usuario, paciente: Paciente) -> dict:
        return {
            **_tokens_para(usuario, {"tipo": "paciente", "psi_id": paciente.psicologa_id, "paciente_id": paciente.id}),
            "paciente": {"id": paciente.id, "nome": paciente.nome},
            "psicologa": _resumo_psicologa(paciente.psicologa),
        }


class AtivarConviteSerializer(serializers.Serializer):
    """
    Primeiro acesso do paciente cadastrado pela própria psicóloga
    (`Store.adicionarPaciente` no frontend — Fase 2 vai expor isso como
    endpoint; por ora o registro "pendente" vem de `seed_demo` ou do
    admin). Aqui só a ativação: criar a senha e, se ainda não existir,
    a conta de login.
    """

    codigo = serializers.CharField()
    senha = serializers.CharField(min_length=6, write_only=True, trim_whitespace=False)

    def validate(self, dados):
        try:
            paciente = Paciente.objects.select_related("psicologa").get(convite_codigo=dados["codigo"], ativo=False)
        except Paciente.DoesNotExist:
            raise serializers.ValidationError("Convite inválido ou já utilizado.")
        dados["paciente"] = paciente
        return dados

    def save(self, **kwargs) -> tuple[Usuario, Paciente]:
        paciente: Paciente = self.validated_data["paciente"]
        senha = self.validated_data["senha"]
        if paciente.usuario_id:
            usuario = paciente.usuario
            usuario.set_password(senha)
            usuario.save(update_fields=["password"])
        else:
            usuario = Usuario.objects.create_user(email=paciente.email, password=senha)
            paciente.usuario = usuario
        paciente.ativo = True
        paciente.convite_codigo = None
        paciente.save(update_fields=["usuario", "ativo", "convite_codigo"])
        return usuario, paciente

    def tokens(self, usuario: Usuario, paciente: Paciente) -> dict:
        return {
            **_tokens_para(usuario, {"tipo": "paciente", "psi_id": paciente.psicologa_id, "paciente_id": paciente.id}),
            "paciente": {"id": paciente.id, "nome": paciente.nome},
            "psicologa": _resumo_psicologa(paciente.psicologa),
        }


# ---------------------------------------------------------------------------
# Confirmação de e-mail
# ---------------------------------------------------------------------------
class VerificarEmailSerializer(serializers.Serializer):
    """
    `POST /api/auth/verificar-email/` — chamado pela tela
    `/verificar-email/:uid/:token` (o link clicado no e-mail aponta pro
    frontend, que só então faz este POST; um `GET` direto no backend
    deixaria o link vulnerável a ser "clicado" sozinho por scanner de
    e-mail corporativo, consumindo o token sem o usuário ver a tela).
    """

    uid = serializers.CharField()
    token = serializers.CharField()

    def validate(self, dados):
        try:
            pk = force_str(urlsafe_base64_decode(dados["uid"]))
            usuario = Usuario.objects.get(pk=pk)
        except (Usuario.DoesNotExist, ValueError, TypeError, OverflowError, UnicodeDecodeError):
            raise serializers.ValidationError("Link de confirmação inválido.")
        if not gerador_token_verificacao.check_token(usuario, dados["token"]):
            raise serializers.ValidationError("Link de confirmação inválido ou expirado.")
        dados["usuario"] = usuario
        return dados

    def save(self, **kwargs) -> Usuario:
        usuario: Usuario = self.validated_data["usuario"]
        if not usuario.email_verificado:
            usuario.email_verificado = True
            usuario.save(update_fields=["email_verificado"])
        return usuario

    def tokens(self, usuario: Usuario) -> dict:
        """
        Confirmar já loga — evita mais uma volta e-mail → tela de login.
        Inclui `email` (os outros `tokens()` não precisam, porque o
        frontend já tem o e-mail digitado no formulário de login/cadastro
        — aqui o único dado de entrada é o link, uid+token).
        """
        if hasattr(usuario, "perfil_psicologa"):
            perfil = usuario.perfil_psicologa
            return {
                **_tokens_para(usuario, {"tipo": "psicologa", "psi_id": perfil.id}),
                "email": usuario.email,
                "psicologa": {"id": perfil.id, "nomeCompleto": perfil.nome_completo, "slug": perfil.slug},
            }
        paciente = usuario.perfil_paciente
        return {
            **_tokens_para(usuario, {"tipo": "paciente", "psi_id": paciente.psicologa_id, "paciente_id": paciente.id}),
            "email": usuario.email,
            "paciente": {"id": paciente.id, "nome": paciente.nome},
            "psicologa": _resumo_psicologa(paciente.psicologa),
        }


class ReenviarVerificacaoSerializer(serializers.Serializer):
    """
    `POST /api/auth/reenviar-verificacao/` — sempre "sucede" (a view
    sempre devolve 204), exista ou não o e-mail e esteja ele verificado
    ou não: não é a essa resposta que cabe revelar se um e-mail tem
    conta no ImgPsi (mesma lógica de qualquer "esqueci minha senha").
    """

    email = serializers.EmailField()

    def save(self, **kwargs) -> None:
        email = self.validated_data["email"].strip().lower()
        usuario = Usuario.objects.filter(email=email, email_verificado=False).first()
        if usuario:
            iniciar_verificacao_de_email(usuario)


# ---------------------------------------------------------------------------
# Comuns
# ---------------------------------------------------------------------------
class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self, **kwargs) -> None:
        token = RefreshToken(self.validated_data["refresh"])
        token.blacklist()


class TrocarSenhaSerializer(serializers.Serializer):
    atual = serializers.CharField(write_only=True, trim_whitespace=False)
    nova = serializers.CharField(min_length=6, write_only=True, trim_whitespace=False)

    def validate(self, dados):
        usuario: Usuario = self.context["usuario"]
        if not usuario.check_password(dados["atual"]):
            raise serializers.ValidationError({"atual": "Senha atual incorreta."})
        return dados

    def save(self, **kwargs) -> None:
        usuario: Usuario = self.context["usuario"]
        usuario.set_password(self.validated_data["nova"])
        usuario.save(update_fields=["password"])
