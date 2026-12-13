-- HISTÓRICO DE ALTERAÇÕES DO BANCO
-- Comandos executados manualmente durante o desenvolvimento.
-- Não executar novamente sem verificar o estado atual do banco.

-- 1. Adição das colunas de login e senha
-- ALTER TABLE usuarios ADD COLUMN login TEXT;
-- ALTER TABLE usuarios ADD COLUMN senha_hash TEXT;

-- 2. Atualização de nome de usuário
-- UPDATE usuarios
-- SET nome = ?
-- WHERE id = ?;

-- 3. Remoção de usuário de teste
-- DELETE FROM usuarios
-- WHERE id = ?;    