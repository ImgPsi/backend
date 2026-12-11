from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status
from rest_framework.response import Response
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
    TrocarSenhaSerializer,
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
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=CadastroPsicologaSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = CadastroPsicologaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, perfil = serializer.save()
        return Response(serializer.tokens(usuario, perfil), status=status.HTTP_201_CREATED)


class LoginPacienteView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=LoginPacienteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = LoginPacienteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(serializer.tokens())


class CadastroPacienteView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=CadastroPacienteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = CadastroPacienteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, paciente = serializer.save()
        return Response(serializer.tokens(usuario, paciente), status=status.HTTP_201_CREATED)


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
    permission_classes = [permissions.AllowAny]

    @extend_schema(request=AtivarConviteSerializer, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        serializer = AtivarConviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario, paciente = serializer.save()
        return Response(serializer.tokens(usuario, paciente))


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
