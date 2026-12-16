import sqlite3 ,os
from flask import Flask, request, render_template, redirect, url_for, session, abort, flash
from werkzeug.security import check_password_hash
from main import cursor_db, buscar_id_gestor, buscar_usuario_id, buscar_usuario_por_id, buscar_usuario_papel, buscar_usuario_login, validar_observacao, criar_tarefas, assumir_tarefa, listar_tarefas, detalhes_tarefas,listar_historico, listar_notificacao, listar_observacao, listar_observacao_tarefa, mudar_status, adicionar_observacao, criar_notificacao, atualizar_notificacao
from datetime import datetime
from functools import wraps
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")

# @app.route("/")
# def pagina_inicial():
#     return "Funcionando!"

def login_required(func):
    @wraps(func)
    def interna(*args, **kwargs):
        if 'usuario_id' not in session:
            return redirect(url_for("formulario_login"))
        return func(*args, **kwargs)
    return(interna)

def gestor_required(func):
    @wraps(func)
    def interna(*args, **kwargs):
        if session['papel'] != 'GESTOR(A)':
            return abort(403)
        return func(*args, **kwargs)
    return(interna)

def analista_required(func):
    @wraps(func)
    def interna(*args, **kwargs):
        if session['papel'] != 'ANALISTA BACKOFFICE':
            return abort(403)
        return func(*args, **kwargs)
    return(interna)

@app.route("/login", methods=["GET"])
def formulario_login():
    return render_template("login.html")

@app.route("/login", methods=['POST'])
def fazer_login():
    login = request.form.get('login')
    senha = request.form.get('senha')
    usuario = buscar_usuario_login(login)

    if usuario is None or not check_password_hash(usuario['senha_hash'], senha):
        return render_template("login.html", erro="Usuário ou senha incorretos")

    session["usuario_id"] = usuario["id"]
    session["papel"] = usuario["papel"]
    return redirect(url_for("listar_tarefas_pagina"))

@app.route("/logout", methods=["POST"])
def fazer_logout():
    session.clear()
    return redirect(url_for("formulario_login"))

def voltar_origem(origem, tarefa_id):
    destinos = {
        "tarefas": ("listar_tarefas_pagina", {}),
        "detalhes": ("detalhes_tarefa_pagina", {"tarefa_id": tarefa_id}),
        "historico": ("historico_pagina", {})
    }
    destino = destinos.get(origem)
    if destino is None:
        flash("Origem Não identificada", "error")
        return redirect(url_for("listar_tarefas_pagina"))
    url_origem, parametros = destino
    return redirect(url_for(url_origem, **parametros))

@app.route("/tarefas")
@login_required
def listar_tarefas_pagina():
    tarefas_pendentes, tarefas_em_andamento = listar_tarefas(session['usuario_id'], session['papel'])
    return render_template(
        "tarefas.html",
        pendentes=tarefas_pendentes, 
        em_andamento = tarefas_em_andamento,
        )

@app.route("/historico", methods=['GET'])
@login_required
def historico_pagina():
    historico_tarefas_pagina = listar_historico(session['usuario_id'], session['papel'])
    return render_template(
        "historico.html",
        historico=historico_tarefas_pagina
    )

@app.route("/tarefas/nova", methods=["POST"])
@login_required
@gestor_required
def criar_tarefas_pagina():
    titulo = request.form.get("titulo", "").strip()
    descricao = request.form.get("descricao", "").strip()
    descricao = descricao if descricao else None
    prioridade = request.form.get("prioridade")
    data_solicitacao = datetime.now().strftime("%Y-%m-%d")
    prazo = request.form.get("prazo") 
    prazo = prazo if prazo else None
    responsavel_id = request.form.get("responsavel_id")

    if not titulo:
        flash("Tarefa não pode ser Cadastrada sem um Título:", "error")
        return redirect(url_for("formulario_nova_tarefa"))
    
    if not responsavel_id:
        responsavel_id = None
    elif not responsavel_id.isdigit():
        flash("O Responsável deve possuir um ID numérico válido", "error")
        return redirect(url_for("formulario_nova_tarefa"))
    else:
        responsavel_id = int(responsavel_id)

    if responsavel_id is not None:
        usuario = buscar_usuario_por_id(responsavel_id, cursor_db)
        if usuario is None or usuario[2] != "ANALISTA BACKOFFICE":
            flash("Responsável inválido. Selecione um analista","error")
            return redirect(url_for("formulario_nova_tarefa"))

    if responsavel_id is None:
        status = "PENDENTE"
    else :
        status = "EM TRATAMENTO"

    if prioridade not in ['NORMAL', 'URGENTE']:
        flash("Prioridade inválida. Selecione NORMAL ou URGENTE", "error")
        return redirect(url_for("formulario_nova_tarefa"))

    criado_por_id = buscar_id_gestor("GESTOR(A)")

    
    try:
        criar_tarefas(titulo=titulo,
                    descricao=descricao,
                    criado_por_id=criado_por_id,
                    status=status,
                    prioridade=prioridade,
                    data_solicitacao=data_solicitacao,
                    prazo=prazo,
                    responsavel_id=responsavel_id
        )
        flash("Tarefa Criada Com Sucesso", "success")
        return redirect(url_for("formulario_nova_tarefa"))
    except sqlite3.Error:
        flash("Não foi possivel cadastrar a tarefa.", "error")
        return redirect(url_for("formulario_nova_tarefa"))


@app.route("/tarefas/nova", methods=["GET"])
@login_required
@gestor_required
def formulario_nova_tarefa():
    usuario_responsavel = buscar_usuario_papel("ANALISTA BACKOFFICE")
    return render_template("nova_tarefa.html", usuarios=usuario_responsavel)


@app.route("/tarefas/<int:tarefa_id>/assumir", methods=["POST"])
@login_required
@analista_required
def assumir_tarefa_pagina(tarefa_id):
    responsavel_id = session["usuario_id"]
    responsavel_id = int(responsavel_id)
    try:
        assumir_tarefa(tarefa_id, responsavel_id)
        flash("Tarefa Foi Assumida Com Sucesso", "success")
        return redirect(url_for("listar_tarefas_pagina"))
    except sqlite3.Error:
        flash("Não foi possivel Assumir a Tarefa.", "error")
        return redirect(url_for("listar_tarefas_pagina"))
    except PermissionError:
        flash("Acesso não permitido", "error")
        return redirect(url_for("listar_tarefas_pagina"))
    except ValueError:
        flash("Status informado não é permitido", "error")
        return redirect(url_for("listar_tarefas_pagina"))
    
@app.route("/tarefas/<int:tarefa_id>")
@login_required
def detalhes_tarefa_pagina(tarefa_id):
    usuario_id = session['usuario_id']
    papel = session['papel']
    detalhe_tarefa = detalhes_tarefas(tarefa_id)
    if detalhe_tarefa is None:
        flash("Tarefa Não Encontrada", "error")
        return redirect(url_for("listar_tarefas_pagina"))
    
    titulo, descricao, responsavel_id, nome_responsavel, nome_criador, status, prioridade, data_solicitacao, prazo = detalhe_tarefa

    if papel == "GESTOR(A)" or usuario_id == responsavel_id or (
        status == "PENDENTE" and responsavel_id is None
    ):
        observacoes = listar_observacao_tarefa(tarefa_id)
        pode_add_observacao = (responsavel_id == usuario_id
        and status == "EM TRATAMENTO")
        return render_template("detalhes_tarefas.html",
            titulo=titulo,
            descricao=descricao,
            responsavel_id=responsavel_id,
            nome_responsavel=nome_responsavel,
            nome_criador=nome_criador,
            status=status,
            prioridade=prioridade,
            data_solicitacao=data_solicitacao,
            prazo=prazo,
            observacoes=observacoes,
            pode_add_observacao=pode_add_observacao,
            tarefa_id=tarefa_id)
    else:
        flash("Acesso Não Autorizado", "error")
        return redirect(url_for("listar_tarefas_pagina"))
            

@app.route("/tarefas/<int:tarefa_id>/mudar_status", methods=["POST"])
@login_required
def mudar_status_pagina(tarefa_id):
    status = request.form.get("status")
    try:
        mudar_status(tarefa_id, status, session['usuario_id'])
        flash("Tarefa Concluída com Sucesso", "success")
    except sqlite3.Error:
        flash("Não foi possivel Concluir a Tarefa.", "error")
    except PermissionError:
        flash("Acesso não permitido", "error")
        
    return redirect(url_for("listar_tarefas_pagina"))
    
@app.route("/observacoes")
@login_required
def listar_observacoes_pagina():
    observacoes = listar_observacao()
    return str(observacoes)

@app.route("/observacoes/nova", methods=["POST"])
@login_required
def criar_observacao():
    try:
        observacao = (request.form.get("observacao") or "").strip()
        usuario_id = session["usuario_id"]
        tarefa_id = request.form.get("tarefa_id") or ""
        data_criacao = datetime.now().strftime("%Y-%m-%d")
        origem = request.form.get("origem")

        if tarefa_id.isdigit():
            tarefa_id = int(tarefa_id)
        else:
            flash("O identificador da Tarefa é inválido", "error")
            return voltar_origem(origem, None)
        
        if not observacao:
            flash("Erro ao criar Observação campo Vazio", "error")
            return voltar_origem(origem, tarefa_id)
        
        adicionar_observacao(
            observacao=observacao,
            usuario_id=usuario_id,
            tarefa_id=tarefa_id,
            data_criacao=data_criacao)
        flash("Observaçao Criada com Sucesso!", "success")

    except sqlite3.Error:
        flash("Não foi possível salvar a observação. Tente novamente.", "error")
    except PermissionError:
        flash("Você não tem permissão para adicionar observações nesta tarefa.", "error")
    except ValueError:
        flash("Não foi possível adicionar a observação. Verifique se a tarefa existe.", "error")
    
    return voltar_origem(origem, tarefa_id)


@app.route("/notificacoes")
@login_required
@gestor_required
def listar_notificacoes_pagina():
    notificacao = listar_notificacao(session["usuario_id"])
    return render_template("notificacoes.html", notificacoes = notificacao)

@app.route("/notificacoes/atualizar", methods=["POST"])
@login_required
@gestor_required
def atualizar_notificacao_pagina():
    try:
        notificacao_id = int(request.form.get("notificacao_id"))
        lida = int(request.form.get("lida"))
        atualizar_notificacao(
            lida=lida,
            notificacao_id=notificacao_id,
            usuario_id=session['usuario_id'])
        return redirect(url_for("listar_notificacoes_pagina"))
    except PermissionError:
        flash("Não foi possível atualizar a notificação", 'error')
        return redirect(url_for("listar_notificacoes_pagina"))
    except sqlite3.Error:
        flash("Não foi possível atualizar a notificação", "error")
        return redirect(url_for("listar_notificacoes_pagina"))

if __name__ == "__main__":
    app.run(debug=True)