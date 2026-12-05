"""Autenticação: login, sessão, encerramento de acesso e limite de tentativas."""
import functools
import time

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from . import repositorio

bp = Blueprint("auth", __name__)

MAX_FALHAS = 5
JANELA_SEGUNDOS = 15 * 60
BLOQUEIO_SEGUNDOS = 15 * 60

MSG_ERRO = "E-mail ou senha inválidos. Confira os dados e tente de novo."
MSG_BLOQUEIO = "Muitas tentativas. Aguarde 15 minutos para tentar de novo."

# Hash de uma senha qualquer: é conferido quando o e-mail não existe, para o
# tempo de resposta não revelar se o e-mail está cadastrado.
_HASH_FALSO = generate_password_hash("senha-falsa-para-igualar-o-tempo")

# e-mail -> {"falhas": [instantes], "ate": instante do fim do bloqueio}
_estado = {}


def agora_ts():
    return time.time()


def zerar_tentativas():
    _estado.clear()


def bloqueado(email):
    info = _estado.get(email)
    return bool(info and info["ate"] > agora_ts())


def registrar_falha(email):
    agora = agora_ts()
    info = _estado.setdefault(email, {"falhas": [], "ate": 0})
    info["falhas"] = [t for t in info["falhas"] if t > agora - JANELA_SEGUNDOS]
    info["falhas"].append(agora)
    if len(info["falhas"]) >= MAX_FALHAS:
        info["ate"] = agora + BLOQUEIO_SEGUNDOS
        info["falhas"] = []


def login_required(view):
    @functools.wraps(view)
    def envolvida(*args, **kwargs):
        if g.usuario is None:
            return redirect(url_for("auth.entrar"))
        return view(*args, **kwargs)

    return envolvida


@bp.before_app_request
def carregar_usuario():
    id_usuario = session.get("id_usuario")
    g.usuario = repositorio.buscar_usuario(id_usuario) if id_usuario else None


@bp.route("/entrar", methods=("GET", "POST"))
def entrar():
    if request.method == "GET":
        return render_template("entrar.html", email="")

    email = request.form.get("email", "").strip().lower()[:120]
    senha = request.form.get("senha", "")[:200]

    if bloqueado(email):
        flash(MSG_BLOQUEIO, "erro")
        return render_template("entrar.html", email=email), 429

    usuario = repositorio.buscar_usuario_por_email(email)
    hash_senha = usuario["senha_hash"] if usuario else _HASH_FALSO
    senha_ok = check_password_hash(hash_senha, senha)

    if usuario and senha_ok:
        session.clear()  # nova sessão a cada login
        session["id_usuario"] = usuario["id_usuario"]
        session.permanent = True
        return redirect(url_for("agenda.agenda"))

    registrar_falha(email)
    flash(MSG_BLOQUEIO if bloqueado(email) else MSG_ERRO, "erro")
    return render_template("entrar.html", email=email), 401


@bp.route("/sair", methods=("POST",))
def sair():
    session.clear()
    return redirect(url_for("auth.entrar"))
