"""Camada de dados: todas as consultas usam parâmetros (nunca concatenação)."""
import sqlite3

from . import regras
from .db import get_db


class ConflitoHorario(Exception):
    """Já existe um agendamento do usuário nesta data e hora."""


def _agora_texto():
    return regras.agora().isoformat(timespec="seconds")


# ------------------------------------------------------------------ usuários
def criar_usuario(nome, email, senha_hash):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO Usuario (nome, email, senha_hash, criado_em) VALUES (?, ?, ?, ?)",
        (nome, email, senha_hash, _agora_texto()),
    )
    db.commit()
    return cursor.lastrowid


def buscar_usuario(id_usuario):
    return get_db().execute(
        "SELECT * FROM Usuario WHERE id_usuario = ?", (id_usuario,)
    ).fetchone()


def buscar_usuario_por_email(email):
    return get_db().execute(
        "SELECT * FROM Usuario WHERE email = ?", (email,)
    ).fetchone()


# ------------------------------------------------------------------ clientes
def obter_ou_criar_cliente(id_usuario, nome, telefone):
    """Reaproveita o cliente pelo telefone; cria se ainda não existir."""
    db = get_db()
    existente = db.execute(
        "SELECT id_cliente FROM Cliente WHERE id_usuario = ? AND telefone = ?",
        (id_usuario, telefone),
    ).fetchone()
    if existente:
        return existente["id_cliente"]
    cursor = db.execute(
        "INSERT INTO Cliente (nome, telefone, id_usuario, criado_em) VALUES (?, ?, ?, ?)",
        (nome, telefone, id_usuario, _agora_texto()),
    )
    return cursor.lastrowid


# -------------------------------------------------------------- agendamentos
def buscar_conflito(id_usuario, data_hora):
    """Retorna o agendamento já marcado na mesma data e hora, se houver."""
    return get_db().execute(
        """SELECT a.data_hora, a.canal, c.nome
             FROM Agendamento a JOIN Cliente c ON c.id_cliente = a.id_cliente
            WHERE a.id_usuario = ? AND a.data_hora = ?""",
        (id_usuario, data_hora),
    ).fetchone()


def criar_agendamento(id_usuario, nome, telefone, servico, canal, data_hora):
    """Grava cliente e agendamento juntos; nada é gravado se houver conflito."""
    db = get_db()
    try:
        id_cliente = obter_ou_criar_cliente(id_usuario, nome, telefone)
        cursor = db.execute(
            """INSERT INTO Agendamento
                   (data_hora, servico, canal, status, id_cliente, id_usuario, criado_em)
               VALUES (?, ?, ?, 'marcado', ?, ?, ?)""",
            (data_hora, servico, canal, id_cliente, id_usuario, _agora_texto()),
        )
        db.commit()
    except sqlite3.IntegrityError as erro:
        db.rollback()
        raise ConflitoHorario() from erro
    return cursor.lastrowid


def listar_dia(id_usuario, dia_iso):
    return get_db().execute(
        """SELECT a.id_agendamento, a.data_hora, a.servico, a.canal, a.status,
                  c.nome, c.telefone
             FROM Agendamento a JOIN Cliente c ON c.id_cliente = a.id_cliente
            WHERE a.id_usuario = ? AND substr(a.data_hora, 1, 10) = ?
            ORDER BY a.data_hora""",
        (id_usuario, dia_iso),
    ).fetchall()


def obter_agendamento(id_usuario, id_agendamento):
    """Só devolve o agendamento se ele pertencer ao usuário informado."""
    return get_db().execute(
        """SELECT a.id_agendamento, a.data_hora, a.servico, a.canal, a.status,
                  c.nome, c.telefone
             FROM Agendamento a JOIN Cliente c ON c.id_cliente = a.id_cliente
            WHERE a.id_agendamento = ? AND a.id_usuario = ?""",
        (id_agendamento, id_usuario),
    ).fetchone()


def atualizar_status(id_usuario, id_agendamento, status):
    db = get_db()
    db.execute(
        "UPDATE Agendamento SET status = ? WHERE id_agendamento = ? AND id_usuario = ?",
        (status, id_agendamento, id_usuario),
    )
    db.commit()


def contar_por_status(id_usuario, dia_iso):
    """Quantidade de horários do dia agrupada por status."""
    linhas = get_db().execute(
        """SELECT status, COUNT(*) AS total
             FROM Agendamento
            WHERE id_usuario = ? AND substr(data_hora, 1, 10) = ?
            GROUP BY status""",
        (id_usuario, dia_iso),
    ).fetchall()
    return {linha["status"]: linha["total"] for linha in linhas}
