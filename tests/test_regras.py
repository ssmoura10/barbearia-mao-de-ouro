from datetime import date, datetime

import pytest

from app import regras

AGORA = datetime(2026, 12, 4, 11, 30)


def test_telefone_aceita_formatos_comuns():
    assert regras.validar_telefone("(11) 90000-0001") == ("11900000001", None)
    assert regras.validar_telefone("+55 11 90000-0001") == ("11900000001", None)
    assert regras.validar_telefone("1133334444") == ("1133334444", None)


@pytest.mark.parametrize("valor", ["", "123", "11800000001", "0190000000", "abc", None])
def test_telefone_recusa_invalidos(valor):
    numero, erro = regras.validar_telefone(valor)
    assert numero is None and erro


@pytest.mark.parametrize("valor,esperado", [("14", "14:00"), ("14h", "14:00"), ("14:00", "14:00"), ("14h30", "14:30"), ("9", "09:00")])
def test_hora_formatos(valor, esperado):
    assert regras.validar_hora(valor) == (esperado, None)


@pytest.mark.parametrize("valor", ["", "25:00", "14:60", "abc", "14:5"])
def test_hora_invalida(valor):
    assert regras.validar_hora(valor)[1]


def test_data():
    assert regras.validar_data("04/12/2026") == (date(2026, 12, 4), None)
    assert regras.validar_data("31/02/2026")[1]
    assert regras.validar_data("2026-12-04")[1]


def test_texto_obrigatorio_tamanho_e_sinais():
    assert regras.validar_texto("  Ana  ", "o nome", 10) == ("Ana", None)
    assert regras.validar_texto("", "o nome", 10)[1] == "Informe o nome."
    assert regras.validar_texto("a" * 11, "o nome", 10)[1]
    assert regras.validar_texto("<b>", "o nome", 10)[1]


def test_canal():
    assert regras.validar_canal("whatsapp") == ("whatsapp", None)
    assert regras.validar_canal("telegrama")[1] == "Escolha o canal."


def test_faltou_so_em_horario_passado():
    assert regras.validar_transicao("faltou", "2026-12-04 14:00", AGORA) == "Faltou só pode ser marcado em horário passado."
    assert regras.validar_transicao("faltou", "2026-12-04 10:00", AGORA) is None
    assert regras.validar_transicao("confirmado", "2026-12-04 14:00", AGORA) is None
    assert regras.validar_transicao("marcado", "2026-12-04 10:00", AGORA) == "Status inválido."


def test_acoes_por_estado():
    assert regras.acoes_disponiveis("marcado", "2026-12-04 14:00", AGORA) == ["lembrar", "confirmado", "faltou"]
    assert regras.acoes_disponiveis("confirmado", "2026-12-04 14:00", AGORA) == ["atendido", "faltou"]
    assert regras.acoes_disponiveis("marcado", "2026-12-04 10:00", AGORA) == ["atendido", "faltou"]
    assert regras.acoes_disponiveis("atendido", "2026-12-04 10:00", AGORA) == []
    assert regras.acoes_disponiveis("faltou", "2026-12-04 10:00", AGORA) == []


def test_lembrete_so_para_marcado_futuro():
    assert regras.mostra_lembrete("marcado", "2026-12-04 14:00", AGORA)
    assert not regras.mostra_lembrete("confirmado", "2026-12-04 14:00", AGORA)
    assert not regras.mostra_lembrete("marcado", "2026-12-04 10:00", AGORA)


def test_formatos_e_link_whatsapp():
    assert regras.hora_curta("14:00") == "14h" and regras.hora_curta("14:30") == "14h30"
    assert regras.rotulo_dia(date(2026, 12, 4)) == "Sex, 04/12/2026"
    link = regras.link_whatsapp("11900000001", "Ana", "Corte", "2026-12-04 14:00")
    assert link.startswith("https://wa.me/5511900000001?text=")
    assert "Ana" in link and "04%2F12%2F2026" in link and "14h" in link
