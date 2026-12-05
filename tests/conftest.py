import re
from datetime import datetime

import pytest

from app import auth, create_app, regras, repositorio
from werkzeug.security import generate_password_hash

AGORA = datetime(2026, 12, 4, 11, 30)  # sexta-feira, 11h30 (horário fixo nos testes)
SENHA = "senha-de-teste-123"


@pytest.fixture(autouse=True)
def relogio_fixo(monkeypatch):
    monkeypatch.setattr(regras, "agora", lambda: AGORA)
    auth.zerar_tentativas()
    yield
    auth.zerar_tentativas()


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "teste.db"),
            "SECRET_KEY": "chave-de-teste",
            "SESSION_COOKIE_SECURE": False,
        }
    )
    with app.app_context():
        repositorio.criar_usuario("Jackson Teste", "jackson@exemplo.com", generate_password_hash(SENHA))
        repositorio.criar_usuario("Outro Barbeiro", "outro@exemplo.com", generate_password_hash(SENHA))
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def pegar_csrf(client, caminho="/entrar"):
    html = client.get(caminho).get_data(as_text=True)
    return re.search(r'name="_csrf" value="([0-9a-f]+)"', html).group(1)


def entrar(client, email="jackson@exemplo.com", senha=SENHA):
    token = pegar_csrf(client)
    return client.post("/entrar", data={"_csrf": token, "email": email, "senha": senha})


@pytest.fixture
def logado(client):
    resposta = entrar(client)
    assert resposta.status_code == 302
    return client


DADOS = {
    "nome": "Cliente Teste",
    "telefone": "(11) 90000-0001",
    "servico": "Corte",
    "data": "04/12/2026",
    "hora": "14:00",
    "canal": "aplicativo",
}


def criar(client, **mudancas):
    token = pegar_csrf(client, "/novo")
    return client.post("/novo", data={"_csrf": token, **DADOS, **mudancas})
