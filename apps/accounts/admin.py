from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Paciente, PerfilPsicologa, Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ("email",)
    list_display = ("email", "is_staff", "is_active", "criado_em")
    search_fields = ("email",)
    readonly_fields = ("criado_em", "last_login")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Permissões", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Datas", {"fields": ("last_login", "criado_em")}),
    )
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)


@admin.register(PerfilPsicologa)
class PerfilPsicologaAdmin(admin.ModelAdmin):
    list_display = ("nome_completo", "slug", "crp", "criado_em")
    search_fields = ("nome_completo", "slug", "crp")


@admin.register(Paciente)
class PacienteAdmin(admin.ModelAdmin):
    list_display = ("nome", "psicologa", "email", "ativo", "criado_em")
    list_filter = ("ativo", "psicologa")
    search_fields = ("nome", "email", "convite_codigo")
