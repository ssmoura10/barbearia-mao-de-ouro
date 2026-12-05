import sqlite3

from app import auth

from .conftest import SENHA, entrar, pegar_csrf


def test_login_correto_leva_a_agenda(client):
    resposta = entrar(client)
    assert resposta.status_code == 302 and resposta.headers["Location"].endswith("/agenda")


def test_senha_errada_mensagem_generica(client):
    resposta = entrar(client, senha="errada")
    assert resposta.status_code == 401
    assert auth.MSG_ERRO in resposta.get_data(as_text=True)


def test_email_inexistente_mesma_mensagem(client):
    a = entrar(client, email="naoexiste@exemplo.com").get_data(as_text=True)
    assert auth.MSG_ERRO in a


def test_bloqueio_apos_cinco_falhas(client):
    for _ in range(5):
        entrar(client, senha="errada")
    resposta = entrar(client, senha=SENHA)  # mesmo com senha certa, está bloqueado
    assert resposta.status_code == 429
    assert auth.MSG_BLOQUEIO in resposta.get_data(as_text=True)


def test_bloqueio_expira(client, monkeypatch):
    for _ in range(5):
        entrar(client, senha="errada")
    monkeypatch.setattr(auth, "agora_ts", lambda: __import__("time").time() + 16 * 60)
    assert entrar(client).status_code == 302


def test_rotas_exigem_login(client):
    for caminho in ("/agenda", "/novo"):
        resposta = client.get(caminho)
        assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]


def test_sair_encerra_sessao(logado):
    token = pegar_csrf(logado, "/agenda")
    assert logado.post("/sair", data={"_csrf": token}).status_code == 302
    assert logado.get("/agenda").status_code == 302


def test_post_sem_csrf_e_recusado(client):
    resposta = client.post("/entrar", data={"email": "jackson@exemplo.com", "senha": SENHA})
    assert resposta.status_code == 400


def test_senha_guardada_com_hash(app):
    conexao = sqlite3.connect(app.config["DATABASE"])
    (hash_senha,) = conexao.execute("SELECT senha_hash FROM Usuario WHERE email = 'jackson@exemplo.com'").fetchone()
    assert hash_senha.startswith("scrypt:") and SENHA not in hash_senha


def test_cookie_e_cabecalhos_de_seguranca(client):
    resposta = client.get("/entrar")
    assert "frame-ancestors 'none'" in resposta.headers["Content-Security-Policy"]
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["Cache-Control"] == "no-store"
    cookie = " ".join(resposta.headers.getlist("Set-Cookie"))
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
