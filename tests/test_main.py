import sqlite3
from main import buscar_usuario_por_id

def test_buscar_usuario_por_id_existente(tmp_path):
    caminho_banco = tmp_path / "teste.db"
    conexao_teste = sqlite3.connect(caminho_banco)

    conexao_teste.row_factory = sqlite3.Row
    cursor_teste = conexao_teste.cursor()

    cursor_teste.execute("""
        CREATE TABLE usuarios(
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        papel TEXT NOT NULL,
        login TEXT NOT NULL,
        senha_hash TEXT NOT NULL)
    """)

    cursor_teste.execute("""
        INSERT INTO usuarios (
            id, nome, papel, login, senha_hash)
        VALUES (?, ?, ?, ?, ?)
    """, (1, "Luana", "ANALISTA BACKOFFICE", "luana_teste", "hash_teste"))

    usuario = buscar_usuario_por_id(1, cursor_teste)
    assert usuario['nome'] == "Luana"

    conexao_teste.close()
    
def test_buscar_usuario_por_id_inexistente(tmp_path):
    caminho_banco = tmp_path / "teste.db"
    conexao_teste = sqlite3.connect(caminho_banco)

    conexao_teste.row_factory = sqlite3.Row
    cursor_teste = conexao_teste.cursor()

    cursor_teste.execute("""
        CREATE TABLE usuarios(
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        papel TEXT NOT NULL,
        login TEXT NOT NULL,
        senha_hash TEXT NOT NULL)
    """)

    cursor_teste.execute("""
        INSERT INTO usuarios (
            id, nome, papel, login, senha_hash)
        VALUES (?, ?, ?, ?, ?)
    """, (1, "Luana", "ANALISTA BACKOFFICE", "luana_teste", "hash_teste"))

    usuario_inexistente = buscar_usuario_por_id(999, cursor_teste)
    assert usuario_inexistente is None
    conexao_teste.close()
    