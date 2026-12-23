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
    usuario = Usuario.objects.create_user(email="isabela@exemplo.com", password="demo123", email_verificado=True)
    return PerfilPsicologa.objects.create(
        usuario=usuario,
        nome_completo="Isabela Maria Gomes",
        cpf="123.456.789-09",
        crp="02/123456",
        slug="isabela-maria",
    )


@pytest.fixture
def paciente_ativo(db, psicologa):
    usuario = Usuario.objects.create_user(email="rafael@exemplo.com", password="demo123", email_verificado=True)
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
                "cpf": "987.654.321-00",
                "crp": "02/999999",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["psicologa"]["slug"] == "ana-paula-silva"
        assert "access" not in resp.data
        assert resp.data["email"] == "ana@exemplo.com"
        assert Usuario.objects.get(email="ana@exemplo.com").email_verificado is False

    def test_cadastro_email_duplicado(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Outra Pessoa",
                "email": "isabela@exemplo.com",
                "cpf": "987.654.321-00",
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
                "cpf": "987.654.321-00",
                "crp": "inválido",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_cadastro_crp_duplicado(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Outra Pessoa",
                "email": "outra@exemplo.com",
                "cpf": "987.654.321-00",
                "crp": psicologa.crp,
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "crp" in resp.data

    def test_cadastro_cpf_fora_do_formato(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Ana Paula Silva",
                "email": "ana3@exemplo.com",
                "cpf": "123",
                "crp": "02/888888",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "cpf" in resp.data

    def test_cadastro_cpf_com_digito_verificador_errado(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Ana Paula Silva",
                "email": "ana4@exemplo.com",
                # Formato certo, mesma quantidade de números, mas dígito verificador inválido.
                "cpf": "111.222.333-44",
                "crp": "02/777777",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "cpf" in resp.data

    def test_cadastro_cpf_duplicado(self, api, psicologa):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Outra Pessoa",
                "email": "outra2@exemplo.com",
                "cpf": psicologa.cpf,
                "crp": "02/666666",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "cpf" in resp.data

    def test_cadastro_aceita_cpf_so_com_numeros(self, api, db):
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Ana Paula Silva",
                "email": "ana5@exemplo.com",
                "cpf": "98765432100",
                "crp": "02/555444",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201

    def test_cadastro_gera_slugs_unicos(self, api, db):
        dados = {"nome_completo": "Joana Pereira", "senha": "senha123"}
        primeiro = api.post(
            "/api/auth/psicologa/cadastro/",
            {**dados, "email": "joana1@exemplo.com", "cpf": "987.654.321-00", "crp": "02/222222"},
            format="json",
        )
        segundo = api.post(
            "/api/auth/psicologa/cadastro/",
            {**dados, "email": "joana2@exemplo.com", "cpf": "135.792.468-28", "crp": "02/222223"},
            format="json",
        )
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
        assert "access" not in resp.data
        assert Usuario.objects.get(email="luiza@exemplo.com").email_verificado is False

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

    def test_cadastro_cpf_invalido(self, api, psicologa):
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "isabela-maria",
                "nome": "Luiza Fernandes",
                "cpf": "111.222.333-44",
                "nascimento": "1990-09-30",
                "telefone": "(81) 97777-2222",
                "email": "luiza@exemplo.com",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert "cpf" in resp.data

    def test_cadastro_cpf_duplicado_na_mesma_psicologa(self, api, paciente_ativo):
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "isabela-maria",
                "nome": "Outro Paciente",
                "cpf": paciente_ativo.cpf,
                "nascimento": "1990-09-30",
                "telefone": "(81) 97777-2222",
                "email": "outro-paciente@exemplo.com",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_cadastro_mesmo_cpf_em_psicologas_diferentes_e_permitido(self, api, paciente_ativo, db):
        """O mesmo CPF pode ser paciente de psicólogas diferentes — a duplicidade é só por psicóloga."""
        outra_usuaria = Usuario.objects.create_user(email="outra-psi@exemplo.com", password="demo123")
        PerfilPsicologa.objects.create(
            usuario=outra_usuaria,
            nome_completo="Outra Psicóloga",
            cpf="987.654.321-00",
            crp="02/777888",
            slug="outra-psicologa",
        )
        resp = api.post(
            "/api/auth/paciente/cadastro/",
            {
                "slug": "outra-psicologa",
                "nome": "Rafael Almeida",
                "cpf": paciente_ativo.cpf,
                "nascimento": "1998-04-12",
                "telefone": "(81) 98888-1111",
                "email": "rafael2@exemplo.com",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201


class TestConvite:
    def test_ativar_convite_ok_e_nao_pode_reusar(self, api, paciente_convite):
        resp = api.post(
            "/api/auth/paciente/convite/ativar/", {"codigo": "convite-carlos", "senha": "novaSenha1"}, format="json"
        )
        assert resp.status_code == 200
        assert resp.data["psicologa"]["slug"] == "isabela-maria"
        assert "access" not in resp.data
        paciente_convite.refresh_from_db()
        assert paciente_convite.ativo is True
        assert paciente_convite.convite_codigo is None
        assert paciente_convite.usuario.email_verificado is False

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


class TestVerificacaoEmail:
    """Fase 1 — confirmação de e-mail obrigatória antes do login (ver CHANGELOG)."""

    def _token_valido(self, usuario):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        from apps.accounts.tokens import gerador_token_verificacao

        uid = urlsafe_base64_encode(force_bytes(usuario.pk))
        return uid, gerador_token_verificacao.make_token(usuario)

    def test_login_bloqueado_antes_de_confirmar(self, api, db):
        usuario = Usuario.objects.create_user(email="sem-confirmar@exemplo.com", password="demo123")
        PerfilPsicologa.objects.create(
            usuario=usuario, nome_completo="Sem Confirmar", cpf="000.000.000-00", crp="02/555555", slug="sem-confirmar"
        )
        resp = api.post(
            "/api/auth/psicologa/login/",
            {"email": "sem-confirmar@exemplo.com", "senha": "demo123"},
            format="json",
        )
        assert resp.status_code == 400
        assert resp.data["codigo"][0] == "email_nao_verificado"

    def test_cadastro_dispara_envio_e_verificar_libera_login(self, api, db, monkeypatch):
        enviados = []
        monkeypatch.setattr(
            "apps.accounts.emails.enviar_email",
            lambda destinatario, assunto, html: enviados.append(destinatario) or True,
        )
        resp = api.post(
            "/api/auth/psicologa/cadastro/",
            {
                "nome_completo": "Marina Alves",
                "email": "marina@exemplo.com",
                "cpf": "135.792.468-28",
                "crp": "02/333333",
                "senha": "senha123",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert enviados == ["marina@exemplo.com"]

        usuario = Usuario.objects.get(email="marina@exemplo.com")
        login_antes = api.post(
            "/api/auth/psicologa/login/", {"email": "marina@exemplo.com", "senha": "senha123"}, format="json"
        )
        assert login_antes.status_code == 400

        uid, token = self._token_valido(usuario)
        verificar = api.post("/api/auth/verificar-email/", {"uid": uid, "token": token}, format="json")
        assert verificar.status_code == 200
        assert "access" in verificar.data
        assert verificar.data["email"] == "marina@exemplo.com"
        assert verificar.data["psicologa"]["slug"] == "marina-alves"
        usuario.refresh_from_db()
        assert usuario.email_verificado is True

        login_depois = api.post(
            "/api/auth/psicologa/login/", {"email": "marina@exemplo.com", "senha": "senha123"}, format="json"
        )
        assert login_depois.status_code == 200

    def test_verificar_email_token_invalido(self, api, psicologa):
        uid, _ = self._token_valido(psicologa.usuario)
        resp = api.post("/api/auth/verificar-email/", {"uid": uid, "token": "token-invalido"}, format="json")
        assert resp.status_code == 400

    def test_verificar_email_uid_invalido(self, api, db):
        resp = api.post("/api/auth/verificar-email/", {"uid": "lixo-invalido", "token": "qualquer"}, format="json")
        assert resp.status_code == 400

    def test_token_nao_pode_ser_reusado_apos_confirmar(self, api, db):
        usuario = Usuario.objects.create_user(email="repete@exemplo.com", password="demo123")
        PerfilPsicologa.objects.create(
            usuario=usuario, nome_completo="Repete", cpf="000.000.000-00", crp="02/444444", slug="repete"
        )
        uid, token = self._token_valido(usuario)
        primeira = api.post("/api/auth/verificar-email/", {"uid": uid, "token": token}, format="json")
        assert primeira.status_code == 200

        segunda = api.post("/api/auth/verificar-email/", {"uid": uid, "token": token}, format="json")
        assert segunda.status_code == 400

    def test_reenviar_verificacao_nao_revela_se_email_existe(self, api, db, monkeypatch):
        enviados = []
        monkeypatch.setattr(
            "apps.accounts.emails.enviar_email",
            lambda destinatario, assunto, html: enviados.append(destinatario) or True,
        )
        resp_existe = api.post(
            "/api/auth/reenviar-verificacao/", {"email": "naoexiste@exemplo.com"}, format="json"
        )
        assert resp_existe.status_code == 204
        assert enviados == []  # e-mail não cadastrado: não dispara, mas a resposta é a mesma

    def test_reenviar_verificacao_para_email_pendente_envia_de_novo(self, api, db, monkeypatch):
        enviados = []
        monkeypatch.setattr(
            "apps.accounts.emails.enviar_email",
            lambda destinatario, assunto, html: enviados.append(destinatario) or True,
        )
        Usuario.objects.create_user(email="pendente@exemplo.com", password="demo123")
        resp = api.post("/api/auth/reenviar-verificacao/", {"email": "pendente@exemplo.com"}, format="json")
        assert resp.status_code == 204
        assert enviados == ["pendente@exemplo.com"]

    def test_reenviar_verificacao_ja_confirmado_nao_envia(self, api, psicologa, monkeypatch):
        enviados = []
        monkeypatch.setattr(
            "apps.accounts.emails.enviar_email",
            lambda destinatario, assunto, html: enviados.append(destinatario) or True,
        )
        resp = api.post("/api/auth/reenviar-verificacao/", {"email": "isabela@exemplo.com"}, format="json")
        assert resp.status_code == 204
        assert enviados == []

    def test_reenviar_verificacao_tem_limite_de_taxa(self, api, db):
        # Usa a taxa real configurada (`DEFAULT_THROTTLE_RATES`, hoje "3/hour") em vez de
        # sobrescrever via `settings`: `ScopedRateThrottle.THROTTLE_RATES` é lido uma vez
        # na importação do módulo, então um `override_settings` no meio do teste não
        # altera a taxa já usada pela classe.
        from django.core.cache import cache

        cache.clear()  # outros testes já chamaram este endpoint; isola a contagem do throttle
        Usuario.objects.create_user(email="limite@exemplo.com", password="demo123")
        for _ in range(3):
            resp = api.post("/api/auth/reenviar-verificacao/", {"email": "limite@exemplo.com"}, format="json")
            assert resp.status_code == 204
        bloqueado = api.post("/api/auth/reenviar-verificacao/", {"email": "limite@exemplo.com"}, format="json")
        assert bloqueado.status_code == 429
