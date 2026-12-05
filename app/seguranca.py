"""Proteções transversais: token CSRF e cabeçalhos de segurança."""
import hmac
import secrets

from flask import abort, request, session

CSP = (
    "default-src 'self'; img-src 'self'; style-src 'self'; script-src 'self'; "
    "form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
)


def token_csrf():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_hex(16)
    return session["_csrf"]


def verificar_csrf():
    """Toda requisição que altera dados precisa do token da sessão."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        esperado = session.get("_csrf", "")
        enviado = request.form.get("_csrf", "")
        if not esperado or not hmac.compare_digest(esperado, enviado):
            abort(400)


def cabecalhos(resposta):
    resposta.headers["Content-Security-Policy"] = CSP
    resposta.headers["X-Content-Type-Options"] = "nosniff"
    resposta.headers["Referrer-Policy"] = "no-referrer"
    if request.endpoint != "static":
        resposta.headers["Cache-Control"] = "no-store"
    return resposta
