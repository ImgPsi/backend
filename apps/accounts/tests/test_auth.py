"""
Testes da Fase 1 (login e autenticação) — ver critérios de pronto em
`docs/fases/01-login.md`.
"""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Paciente, PerfilPsicologa, Usuario


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def psicologa(db):
    usuario = Usuario.objects.create_user(email="isabela@exemplo.com", password="demo123")
    return PerfilPsicologa.objects.create(
        usuario=usuario,
        nome_completo="Isabela Maria Gomes",
        cpf="123.456.789-09",
        crp="02/123456",
        slug="isabela-maria",
    )


@pytest.fixture
def paciente_ativo(db, psicologa):
    usuario = Usuario.objects.create_user(email="rafael@exemplo.com", password="demo123")
    return Paciente.objects.create(
        usuario=usuario,
        psicologa=psicologa,
        nome="Rafael Almeida",
        cpf="529.982.247-25",
        nascimento="1998-04-12",
        telefone="(81) 98888-1111",
        email="rafael@exemplo.com",
        ativo=True,
    )


@pytest.fixture
def paciente_convite(db, psicologa):
    return Paciente.objects.create(
        psicologa=psicologa,
        nome="Carlos Souza",
        cpf="390.533.447-05",
        nascimento="2009-02-03",
        telefone="(81) 96666-3333",
        email="carlos@exemplo.com",
        convite_codigo="convite-carlos",
        ativo=False,
    )


class TestLoginPsicologa:
    def test_login_certo(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        assert resp.status_code == 200
        assert "access" in resp.data and "refresh" in resp.data
        assert resp.data["psicologa"]["slug"] == "isabela-maria"

    def test_login_senha_errada(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "errada"}, format="json"
        )
        assert resp.status_code == 400

    def test_login_email_inexistente(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/login/", {"email": "ninguem@exemplo.com", "senha": "demo123"}, format="json"
        )
        assert resp.status_code == 400

    def test_paciente_nao_entra_pela_rota_de_psicologa(self, api, paciente_ativo):
        resp = api.post(
            "/api/auth/psicologa/login/", {"email": "rafael@exemplo.com", "senha": "demo123"}, format="json"
        )
        assert resp.status_code == 400


class TestCadastroPsicologa:
    def test_cadastro_ok(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Ana Paula Silva",
                "email": "ana@exemplo.com",
                "cpf": "111.222.333-44",
                "crp": "02/999999",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["psicologa"]["slug"] == "ana-paula-silva"
        assert "access" in resp.data

    def test_cadastro_email_duplicado(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Outra Pessoa",
                "email": "isabela@exemplo.com",
                "cpf": "000.000.000-00",
                "crp": "02/111111",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_cadastro_crp_invalido(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Ana Paula Silva",
                "email": "ana2@exemplo.com",
                "cpf": "111.222.333-44",
                "crp": "inválido",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_cadastro_gera_slugs_unicos(self, api, db):
        dados = {
            "nome_completo": "Joana Pereira",
            "cpf": "111.222.333-44",
            "crp": "02/222222",
            "senha": "senha123",
        }
        primeiro = api.post("/api/auth/psicologa/cadastro/", {**dados, "email": "joana1@exemplo.com"}, format="json")
        segundo = api.post("/api/auth/psicologa/cadastro/", {**dados, "email": "joana2@exemplo.com"}, format="json")
        assert primeiro.status_code == 201 and segundo.status_code == 201
        assert primeiro.data["psicologa"]["slug"] == "joana-pereira"
        assert segundo.data["psicologa"]["slug"] == "joana-pereira-2"


class TestLoginPaciente:
    def test_login_certo(self, api, paciente_ativo):
        resp = api.post(
            "/api/auth/paciente/login/",
            {"slug": "isabela-maria", "email": "rafael@exemplo.com", "senha": "demo123"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["paciente"]["nome"] == "Rafael Almeida"
        assert resp.data["psicologa"]["slug"] == "isabela-maria"

    def test_login_paciente_inativo_falha(self, api, paciente_convite):
        resp = api.post(
            "/api/auth/paciente/login/",
            {"slug": "isabela-maria", "email": "carlos@exemplo.com", "senha": "qualquer"},
            format="json",
        )
        assert resp.status_code == 400

    def test_login_slug_errado_falha(self, api, paciente_ativo):
        resp = api.post(
            "/api/auth/paciente/login/",
            {"slug": "nao-existe", "email": "rafael@exemplo.com", "senha": "demo123"},
            format="json",
        )
        assert resp.status_code == 400

    def test_psicologa_nao_entra_pela_rota_de_paciente(self, api, psicologa):
        resp = api.post(
            "/api/auth/paciente/login/",
            {"slug": "isabela-maria", "email": "isabela@exemplo.com", "senha": "demo123"},
            format="json",
        )
        assert resp.status_code == 400


class TestCadastroPaciente:
    def test_cadastro_ok(self, api, psicologa):
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "isabela-maria",
                "nome": "Luiza Fernandes",
                "cpf": "111.444.777-35",
                "nascimento": "1990-09-30",
                "telefone": "(81) 97777-2222",
                "email": "luiza@exemplo.com",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["paciente"]["nome"] == "Luiza Fernandes"
        assert resp.data["psicologa"]["slug"] == "isabela-maria"

    def test_cadastro_email_duplicado(self, api, paciente_ativo):
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "isabela-maria",
                "nome": "Rafael Almeida",
                "cpf": "529.982.247-25",
                "nascimento": "1998-04-12",
                "telefone": "(81) 98888-1111",
                "email": "rafael@exemplo.com",
                "senha": "demo123",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_cadastro_psicologa_inexistente(self, api, db):
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "nao-existe",
                "nome": "Luiza Fernandes",
                "cpf": "111.444.777-35",
                "nascimento": "1990-09-30",
                "telefone": "(81) 97777-2222",
                "email": "luiza@exemplo.com",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400


class TestConvite:
    def test_ativar_convite_ok_e_nao_pode_reusar(self, api, paciente_convite):
        resp = api.post(
            "/api/auth/paciente/convite/ativar/", {"codigo": "convite-carlos", "senha": "novaSenha1"}, format="json"
        )
        assert resp.status_code == 200
        assert resp.data["psicologa"]["slug"] == "isabela-maria"
        paciente_convite.refresh_from_db()
        assert paciente_convite.ativo is True
        assert paciente_convite.convite_codigo is None

        resp2 = api.post(
            "/api/auth/paciente/convite/ativar/", {"codigo": "convite-carlos", "senha": "outraSenha"}, format="json"
        )
        assert resp2.status_code == 400

    def test_convite_invalido(self, api, db):
        resp = api.post(
            "/api/auth/paciente/convite/ativar/", {"codigo": "nao-existe", "senha": "novaSenha1"}, format="json"
        )
        assert resp.status_code == 400


class TestConviteInfo:
    def test_info_convite_valido(self, api, paciente_convite):
        resp = api.get("/api/auth/paciente/convite/convite-carlos/")
        assert resp.status_code == 200
        assert resp.data["paciente"]["nome"] == "Carlos Souza"
        assert resp.data["psicologa"]["nomeCompleto"] == "Isabela Maria Gomes"

    def test_info_convite_invalido(self, api, db):
        resp = api.get("/api/auth/paciente/convite/nao-existe/")
        assert resp.status_code == 404

    def test_info_convite_ja_usado(self, api, paciente_ativo):
        resp = api.get("/api/auth/paciente/convite/qualquer-coisa/")
        assert resp.status_code == 404


class TestRefreshELogout:
    def test_refresh(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        resp = api.post("/api/auth/refresh/", {"refresh": login.data["refresh"]}, format="json")
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_refresh_token_invalido(self, api, db):
        resp = api.post("/api/auth/refresh/", {"refresh": "token-invalido"}, format="json")
        assert resp.status_code == 401

    def test_logout_invalida_refresh_token(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.post("/api/auth/logout/", {"refresh": login.data["refresh"]}, format="json")
        assert resp.status_code == 204

        # tentar reusar o refresh token depois do logout deve falhar
        resp2 = api.post("/api/auth/refresh/", {"refresh": login.data["refresh"]}, format="json")
        assert resp2.status_code == 401

    def test_logout_exige_autenticacao(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        resp = api.post("/api/auth/logout/", {"refresh": login.data["refresh"]}, format="json")
        assert resp.status_code == 401


class TestAcessoCruzado:
    """Paciente numa rota de psicóloga (e vice-versa) tem que ser barrado."""

    def test_paciente_nao_acessa_perfil_de_psicologa(self, api, paciente_ativo):
        login = api.post(
            "/api/auth/paciente/login/",
            {"slug": "isabela-maria", "email": "rafael@exemplo.com", "senha": "demo123"},
            format="json",
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.get("/api/auth/psicologa/perfil/")
        assert resp.status_code == 403

    def test_psicologa_nao_acessa_perfil_de_paciente(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.get("/api/auth/paciente/perfil/")
        assert resp.status_code == 403

    def test_sem_token_e_barrado(self, api, db):
        resp = api.get("/api/auth/psicologa/perfil/")
        assert resp.status_code == 401

    def test_psicologa_acessa_o_proprio_perfil(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.get("/api/auth/psicologa/perfil/")
        assert resp.status_code == 200
        assert resp.data["slug"] == "isabela-maria"


class TestTrocarSenha:
    def test_trocar_senha_ok(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.post("/api/auth/senha/", {"atual": "demo123", "nova": "novaSenha1"}, format="json")
        assert resp.status_code == 204

        novo_login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "novaSenha1"}, format="json"
        )
        assert novo_login.status_code == 200

    def test_trocar_senha_atual_errada(self, api, psicologa):
        login = api.post(
            "/api/auth/psicologa/login/", {"email": "isabela@exemplo.com", "senha": "demo123"}, format="json"
        )
        api.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        resp = api.post("/api/auth/senha/", {"atual": "errada", "nova": "novaSenha1"}, format="json")
        assert resp.status_code == 400
