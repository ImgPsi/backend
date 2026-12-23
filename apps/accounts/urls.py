from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    path("psicologa/cadastro/", views.CadastroPsicologaView.as_view(), name="psicologa-cadastro"),
    path("psicologa/login/", views.LoginPsicologaView.as_view(), name="psicologa-login"),
    path("psicologa/perfil/", views.MeuPerfilPsicologaView.as_view(), name="psicologa-perfil"),
    path("paciente/login/", views.LoginPacienteView.as_view(), name="paciente-login"),
    path("paciente/cadastro/", views.CadastroPacienteView.as_view(), name="paciente-cadastro"),
    # "ativar/" tem que vir antes de "<str:codigo>/", senão o código "ativar"
    # casaria com o padrão genérico primeiro e nunca chegaria nesta view.
    path("paciente/convite/ativar/", views.AtivarConviteView.as_view(), name="paciente-convite-ativar"),
    path("paciente/convite/<str:codigo>/", views.ConviteInfoView.as_view(), name="paciente-convite-info"),
    path("paciente/perfil/", views.MeuPerfilPacienteView.as_view(), name="paciente-perfil"),
    path("verificar-email/", views.VerificarEmailView.as_view(), name="verificar-email"),
    path("reenviar-verificacao/", views.ReenviarVerificacaoView.as_view(), name="reenviar-verificacao"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("senha/", views.TrocarSenhaView.as_view(), name="trocar-senha"),
]
