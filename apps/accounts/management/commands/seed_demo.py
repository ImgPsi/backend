from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Paciente, PerfilPsicologa, Usuario


class Command(BaseCommand):
    help = (
        "Cria os acessos de demonstração usados pelo frontend "
        "(isabela@exemplo.com / rafael@exemplo.com / convite-carlos), "
        "para testar o login real sem precisar passar pelo cadastro."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        if Usuario.objects.filter(email="isabela@exemplo.com").exists():
            self.stdout.write("Dados de demonstração já existem — nada a fazer.")
            return

        usuario_psi = Usuario.objects.create_user(
            email="isabela@exemplo.com", password="demo123", email_verificado=True
        )
        psicologa = PerfilPsicologa.objects.create(
            usuario=usuario_psi,
            nome_completo="Isabela Maria Gomes",
            cpf="123.456.789-09",
            crp="02/123456",
            slug="isabela-maria",
        )

        usuario_pac = Usuario.objects.create_user(
            email="rafael@exemplo.com", password="demo123", email_verificado=True
        )
        Paciente.objects.create(
            usuario=usuario_pac,
            psicologa=psicologa,
            nome="Rafael Almeida",
            cpf="529.982.247-25",
            nascimento="1998-04-12",
            telefone="(81) 98888-1111",
            email="rafael@exemplo.com",
            ativo=True,
        )

        Paciente.objects.create(
            psicologa=psicologa,
            nome="Carlos Souza",
            cpf="390.533.447-05",
            nascimento="2009-02-03",
            telefone="(81) 96666-3333",
            email="carlos@exemplo.com",
            responsavel_nome="Marta Souza",
            responsavel_cpf="286.255.878-87",
            convite_codigo="convite-carlos",
            ativo=False,
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Dados de demonstração criados:\n"
                "  Psicóloga — isabela@exemplo.com / demo123 (slug: isabela-maria)\n"
                "  Paciente  — rafael@exemplo.com / demo123\n"
                "  Convite pendente — código 'convite-carlos'"
            )
        )
