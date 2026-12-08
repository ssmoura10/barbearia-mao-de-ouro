"""Telas e operações da agenda: consultar o dia, registrar horário e atualizar status."""
from datetime import date, timedelta

from flask import Blueprint, current_app, abort, flash, g, redirect, render_template, request, url_for

from . import regras, repositorio
from .auth import login_required

bp = Blueprint("agenda", __name__)


@bp.route("/")
def inicio():
    destino = "agenda.agenda" if g.usuario else "auth.entrar"
    return redirect(url_for(destino))


def _dia_pedido():
    try:
        return date.fromisoformat(request.args.get("data", ""))
    except ValueError:
        return regras.agora().date()


@bp.route("/agenda")
@login_required
def agenda():
    dia = _dia_pedido()
    referencia = regras.agora()
    itens = []
    for linha in repositorio.listar_dia(g.usuario["id_usuario"], dia.isoformat()):
        acoes = regras.acoes_disponiveis(linha["status"], linha["data_hora"], referencia)
        itens.append(
            {
                "id": linha["id_agendamento"],
                "hora": linha["data_hora"][11:16],
                "nome": linha["nome"],
                "servico": linha["servico"],
                "canal": regras.ROTULO_CANAL[linha["canal"]],
                "status": linha["status"],
                "status_rotulo": regras.ROTULO_STATUS[linha["status"]],
                "acoes": acoes,
                "link_lembrete": regras.link_whatsapp(
                    linha["telefone"], linha["nome"], linha["servico"], linha["data_hora"],
                    current_app.config["ENDERECO_BARBEARIA"],
                )
                if "lembrar" in acoes
                else None,
            }
        )
    return render_template(
        "agenda.html",
        itens=itens,
        dia=dia,
        rotulo_dia=regras.rotulo_dia(dia),
        anterior=(dia - timedelta(days=1)).isoformat(),
        seguinte=(dia + timedelta(days=1)).isoformat(),
        rotulos=regras.ROTULO_STATUS,
    )


@bp.route("/resumo")
@login_required
def resumo():
    dia = _dia_pedido()
    contagem = repositorio.contar_por_status(g.usuario["id_usuario"], dia.isoformat())
    linhas = [(rotulo, contagem.get(chave, 0)) for chave, rotulo in regras.ROTULO_STATUS.items()]
    return render_template(
        "resumo.html",
        dia=dia,
        rotulo_dia=regras.rotulo_dia(dia),
        atendidos=contagem.get("atendido", 0),
        total=sum(contagem.values()),
        linhas=linhas,
        endereco=current_app.config["ENDERECO_BARBEARIA"],
        anterior=(dia - timedelta(days=1)).isoformat(),
        seguinte=(dia + timedelta(days=1)).isoformat(),
    )


def _formulario_novo(valores=None, erros=None, aviso=None, codigo=200):
    resposta = render_template(
        "novo.html", valores=valores or {}, erros=erros or {}, aviso=aviso
    )
    return resposta, codigo


@bp.route("/novo", methods=("GET", "POST"))
@login_required
def novo():
    if request.method == "GET":
        return _formulario_novo({"data": regras.data_br(_dia_pedido())})

    campos = ("nome", "telefone", "servico", "data", "hora", "canal")
    valores = {campo: request.form.get(campo, "").strip() for campo in campos}
    erros = {}

    nome, erro = regras.validar_texto(valores["nome"], "o nome do cliente", 60)
    if erro:
        erros["nome"] = erro
    telefone, erro = regras.validar_telefone(valores["telefone"])
    if erro:
        erros["telefone"] = erro
    servico, erro = regras.validar_texto(valores["servico"], "o serviço", 40)
    if erro:
        erros["servico"] = erro
    dia, erro = regras.validar_data(valores["data"])
    if erro:
        erros["data"] = erro
    hora, erro = regras.validar_hora(valores["hora"])
    if erro:
        erros["hora"] = erro
    canal, erro = regras.validar_canal(valores["canal"])
    if erro:
        erros["canal"] = erro

    if erros:
        return _formulario_novo(valores, erros, codigo=400)

    data_hora = f"{dia.isoformat()} {hora}"
    uid = g.usuario["id_usuario"]

    conflito = repositorio.buscar_conflito(uid, data_hora)
    aviso = None
    if conflito:
        aviso = (
            f"Horário ocupado: {conflito['nome']}, às {regras.hora_curta(hora)}, "
            f"canal {regras.ROTULO_CANAL[conflito['canal']].lower()}. Escolha outro horário."
        )
    else:
        try:
            repositorio.criar_agendamento(uid, nome, telefone, servico, canal, data_hora)
        except repositorio.ConflitoHorario:
            aviso = "Horário ocupado. Escolha outro horário."
    if aviso:
        return _formulario_novo(valores, {"hora": "Este horário já está ocupado."}, aviso, 409)

    flash(f"Horário registrado: {nome}, às {regras.hora_curta(hora)}.", "ok")
    return redirect(url_for("agenda.agenda", data=dia.isoformat()))


@bp.route("/agendamentos/<int:id_agendamento>/status", methods=("POST",))
@login_required
def status(id_agendamento):
    agendamento = repositorio.obter_agendamento(g.usuario["id_usuario"], id_agendamento)
    if agendamento is None:
        abort(404)  # não revela se o registro existe para outro usuário

    novo_status = request.form.get("status", "")
    erro = regras.validar_transicao(novo_status, agendamento["data_hora"], regras.agora())
    if erro:
        flash(erro, "aviso")
    else:
        repositorio.atualizar_status(g.usuario["id_usuario"], id_agendamento, novo_status)
        flash(
            f"Status atualizado: {agendamento['nome']}, {regras.ROTULO_STATUS[novo_status]}.",
            "ok",
        )
    return redirect(url_for("agenda.agenda", data=agendamento["data_hora"][:10]))
