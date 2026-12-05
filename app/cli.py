"""Comandos de administração: criar usuário e carregar dados fictícios."""
import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from . import regras, repositorio

DEMO = (
    ("10:00", "Cliente Teste 1", "11900000001", "Corte", "whatsapp", "atendido"),
    ("11:00", "Cliente Teste 2", "11900000002", "Barba", "aplicativo", "confirmado"),
    ("14:00", "Cliente Exemplo", "11900000003", "Corte", "aplicativo", "marcado"),
    ("15:00", "Cliente Teste 3", "11900000004", "Corte", "chegada", "marcado"),
)


@click.command("criar-usuario")
@click.option("--nome", prompt="Nome")
@click.option("--email", prompt="E-mail")
@click.password_option("--senha", prompt="Senha", confirmation_prompt=True)
@with_appcontext
def criar_usuario(nome, email, senha):
    """Cria o usuário que acessa a agenda. A senha é guardada somente como hash."""
    email = email.strip().lower()
    if "@" not in email or len(email) > 120:
        raise click.UsageError("E-mail inválido.")
    if len(senha) < 8:
        raise click.UsageError("A senha precisa ter pelo menos 8 caracteres.")
    if repositorio.buscar_usuario_por_email(email):
        raise click.UsageError("Já existe um usuário com este e-mail.")
    repositorio.criar_usuario(nome.strip(), email, generate_password_hash(senha))
    click.echo("Usuário criado.")


@click.command("dados-demo")
@click.option("--email", prompt="E-mail do usuário")
@with_appcontext
def dados_demo(email):
    """Cria quatro agendamentos fictícios para hoje, úteis nos testes de usabilidade."""
    usuario = repositorio.buscar_usuario_por_email(email.strip().lower())
    if usuario is None:
        raise click.UsageError("Usuário não encontrado.")
    hoje = regras.agora().date().isoformat()
    criados = 0
    for hora, nome, telefone, servico, canal, status in DEMO:
        data_hora = f"{hoje} {hora}"
        if repositorio.buscar_conflito(usuario["id_usuario"], data_hora):
            continue
        id_agendamento = repositorio.criar_agendamento(
            usuario["id_usuario"], nome, telefone, servico, canal, data_hora
        )
        if status != "marcado":
            repositorio.atualizar_status(usuario["id_usuario"], id_agendamento, status)
        criados += 1
    click.echo(f"{criados} agendamentos fictícios criados.")
