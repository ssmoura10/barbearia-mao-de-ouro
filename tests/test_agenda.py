import sqlite3

from .conftest import DADOS, criar, entrar, pegar_csrf


def agenda_html(client, dia="2026-12-04"):
    return client.get(f"/agenda?data={dia}").get_data(as_text=True)


def banco(app):
    return sqlite3.connect(app.config["DATABASE"])


def test_registrar_e_ver_na_agenda(logado):
    resposta = criar(logado)
    assert resposta.status_code == 302
    html = agenda_html(logado)
    assert "Cliente Teste" in html and "14:00" in html and "Marcado" in html


def test_agenda_vazia(logado):
    assert "Nenhum horário neste dia." in agenda_html(logado)


def test_agenda_ordenada_por_hora(logado):
    criar(logado, hora="15:00", nome="Depois")
    criar(logado, hora="09:00", nome="Antes")
    html = agenda_html(logado)
    assert html.index("Antes") < html.index("Depois")


def test_horario_ocupado_recusado_com_aviso(logado, app):
    criar(logado)
    resposta = criar(logado, nome="Outro Cliente", telefone="11900000002", canal="whatsapp")
    assert resposta.status_code == 409
    texto = resposta.get_data(as_text=True)
    assert "Horário ocupado" in texto and "Cliente Teste" in texto and "aplicativo" in texto
    (qtd,) = banco(app).execute("SELECT COUNT(*) FROM Agendamento").fetchone()
    assert qtd == 1


def test_cliente_repetido_reaproveita_cadastro(logado, app):
    criar(logado, hora="10:00")
    criar(logado, hora="11:00")
    (qtd,) = banco(app).execute("SELECT COUNT(*) FROM Cliente").fetchone()
    assert qtd == 1


def test_campos_invalidos_voltam_com_erro(logado):
    resposta = criar(logado, nome="", telefone="123", data="99/99/2026", hora="25h", canal="")
    assert resposta.status_code == 400
    texto = resposta.get_data(as_text=True)
    for trecho in ("Informe o nome do cliente.", "Telefone inválido", "Data inválida", "Hora inválida", "Escolha o canal"):
        assert trecho in texto


def test_xss_e_escapado_ou_recusado(logado):
    assert criar(logado, nome="<script>alert(1)</script>").status_code == 400
    criar(logado, servico="Corte &amp; barba", hora="16:00")
    assert "&amp;amp;" in agenda_html(logado)  # exibido como texto, não interpretado


def test_injecao_de_sql_vira_texto(logado, app):
    criar(logado, nome="Robert'); DROP TABLE Cliente;--")
    (qtd,) = banco(app).execute("SELECT COUNT(*) FROM Cliente").fetchone()
    assert qtd == 1
    assert "DROP TABLE" in agenda_html(logado)


def test_confirmar_e_atender(logado):
    criar(logado)
    id_ag = 1
    token = pegar_csrf(logado, "/agenda")
    logado.post(f"/agendamentos/{id_ag}/status", data={"_csrf": token, "status": "confirmado"})
    assert "s-confirmado" in agenda_html(logado)
    logado.post(f"/agendamentos/{id_ag}/status", data={"_csrf": token, "status": "atendido"})
    assert "s-atendido" in agenda_html(logado)


def test_faltou_em_horario_futuro_e_recusado(logado):
    criar(logado)  # 14:00, depois das 11:30 fixas
    token = pegar_csrf(logado, "/agenda")
    resposta = logado.post("/agendamentos/1/status", data={"_csrf": token, "status": "faltou"}, follow_redirects=True)
    assert "Faltou só pode ser marcado em horário passado." in resposta.get_data(as_text=True)
    assert "Marcado" in agenda_html(logado)


def test_faltou_em_horario_passado(logado):
    criar(logado, hora="09:00")
    token = pegar_csrf(logado, "/agenda")
    logado.post("/agendamentos/1/status", data={"_csrf": token, "status": "faltou"})
    assert "Faltou" in agenda_html(logado)


def test_lembrete_whatsapp_so_para_marcado_futuro(logado):
    criar(logado, hora="14:00")
    criar(logado, hora="09:00", nome="Passado", telefone="11900000003")
    html = agenda_html(logado)
    assert html.count("https://wa.me/5511900000001") == 1
    assert "wa.me/5511900000003" not in html


def test_status_invalido_recusado(logado):
    criar(logado)
    token = pegar_csrf(logado, "/agenda")
    resposta = logado.post("/agendamentos/1/status", data={"_csrf": token, "status": "marcado"}, follow_redirects=True)
    assert "Status inválido." in resposta.get_data(as_text=True)


def test_isolamento_entre_usuarios(app):
    a, b = app.test_client(), app.test_client()
    entrar(a)
    criar(a)
    entrar(b, email="outro@exemplo.com")
    assert "Cliente Teste" not in agenda_html(b)
    token = pegar_csrf(b, "/agenda")
    resposta = b.post("/agendamentos/1/status", data={"_csrf": token, "status": "confirmado"})
    assert resposta.status_code == 404
    assert "s-confirmado" not in agenda_html(a)


def test_status_sem_csrf_recusado(logado):
    criar(logado)
    assert logado.post("/agendamentos/1/status", data={"status": "confirmado"}).status_code == 400


def test_navegar_entre_dias_e_data_invalida(logado):
    criar(logado, data="05/12/2026", nome="Amanhã")
    assert "Amanhã" in agenda_html(logado, "2026-12-05")
    assert "Amanhã" not in agenda_html(logado, "2026-12-04")
    assert "Sex, 04/12/2026" in agenda_html(logado, "lixo")  # cai para hoje


def test_pagina_inexistente_tem_mensagem_generica(client):
    resposta = client.get("/nao-existe")
    assert resposta.status_code == 404 and "Página não encontrada." in resposta.get_data(as_text=True)


def test_inicio_redireciona(client, logado):
    assert logado.get("/").headers["Location"].endswith("/agenda")
    assert "/entrar" in client.application.test_client().get("/").headers["Location"]
