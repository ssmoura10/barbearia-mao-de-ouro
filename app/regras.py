"""Regras de negócio do MVP.

Este módulo não depende de Flask nem do banco de dados, o que permite
testar cada regra de forma isolada (testes unitários).
"""
import re
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

FUSO = timezone(timedelta(hours=-3))  # horário de Brasília

CANAIS = ("aplicativo", "whatsapp", "chegada")
STATUS = ("marcado", "confirmado", "atendido", "faltou")
STATUS_ALTERAVEIS = ("confirmado", "atendido", "faltou")

ROTULO_CANAL = {"aplicativo": "Aplicativo", "whatsapp": "WhatsApp", "chegada": "Chegada"}
ROTULO_STATUS = {
    "marcado": "Marcado",
    "confirmado": "Confirmado",
    "atendido": "Atendido",
    "faltou": "Faltou",
}
DIAS_SEMANA = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")


def agora():
    """Data e hora atuais em Brasília (sem fuso explícito)."""
    return datetime.now(FUSO).replace(tzinfo=None)


# ---------------------------------------------------------------- validações
def validar_texto(valor, campo, maximo):
    """Valida texto livre: obrigatório, tamanho máximo e sem os sinais < ou >.

    Retorna (valor_limpo, erro). Se houver erro, valor_limpo é None.
    """
    valor = (valor or "").strip()
    if not valor:
        return None, f"Informe {campo}."
    if len(valor) > maximo or "<" in valor or ">" in valor:
        return None, f"Use até {maximo} letras e números, sem os sinais < ou >."
    return valor, None


def validar_telefone(valor):
    """Aceita telefone brasileiro com DDD (10 ou 11 dígitos), com ou sem 55.

    Retorna (apenas_digitos, erro).
    """
    erro = "Telefone inválido: informe DDD e número."
    digitos = re.sub(r"\D", "", valor or "")
    if len(digitos) in (12, 13) and digitos.startswith("55"):
        digitos = digitos[2:]
    if len(digitos) not in (10, 11):
        return None, erro
    if digitos[0] == "0" or digitos[1] == "0":
        return None, erro
    if len(digitos) == 11 and digitos[2] != "9":
        return None, erro
    return digitos, None


def formatar_telefone(digitos):
    """Formata 11900000001 como (11) 90000-0001."""
    if len(digitos) == 11:
        return f"({digitos[:2]}) {digitos[2:7]}-{digitos[7:]}"
    return f"({digitos[:2]}) {digitos[2:6]}-{digitos[6:]}"


def validar_data(valor):
    """Converte dd/mm/aaaa em date. Retorna (date, erro)."""
    try:
        return datetime.strptime((valor or "").strip(), "%d/%m/%Y").date(), None
    except ValueError:
        return None, "Data inválida. Use dd/mm/aaaa."


def validar_hora(valor):
    """Aceita 14, 14h, 14:00 ou 14h30 e devolve HH:MM. Retorna (hora, erro)."""
    erro = "Hora inválida. Exemplo: 14:00."
    m = re.fullmatch(r"(\d{1,2})(?:\s*[:h]\s*(\d{2})?)?", (valor or "").strip().lower())
    if not m:
        return None, erro
    hora, minuto = int(m.group(1)), int(m.group(2) or 0)
    if hora > 23 or minuto > 59:
        return None, erro
    return f"{hora:02d}:{minuto:02d}", None


def validar_canal(valor):
    """O canal deve ser aplicativo, whatsapp ou chegada."""
    valor = (valor or "").strip().lower()
    if valor not in CANAIS:
        return None, "Escolha o canal."
    return valor, None


# ------------------------------------------------------------------- status
def ja_passou(data_hora, referencia):
    """True se o horário (AAAA-MM-DD HH:MM) é anterior à referência."""
    return datetime.strptime(data_hora, "%Y-%m-%d %H:%M") < referencia


def validar_transicao(novo_status, data_hora, referencia):
    """Regra do RF06: faltou só vale para horário já passado."""
    if novo_status not in STATUS_ALTERAVEIS:
        return "Status inválido."
    if novo_status == "faltou" and not ja_passou(data_hora, referencia):
        return "Faltou só pode ser marcado em horário passado."
    return None


def acoes_disponiveis(status, data_hora, referencia):
    """Lista as ações exibidas em cada cartão da agenda."""
    futuro = not ja_passou(data_hora, referencia)
    if status == "marcado" and futuro:
        return ["lembrar", "confirmado", "faltou"]
    if status in ("marcado", "confirmado"):
        return ["atendido", "faltou"]
    return []


def mostra_lembrete(status, data_hora, referencia):
    return status == "marcado" and not ja_passou(data_hora, referencia)


# ----------------------------------------------------------------- formatos
def hora_curta(hora):
    """14:00 vira 14h e 14:30 vira 14h30."""
    h, m = hora.split(":")
    return f"{int(h)}h" if m == "00" else f"{int(h)}h{m}"


def data_br(dia):
    return dia.strftime("%d/%m/%Y")


def rotulo_dia(dia: date):
    return f"{DIAS_SEMANA[dia.weekday()]}, {data_br(dia)}"


def link_whatsapp(telefone, nome, servico, data_hora, endereco=""):
    """Monta o link do WhatsApp com a mensagem de confirmação pronta."""
    dia = datetime.strptime(data_hora, "%Y-%m-%d %H:%M")
    mensagem = (
        f"Olá, {nome}! Confirmando seu horário na Barbearia Mão de Ouro: "
        f"{servico}, {data_br(dia)} às {hora_curta(data_hora[11:16])}. Pode confirmar?"
    )
    if endereco:
        mensagem += f" Endereço: {endereco}."
    return f"https://wa.me/55{telefone}?text={quote(mensagem, safe='')}"
