from rest_framework.permissions import BasePermission


class EhPsicologa(BasePermission):
    """Autoriza só quem fez login como psicóloga (tem `perfil_psicologa`)."""

    message = "Esta rota é exclusiva da psicóloga."

    def has_permission(self, request, view) -> bool:
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and hasattr(usuario, "perfil_psicologa"))


class EhPaciente(BasePermission):
    """Autoriza só quem fez login como paciente (tem `perfil_paciente`)."""

    message = "Esta rota é exclusiva do paciente."

    def has_permission(self, request, view) -> bool:
        usuario = request.user
        return bool(usuario and usuario.is_authenticated and hasattr(usuario, "perfil_paciente"))
