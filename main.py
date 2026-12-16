import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash

conexao = sqlite3.connect("gestao_tarefas.db", check_same_thread=False)
conexao.row_factory = sqlite3.Row

# Cursor do banco de dados
cursor_db = conexao.cursor()
#Query para criar a tabela no banco de dados
cursor_db.execute("PRAGMA foreign_keys = ON")
cursor_db.execute("""
    CREATE TABLE IF NOT EXISTS usuarios(
        id INTEGER PRIMARY KEY, 
        nome TEXT, 
        papel TEXT,
        login TEXT,
        senha_hash TEXT)""")

usuarios = [
    ("NATASHA CRISTINA", "GESTOR(A)"),
    ("LUANA", "ANALISTA BACKOFFICE"),
    ("YASMIN", "ANALISTA BACKOFFICE")
]
# Criando tabela usuarios
# Query para inserir valores na tabela
for usuario in usuarios:

    resultado = cursor_db.execute("""
        SELECT id FROM usuarios WHERE nome = ?   
        """, (usuario[0],)
    )
    usuario_encontrado = resultado.fetchone()
    if usuario_encontrado is None:
        cursor_db.execute("""
        INSERT INTO usuarios (nome, papel) VALUES(?, ?)
        """, (usuario[0], usuario[1]))

# 
#Criando tabela tarefas
cursor_db.execute("""
    CREATE TABLE IF NOT EXISTS tarefas(
        id INTEGER PRIMARY KEY,
        titulo TEXT, 
        descricao TEXT,
        responsavel_id INTEGER,
        criado_por_id INTEGER,
        status TEXT,
        prioridade TEXT,
        data_solicitacao TEXT,
        prazo TEXT,
    FOREIGN KEY (responsavel_id) REFERENCES usuarios(id),
    FOREIGN KEY (criado_por_id) REFERENCES usuarios(id))
    """)

cursor_db.execute("""
    CREATE TABLE IF NOT EXISTS observacoes(
        id INTEGER PRIMARY KEY,
        observacao TEXT,
        usuario_id INTEGER,
        tarefa_id INTEGER,
        data_criacao TEXT,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (tarefa_id) REFERENCES tarefas(id))
""")
cursor_db.execute("""
    CREATE TABLE IF NOT EXISTS notificacoes(
        id INTEGER PRIMARY KEY,
        usuario_id INTEGER,
        tarefa_id INTEGER,
        mensagem TEXT,
        lida INTEGER,
        data_criacao TEXT,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
    FOREIGN KEY (tarefa_id) REFERENCES tarefas(id))
""")

#Funçoes
def buscar_id_gestor(papel):
    resultado = cursor_db.execute("""
        SELECT id
        FROM usuarios
        WHERE papel = ? 
    """, (papel,))
    id_encontrado = resultado.fetchone()
    return id_encontrado[0]

def buscar_usuario_id(usuario_id):
    resultado = cursor_db.execute("""
        SELECT id
        FROM usuarios
        WHERE id = ?
    """, (usuario_id,))
    resultado = resultado.fetchone()

    if resultado:
        return resultado[0]
    else:
        return None
    
def buscar_usuario_por_id(usuario_id, cursor_db):
    resultado = cursor_db.execute("""
            SELECT id, nome, papel
            FROM usuarios
            WHERE id = ?
        """, (usuario_id,))
    resultado = resultado.fetchone()
    if resultado:
            return resultado
    else:
            return None

def buscar_usuario_papel(papel):
    resultado = cursor_db.execute("""
            SELECT id, nome
            FROM usuarios
            WHERE papel = ?
        """, (papel,))
    resultado = resultado.fetchall()
    return resultado
    
def buscar_usuario_login(login):
    resultado = cursor_db.execute("""
            SELECT id, papel, senha_hash
            FROM usuarios
            WHERE login = ?
        """, (login,))
    resultado = resultado.fetchone()
    return resultado

def validar_observacao(tarefa_id):
    resultado = cursor_db.execute("""
        SELECT id, responsavel_id, status
        FROM tarefas
        WHERE id = ?
    """, (tarefa_id,))
    resultado = resultado.fetchone()
    return resultado

def criar_notificacao(usuario_id, tarefa_id, mensagem, data_criacao):
    cursor_db.execute("""
        INSERT INTO notificacoes(
        usuario_id,
        tarefa_id,
        mensagem,
        lida,
        data_criacao
        ) values (?, ?, ?, 0, ?)
    """, (
        usuario_id,
        tarefa_id,
        mensagem,
        data_criacao
        )
    )


def criar_tarefas(titulo,
                descricao, 
                criado_por_id,
                status, 
                prioridade, 
                data_solicitacao, 
                prazo,
                responsavel_id = None):
    try:
        cursor_db.execute("""
            INSERT INTO tarefas (
            titulo, 
            descricao,
            responsavel_id,
            criado_por_id,
            status,
            prioridade,
            data_solicitacao,
            prazo) values (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
            titulo,
            descricao,
            responsavel_id,
            criado_por_id,
            status,
            prioridade,
            data_solicitacao,
            prazo))
        conexao.commit()
        
    except sqlite3.Error:
        conexao.rollback()
        raise        

def assumir_tarefa(tarefa_id, responsavel_id):
    try:
        nome_responsavel = cursor_db.execute("""
            SELECT nome
            FROM usuarios
            WHERE id = ?
        """, (responsavel_id,))
        nome_responsavel = nome_responsavel.fetchone()
        if nome_responsavel:
            nome_responsavel = nome_responsavel[0]
        else:
            raise sqlite3.OperationalError("Erro usuário nao encontrado no Banco")

        resultado_tarefa = cursor_db.execute("""
            SELECT titulo, responsavel_id, status
            FROM tarefas
            WHERE id = ? 
            """, (tarefa_id,))
        resultado_tarefa = resultado_tarefa.fetchone()
        if resultado_tarefa:
            titulo_tarefa = resultado_tarefa[0]
            responsavel_tarefa = resultado_tarefa[1]
            status_tarefa = resultado_tarefa[2]
        else:
            raise sqlite3.OperationalError("Erro Tarefa nao encontrada no Banco")

        if responsavel_tarefa is not None or status_tarefa != "PENDENTE":
            raise PermissionError("Erro Permissão negada")

        cursor_db.execute("""
            UPDATE tarefas
            SET responsavel_id = ?, status = ?
            WHERE id = ? AND responsavel_id IS NULL AND status = ?
        """, (responsavel_id, "EM TRATAMENTO", tarefa_id, "PENDENTE"))

        if cursor_db.rowcount == 0:
            raise PermissionError("Erro nenhuma alteração foi feita no banco")

                            
        id_gestor = buscar_id_gestor("GESTOR(A)")
        mensagem = f"""{nome_responsavel}
            Assumiu a tarefa: {titulo_tarefa}
        """
        data_criacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        criar_notificacao(
            usuario_id=id_gestor, 
            tarefa_id=tarefa_id, 
            mensagem=mensagem,
            data_criacao=data_criacao)
        conexao.commit()
    except (sqlite3.Error, PermissionError):
        conexao.rollback()
        raise

def listar_tarefas(usuario_id, papel):
    tarefas_pendentes = cursor_db.execute("""
        SELECT * 
        FROM tarefas 
        WHERE status = ?
        """, ('PENDENTE',)).fetchall()

    if papel == 'GESTOR(A)':
        tarefas_em_andamento = cursor_db.execute("""
            SELECT * 
            FROM tarefas 
            WHERE status = ?
            """, ('EM TRATAMENTO',)).fetchall()
       
    else:        
        tarefas_em_andamento = cursor_db.execute("""
            SELECT * 
            FROM tarefas 
            WHERE status = ? AND responsavel_id = ?
            """, ('EM TRATAMENTO', usuario_id)).fetchall()
        
    return tarefas_pendentes, tarefas_em_andamento

def detalhes_tarefas(tarefa_id):
    resultado_detalhes = cursor_db.execute("""
        SELECT 
            titulo,
            descricao,
            trf.responsavel_id,
            resp.nome,
            criador.nome,
            status,
            prioridade,
            data_solicitacao,
            prazo
        FROM tarefas as trf
        LEFT JOIN usuarios AS resp on trf.responsavel_id = resp.id
        JOIN usuarios AS criador on trf.criado_por_id = criador.id
        WHERE trf.id = ?
    """,(tarefa_id,)).fetchone()
    return resultado_detalhes

def listar_historico(usuario_id, papel):
    if papel == 'GESTOR(A)':
        historico_tarefas = cursor_db.execute("""
            SELECT * 
            FROM tarefas
            WHERE status = ?
        """,('CONCLUÍDO',)).fetchall()
    else:
        historico_tarefas = cursor_db.execute("""
            SELECT * 
            FROM tarefas
            WHERE status = ? AND responsavel_id = ?
        """, ('CONCLUÍDO', usuario_id)).fetchall()
    return historico_tarefas

def listar_notificacao(usuario_id):
    resultado_notificacao = cursor_db.execute("""
        SELECT * 
        FROM notificacoes
        WHERE lida = ? AND usuario_id = ?
    """, (0, usuario_id)).fetchall()
    return resultado_notificacao

def listar_observacao():
    resultado_observacao = cursor_db.execute("""
        SELECT * 
        FROM observacoes
    """).fetchall()
    return resultado_observacao

def listar_observacao_tarefa(tarefa_id):
    resultado_obs_tarefa = cursor_db.execute("""
        SELECT
            obs.observacao,
            usr.nome,
            obs.data_criacao
        FROM observacoes AS obs
        JOIN usuarios as usr ON obs.usuario_id = usr.id
        WHERE obs.tarefa_id = ?
        ORDER BY obs.data_criacao
    """,(tarefa_id,)).fetchall()
    return resultado_obs_tarefa

def mudar_status(tarefa_id, status, usuario_id):
    try:
        resultado = cursor_db.execute("""
            SELECT titulo, responsavel_id, status
            FROM tarefas
            WHERE id = ?
            """, (tarefa_id,))
        resultado = resultado.fetchone()

        if resultado:
            titulo_tarefa = resultado[0]
            responsavel_id = resultado[1]
            status_tarefa = resultado[2]
        else:
            raise sqlite3.OperationalError("Erro ao encontrar Tarefa")

        if responsavel_id != usuario_id or status_tarefa != "EM TRATAMENTO":
            raise PermissionError("Erro ao adicionar observação")

        if status != "CONCLUÍDO":
            raise ValueError("Valor não Permitido")
     
        nome_responsavel = cursor_db.execute("""
            SELECT nome
            FROM usuarios
            WHERE id = ?
            """, (responsavel_id,))
        nome_responsavel = nome_responsavel.fetchone()

        if nome_responsavel:
            nome_responsavel = nome_responsavel[0]
        else:
            raise sqlite3.OperationalError("Erro ao encontrar usuário")
                
        id_gestor = buscar_id_gestor("GESTOR(A)")

        mensagem = f"""
            {titulo_tarefa} Concluído por {nome_responsavel}
        """
        data_criacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor_db.execute("""
            UPDATE tarefas
            SET status = ?
            WHERE id = ? AND responsavel_id = ? AND status = ?
            """, (status, tarefa_id, responsavel_id,"EM TRATAMENTO"))
        
        if cursor_db.rowcount == 0:
            raise PermissionError("Erro nenhuma alteração foi feita no banco")
            
        criar_notificacao(
            usuario_id=id_gestor,
            tarefa_id=tarefa_id,
            mensagem=mensagem,
            data_criacao=data_criacao
        )
        conexao.commit()
    except (sqlite3.Error, ValueError, PermissionError):
        conexao.rollback()
        raise

def adicionar_observacao(
        observacao, 
        usuario_id,
        tarefa_id,
        data_criacao):
    try:
        validar_usuario_obs = validar_observacao(tarefa_id)
        if validar_usuario_obs is not None:
            id_tarefa, responsavel_id, status = validar_usuario_obs
        else:
            raise ValueError("Tarefa não encontrada")
        if responsavel_id != usuario_id or status != "EM TRATAMENTO":
            raise PermissionError("Erro ao adicionar observação")
        cursor_db.execute("""
            INSERT INTO observacoes (
                observacao,
                usuario_id,
                tarefa_id,
                data_criacao
                ) values (?, ?, ?, ?)
                """, (
                observacao,
                usuario_id,
                tarefa_id,
                data_criacao
                )
        )

        nome_usuario = cursor_db.execute("""
            SELECT nome 
            FROM usuarios
            WHERE id = ?
            """, (usuario_id,))
        nome_usuario = nome_usuario.fetchone()
        if nome_usuario:
            nome_usuario = nome_usuario[0]
        else:
            raise ValueError("Usuário não encontrado")

        titulo_tarefa = cursor_db.execute("""
            SELECT titulo
            FROM tarefas
            WHERE id = ?
            """, (tarefa_id,))
        titulo_tarefa = titulo_tarefa.fetchone()
        if titulo_tarefa:
            titulo_tarefa = titulo_tarefa[0]
        else:
            raise ValueError("Tarefa não encontrada")

        id_gestor = buscar_id_gestor("GESTOR(A)")
        if not id_gestor:
            raise ValueError("Gestor Não Encontrado")
        mensagem = f"""
            {nome_usuario} Adicionou um observação na tarefa {titulo_tarefa}
        """

        data_notificacao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        criar_notificacao(
            usuario_id=id_gestor,
            tarefa_id=tarefa_id,
            mensagem=mensagem,
            data_criacao=data_notificacao
        )
        conexao.commit()
            
    except (sqlite3.Error, ValueError, PermissionError):
        conexao.rollback()
        raise

def atualizar_notificacao(notificacao_id, lida, usuario_id):
    try:
        cursor_db.execute("""
            UPDATE notificacoes
            SET lida = ?
            WHERE id = ? AND usuario_id = ?
        """, (lida, notificacao_id, usuario_id))
        if cursor_db.rowcount == 0:
            raise PermissionError("Erro nenhuma alteração foi feita no banco")
        conexao.commit()
    except (sqlite3.Error, PermissionError):
        conexao.rollback()
        raise
if __name__ == "__main__":
   
    conexao.commit()
    conexao.close()