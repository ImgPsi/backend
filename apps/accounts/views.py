from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError

from .models import Paciente
from .permissions import EhPaciente, EhPsicologa
from .serializers import (
    AtivarConviteSerializer,
    CadastroPacienteSerializer,
    CadastroPsicologaSerializer,
    LoginPacienteSerializer,
    LoginPsicologaSerializer,
    LogoutSerializer,
    ReenviarVerificacaoSerializer,
    TrocarSenhaSerializer,
    VerificarEmailSerializer,
    iniciar_verificacao_de_email,
)

# As views usam APIView puro (não GenericAPIView) porque a resposta
# (`.tokens()`) não é a mesma coisa que o serializer de entrada — por isso
# cada uma documenta a resposta à mão com `@extend_schema` para o Swagger
# em /api/docs não ficar sem corpo de resposta.


class LoginPsicologaView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginPsicologaSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = LoginPsicologaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.tokens())


class CadastroPsicologaView(APIView):
    """
    Não loga automaticamente: a conta nasce com `email_verificado=False`
    e só vira utilizável depois de confirmar o e-mail (ver
    `VerificarEmailView`) — por isso a resposta aqui não tem tokens.
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(request=CadastroPsicologaSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = CadastroPsicologaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, perfil = serializer.save()
        iniciar_verificacao_de_email(usuario)
        return Response(
            {
                "detail": "Conta criada! Enviamos um link de confirmação para o seu e-mail.",
                "email": usuario.email,
                "psicologa": {"slug": perfil.slug},
            },
            status=status.HTTP_201_CREATED,
        )


class LoginPacienteView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginPacienteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = LoginPacienteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.tokens())


class CadastroPacienteView(APIView):
    """Mesma regra de `CadastroPsicologaView`: sem login automático antes de confirmar o e-mail."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(request=CadastroPacienteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = CadastroPacienteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, paciente = serializer.save()
        iniciar_verificacao_de_email(usuario)
        return Response(
            {
                "detail": "Conta criada! Enviamos um link de confirmação para o seu e-mail.",
                "email": usuario.email,
                "paciente": {"nome": paciente.nome},
                "psicologa": {"slug": paciente.psicologa.slug},
            },
            status=status.HTTP_201_CREATED,
        )


class ConviteInfoView(APIView):
    """
    `GET /api/auth/paciente/convite/<codigo>/` — dados para a tela de convite
    (`/convite/:codigo` no frontend) mostrar quem convidou, antes de o
    paciente criar a senha. Sem dado sensível: só o necessário para a tela.
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request, codigo):
        try:
            paciente = Paciente.objects.select_related("psicologa").get(convite_codigo=codigo, ativo=False)
        except Paciente.DoesNotExist:
            return Response({"detail": "Convite inválido ou já utilizado."}, status=status.HTTP_404_NOT_FOUND)
        return Response(
            {
                "paciente": {"nome": paciente.nome, "email": paciente.email},
                "psicologa": {"nomeCompleto": paciente.psicologa.nome_completo, "crp": paciente.psicologa.crp},
            }
        )


class AtivarConviteView(APIView):
    """
    Se a conta já existia e já tinha o e-mail confirmado antes (ex.:
    reativação de um acesso desativado), loga direto — já houve prova de
    posse do e-mail. Senão, mesma regra do cadastro: sem tokens até
    confirmar.
    """

    permission_classes = [permissions.AllowAny]

    @extend_schema(request=AtivarConviteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = AtivarConviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, paciente = serializer.save()
        if usuario.email_verificado:
            return Response(serializer.tokens(usuario, paciente))
        iniciar_verificacao_de_email(usuario)
        return Response(
            {
                "detail": "Acesso criado! Enviamos um link de confirmação para o seu e-mail.",
                "email": usuario.email,
                "psicologa": {"slug": paciente.psicologa.slug},
            }
        )


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=LogoutSerializer, responses={204: None})
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            serializer.save()
        except TokenError:
            return Response({"detail": "Token inválido ou já expirado."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class TrocarSenhaView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=TrocarSenhaSerializer, responses={204: None})
    def post(self, request):
        serializer = TrocarSenhaSerializer(data=request.data, context={"usuario": request.user})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeuPerfilPsicologaView(APIView):
    """`GET /api/auth/psicologa/perfil/` — rehidrata o estado de login no frontend."""

    permission_classes = [EhPsicologa]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        perfil = request.user.perfil_psicologa
        return Response(
            {
                "id": perfil.id,
                "nomeCompleto": perfil.nome_completo,
                "email": request.user.email,
                "crp": perfil.crp,
                "slug": perfil.slug,
            }
        )


class MeuPerfilPacienteView(APIView):
    """`GET /api/auth/paciente/perfil/` — rehidrata o estado de login no frontend."""

    permission_classes = [EhPaciente]

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        paciente = request.user.perfil_paciente
        return Response(
            {
                "id": paciente.id,
                "nome": paciente.nome,
                "email": request.user.email,
                "psiId": paciente.psicologa_id,
            }
        )


class VerificarEmailView(APIView):
    """`POST /api/auth/verificar-email/` — confirma e já devolve tokens (ver docstring do serializer)."""

    permission_classes = [permissions.AllowAny]

    @extend_schema(request=VerificarEmailSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = VerificarEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = serializer.save()
        return Response(serializer.tokens(usuario))


class ReenviarVerificacaoView(APIView):
    """
    `POST /api/auth/reenviar-verificacao/` — limitado por IP
    (`DEFAULT_THROTTLE_RATES["reenviar-verificacao"]` em
    `config/settings.py`) pra não virar um jeito de mandar e-mail em
    massa pra qualquer endereço.
    """

    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "reenviar-verificacao"

    @extend_schema(request=ReenviarVerificacaoSerializer, responses={204: None})
    def post(self, request):
        serializer = ReenviarVerificacaoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(status=status.HTTP_204_NO_CONTENT)
