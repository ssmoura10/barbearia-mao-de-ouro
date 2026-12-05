"""Conexão com o SQLite e criação das tabelas."""
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS Usuario (
    id_usuario  INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT NOT NULL,
    email       TEXT NOT NULL UNIQUE,
    senha_hash  TEXT NOT NULL,
    criado_em   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS Cliente (
    id_cliente  INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT NOT NULL,
    telefone    TEXT NOT NULL,
    id_usuario  INTEGER NOT NULL REFERENCES Usuario (id_usuario),
    criado_em   TEXT NOT NULL,
    UNIQUE (id_usuario, telefone)
);

CREATE TABLE IF NOT EXISTS Agendamento (
    id_agendamento INTEGER PRIMARY KEY AUTOINCREMENT,
    data_hora      TEXT NOT NULL,
    servico        TEXT NOT NULL,
    canal          TEXT NOT NULL CHECK (canal IN ('aplicativo', 'whatsapp', 'chegada')),
    status         TEXT NOT NULL DEFAULT 'marcado'
                   CHECK (status IN ('marcado', 'confirmado', 'atendido', 'faltou')),
    id_cliente     INTEGER NOT NULL REFERENCES Cliente (id_cliente),
    id_usuario     INTEGER NOT NULL REFERENCES Usuario (id_usuario),
    criado_em      TEXT NOT NULL,
    UNIQUE (id_usuario, data_hora)
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_erro=None):
    conexao = g.pop("db", None)
    if conexao is not None:
        conexao.close()


def init_db():
    conexao = get_db()
    conexao.executescript(SCHEMA)
    conexao.commit()
