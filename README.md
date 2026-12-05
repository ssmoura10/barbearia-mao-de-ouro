# Barbearia Mão de Ouro – Agenda Única

Sistema web de agenda para uma barbearia da zona leste de São Paulo (Jardim Santa Terezinha). Projeto acadêmico da disciplina Projeto de Software (Experiência Prática III), desenvolvido de forma individual.

> **Status:** MVP implementado (RF01 a RF06), com testes automatizados e integração contínua. O RF07 segue como desejável, fora deste MVP.

## Problema

Jackson, barbeiro da Barbearia Mão de Ouro (15 anos de atuação), atende cerca de 50 clientes por semana. Seus horários ficam divididos entre um aplicativo de agenda, o WhatsApp e clientes que chegam pessoalmente. Esses canais não se comunicam, o que gera conflitos de horário e de 3 a 5 faltas sem aviso por semana.

## Solução (MVP)

Uma agenda única, usada pelo celular nos intervalos entre atendimentos:

| Requisito | Descrição | Prioridade |
|-----------|-----------|------------|
| RF01 | Acesso à agenda somente com e-mail e senha válidos | Obrigatório |
| RF02 | Registrar agendamento (nome, telefone, serviço, data, hora e canal) | Obrigatório |
| RF03 | Recusar horário já ocupado, informando o cliente já marcado | Obrigatório |
| RF04 | Consultar a agenda do dia em ordem de horário | Obrigatório |
| RF05 | Lembrete de confirmação por link do WhatsApp, com um toque | Obrigatório |
| RF06 | Atualizar o status (marcado, confirmado, atendido, faltou) | Obrigatório |
| RF07 | Valor do serviço e total dos atendimentos do dia | Desejável |

Requisitos não funcionais: autenticação com senha guardada apenas como hash (scrypt, via Werkzeug), token CSRF, política de segurança de conteúdo (CSP), controles alinhados ao OWASP Top 10, meta de carregamento de até 3 segundos em conexão móvel e acessibilidade (áreas de toque de 44 px ou mais, contraste, rótulos e estados que não dependem só de cor).

## Tecnologias

- Python 3.12
- Flask 3.x e Jinja2 (escape automático de saída)
- SQLite (módulo `sqlite3` da biblioteca padrão), com consultas parametrizadas
- Werkzeug (hash de senha scrypt)
- pytest e pytest-cov
- GitHub Actions (integração contínua)

> **Ajuste de implementação:** o planejamento previa Flask-SQLAlchemy, Flask-Login, argon2-cffi, Flask-WTF e Bootstrap. Como o ambiente de desenvolvimento não permitia instalar pacotes extras, o MVP usa `sqlite3`, hash scrypt do Werkzeug, token CSRF próprio e CSS próprio. Os requisitos de segurança (hash de senha, CSRF, consultas parametrizadas, escape de saída) continuam atendidos e verificados por testes.

## Arquitetura

Monolítica em camadas, em um único projeto e uma única implantação:

1. **Apresentação:** telas (modelos Jinja2).
2. **Regras de negócio:** por exemplo, recusar horário ocupado e validar o status faltou.
3. **Dados:** SQLite, com as entidades Usuario, Cliente e Agendamento.

## ODS

ODS 8 – Trabalho decente e crescimento econômico (meta 8.3). A contribuição é local e delimitada: apoiar a organização de um pequeno negócio. O sistema não resolve fatores externos, como demanda, preços ou formalização.

## Protótipo

O protótipo visual das três telas (Entrar, Novo horário e Agenda do dia) foi validado com o usuário na Experiência Prática II.

## Estrutura do repositório

```
app/
  __init__.py       fábrica da aplicação e configuração
  auth.py           login, sessão e limite de tentativas
  agenda.py         telas da agenda, novo horário e status
  regras.py         regras de negócio (validações, status, link do WhatsApp)
  repositorio.py    acesso aos dados
  db.py             conexão e criação das tabelas
  seguranca.py      token CSRF e cabeçalhos de segurança
  cli.py            comandos para criar usuário e dados fictícios
  templates/        telas (Jinja2)
  static/           CSS e brasão
tests/              testes unitários e de integração
.github/workflows/  integração contínua (GitHub Actions)
requirements.txt
requirements-dev.txt
```

## Como executar

```bash
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt

export SECRET_KEY="troque-por-um-valor-longo-e-aleatorio"
export COOKIE_SEGURO=0              # só para testar em http local; em produção use HTTPS
flask --app app criar-usuario       # pede nome, e-mail e senha (mínimo 8 caracteres)
flask --app app dados-demo          # opcional: agenda fictícia de hoje
flask --app app run
```

Abra http://127.0.0.1:5000. O banco fica em `instance/agenda.db`; use `DATABASE_URL=sqlite:///caminho.db` para trocar.

## Testes

```bash
pip install -r requirements-dev.txt
pytest --cov=app --cov-report=term-missing
```

Os testes cobrem as regras de negócio (unitários) e os fluxos completos de login, registro, conflito de horário, status, lembrete e segurança (integração). A cada push e pull request, o GitHub Actions instala as dependências e roda a mesma suíte.

## Privacidade

O sistema guarda somente nome e telefone dos clientes. Senhas são armazenadas apenas como hash. Nenhum dado real é incluído neste repositório, e o arquivo do banco de dados fica fora do controle de versão.

## Autor

Samuel Silva de Moura

## Licença

MIT
