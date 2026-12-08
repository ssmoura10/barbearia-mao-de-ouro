from app import regras
from .conftest import criar, pegar_csrf


def _status(client, id_agendamento, novo):
    token = pegar_csrf(client, "/agenda?data=2026-12-04")
    return client.post(f"/agendamentos/{id_agendamento}/status", data={"_csrf": token, "status": novo})


def test_resumo_exige_login(client):
    assert client.get("/resumo").status_code == 302


def test_resumo_conta_atendimentos_do_dia(logado):
    criar(logado, hora="09:00", telefone="(11) 90000-0001")
    criar(logado, hora="10:00", telefone="(11) 90000-0002")
    criar(logado, hora="11:00", telefone="(11) 90000-0003")
    _status(logado, 1, "atendido")
    _status(logado, 2, "faltou")
    html = logado.get("/resumo?data=2026-12-04").get_data(as_text=True)
    assert 'id="total-atendidos">1<' in html
    assert "de 3 horários" in html


def test_resumo_nao_conta_horarios_de_outro_usuario(client, logado):
    criar(logado, hora="09:00")
    _status(logado, 1, "atendido")
    html = logado.get("/resumo?data=2026-12-05").get_data(as_text=True)
    assert 'id="total-atendidos">0<' in html


def test_endereco_aparece_no_resumo_e_no_lembrete(app, logado):
    app.config["ENDERECO_BARBEARIA"] = "Rua Exemplo, 100 - Jardim Teste"
    criar(logado, hora="15:00")
    assert "Rua Exemplo, 100" in logado.get("/resumo?data=2026-12-04").get_data(as_text=True)
    assert "Endere%C3%A7o" in logado.get("/agenda?data=2026-12-04").get_data(as_text=True)


def test_sem_endereco_configurado_nada_e_exibido(logado):
    html = logado.get("/resumo?data=2026-12-04").get_data(as_text=True)
    assert "Endereço da barbearia" not in html


def test_link_whatsapp_com_endereco():
    link = regras.link_whatsapp("11900000001", "Ana", "Corte", "2026-12-04 14:00", "Rua X, 1")
    assert "Rua%20X%2C%201" in link
