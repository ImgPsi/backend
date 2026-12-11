"""
Serializers de autenticação (Fase 1).

Cada fluxo de login/cadastro monta os tokens JWT com claims próprios —
`tipo`, `psi_id`, `paciente_id` — espelhando o tipo `Login` do frontend
(`frontend/src/app/data/models.ts`), para o Angular conseguir reconstruir
o estado de login só decodificando o access token, sem outra chamada.
"""

import re

from django.contrib.auth import authenticate
from django.utils.text import slugify
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Paciente, PerfilPsicologa, Usuario

CRP_RE = re.compile(r"^\d{2}/\d{4,6}$")


def _tokens_para(usuario: Usuario, claims: dict) -> dict:
    refresh = RefreshToken.for_user(usuario)
    for chave, valor in claims.items():
        refresh[chave] = valor
    return {"access": str(refresh.access_token), "refresh": str(refresh)}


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

    def validate_crp(self, valor):
        valor = valor.strip()
        if not CRP_RE.match(valor):
            raise serializers.ValidationError("CRP no formato região/número (ex.: 02/123456).")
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

    def validate(self, dados):
        try:
            psicologa = PerfilPsicologa.objects.get(slug=dados["slug"])
        except PerfilPsicologa.DoesNotExist:
            raise serializers.ValidationError("Psicóloga não encontrada.")
        email = dados["email"].strip().lower()
        if Paciente.objects.filter(psicologa=psicologa, email=email, ativo=True).exists():
            raise serializers.ValidationError('Você já tem cadastro com esse e-mail. Use a opção "Entrar".')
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
