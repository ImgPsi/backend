from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils import timezone


class UsuarioManager(BaseUserManager):
    use_in_migrations = True

    def _criar_usuario(self, email, password, **extra_fields):
        if not email:
            raise ValueError("O e-mail é obrigatório.")
        email = self.normalize_email(email)
        usuario = self.model(email=email, **extra_fields)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._criar_usuario(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superusuário precisa de is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superusuário precisa de is_superuser=True.")
        return self._criar_usuario(email, password, **extra_fields)


class Usuario(AbstractBaseUser, PermissionsMixin):
    """
    Conta de login (e-mail + senha), comum à psicóloga e ao paciente.

    O papel (psicóloga ou paciente) não é um campo aqui: é dado pela
    existência do perfil relacionado (`perfil_psicologa` ou
    `perfil_paciente`). Isso evita que o mesmo e-mail tente ter os dois
    papéis sem querer, e mantém a autenticação simples: só e-mail e senha.
    """

    email = models.EmailField("e-mail", unique=True)
    email_verificado = models.BooleanField(
        "e-mail verificado",
        default=False,
        help_text="Confirmado por link enviado ao cadastrar/ativar o acesso — login é bloqueado até isso ser True.",
    )
    is_active = models.BooleanField("ativo", default=True)
    is_staff = models.BooleanField("equipe (admin)", default=False)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    objects = UsuarioManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"

    def __str__(self) -> str:
        return self.email

    @property
    def tipo(self) -> str | None:
        if hasattr(self, "perfil_psicologa"):
            return "psicologa"
        if hasattr(self, "perfil_paciente"):
            return "paciente"
        return None


class PerfilPsicologa(models.Model):
    """
    Dados mínimos da psicóloga para a Fase 1 (login).

    Campos como CNPJ, endereço, foto, horários de atendimento etc. (ver
    `Perfil`/`Atendimento` em `frontend/src/app/data/models.ts`) entram na
    Fase 2 (cadastro completo). O CRP aqui só passa por validação de
    formato — conferir contra o cadastro oficial do Conselho é trabalho
    futuro, citado no `README.md` e em `docs/fases/01-login.md`.
    """

    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name="perfil_psicologa")
    nome_completo = models.CharField("nome completo", max_length=150)
    cpf = models.CharField("CPF", max_length=14)
    crp = models.CharField("CRP", max_length=20)
    slug = models.SlugField("endereço do blog", max_length=60, unique=True)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        verbose_name = "perfil de psicóloga"
        verbose_name_plural = "perfis de psicóloga"
        ordering = ["nome_completo"]

    def __str__(self) -> str:
        return self.nome_completo


class Paciente(models.Model):
    """
    Perfil de paciente, sempre ligado a uma psicóloga.

    `usuario` fica nulo quando o cadastro foi feito pela própria psicóloga
    (ver `convite_codigo`) e o paciente ainda não ativou o próprio acesso.
    CRUD completo de pacientes pela psicóloga (edição, notas de sessão
    etc.) é Fase 2 — aqui só o necessário para login e ativação de convite.
    """

    usuario = models.OneToOneField(
        Usuario, on_delete=models.CASCADE, related_name="perfil_paciente", null=True, blank=True
    )
    psicologa = models.ForeignKey(PerfilPsicologa, on_delete=models.CASCADE, related_name="pacientes")
    nome = models.CharField("nome", max_length=150)
    cpf = models.CharField("CPF", max_length=14)
    nascimento = models.DateField("nascimento")
    telefone = models.CharField("telefone", max_length=20)
    email = models.EmailField("e-mail")
    responsavel_nome = models.CharField("nome do responsável", max_length=150, blank=True)
    responsavel_cpf = models.CharField("CPF do responsável", max_length=14, blank=True)
    convite_codigo = models.CharField("código de convite", max_length=40, blank=True, null=True, unique=True)
    ativo = models.BooleanField("ativo", default=False)
    criado_em = models.DateTimeField("criado em", default=timezone.now)

    class Meta:
        verbose_name = "paciente"
        verbose_name_plural = "pacientes"
        ordering = ["nome"]
        constraints = [
            models.UniqueConstraint(fields=["psicologa", "email"], name="paciente_email_unico_por_psicologa"),
        ]

    def __str__(self) -> str:
        return self.nome
