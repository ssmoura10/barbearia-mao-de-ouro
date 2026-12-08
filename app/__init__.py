"""Aplicação Flask da Barbearia Mão de Ouro (fábrica da aplicação)."""
import os
import secrets
from datetime import timedelta

from flask import Flask, render_template

from . import agenda, auth, cli, db, seguranca


def _caminho_banco(app):
    """Lê DATABASE_URL (sqlite:///arquivo.db); sem ela, usa instance/agenda.db."""
    url = os.environ.get("DATABASE_URL", "")
    if url.startswith("sqlite:///"):
        return url[len("sqlite:///"):]
    return os.path.join(app.instance_path, "agenda.db")


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        # A chave vem do ambiente; sem ela, usa uma chave temporária (sessões
        # são perdidas quando o servidor reinicia).
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=_caminho_banco(app),
        # Endereço comercial exibido no resumo e na mensagem de lembrete (opcional).
        ENDERECO_BARBEARIA=os.environ.get("ENDERECO_BARBEARIA", "").strip()[:120],
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # Em HTTPS o cookie é Secure. Para testar localmente em HTTP, COOKIE_SEGURO=0.
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SEGURO", "1") != "0",
        # Sessão com duração suficiente para o expediente; expira por inatividade.
        PERMANENT_SESSION_LIFETIME=timedelta(hours=10),
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if config:
        app.config.update(config)

    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    app.teardown_appcontext(db.close_db)
    app.before_request(seguranca.verificar_csrf)
    app.after_request(seguranca.cabecalhos)
    app.jinja_env.globals["csrf_token"] = seguranca.token_csrf

    app.register_blueprint(auth.bp)
    app.register_blueprint(agenda.bp)
    app.cli.add_command(cli.criar_usuario)
    app.cli.add_command(cli.dados_demo)

    def pagina_de_erro(codigo, mensagem):
        def tratar(_erro):
            return render_template("erro.html", codigo=codigo, mensagem=mensagem), codigo

        return tratar

    # Mensagens genéricas: nenhum detalhe técnico chega ao usuário.
    app.register_error_handler(400, pagina_de_erro(400, "Não foi possível concluir a ação. Volte e tente de novo."))
    app.register_error_handler(404, pagina_de_erro(404, "Página não encontrada."))
    app.register_error_handler(405, pagina_de_erro(405, "Ação não permitida."))
    app.register_error_handler(413, pagina_de_erro(413, "Dados grandes demais."))
    app.register_error_handler(500, pagina_de_erro(500, "Algo deu errado. Tente de novo em instantes."))

    with app.app_context():
        db.init_db()

    return app
