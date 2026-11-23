import logging
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path


class BancoDados:
    def __init__(self, caminho: str | Path) -> None:
        self.caminho = caminho

    def _conectar(self) -> sqlite3.Connection:
        conexao = sqlite3.connect(self.caminho)
        conexao.row_factory = sqlite3.Row
        conexao.execute("PRAGMA foreign_keys = ON")
        return conexao

    @contextmanager
    def transacao(self) -> Iterator[sqlite3.Connection]:
        with closing(self._conectar()) as conexao, conexao:
            yield conexao

    def inicializar(self) -> None:
        with closing(self._conectar()) as conexao:
            with conexao:
                conexao.executescript("""
                    CREATE TABLE IF NOT EXISTS estudante (
                        id INTEGER PRIMARY KEY,
                        nome TEXT NOT NULL,
                        limite_disciplinas INTEGER NOT NULL DEFAULT 0
                            CHECK (limite_disciplinas >= 0)
                    );

                    CREATE TABLE IF NOT EXISTS disciplina (
                        codigo TEXT PRIMARY KEY,
                        nome TEXT NOT NULL,
                        carga_horaria INTEGER NOT NULL CHECK (carga_horaria > 0),
                        fase_sugerida INTEGER NOT NULL CHECK (fase_sugerida > 0),
                        tipo TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS disponibilidade (
                        id INTEGER PRIMARY KEY,
                        estudante_id INTEGER NOT NULL REFERENCES estudante(id),
                        dia_semana TEXT NOT NULL,
                        hora_inicio TEXT NOT NULL,
                        hora_fim TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS disciplina_concluida (
                        estudante_id INTEGER NOT NULL REFERENCES estudante(id),
                        disciplina_codigo TEXT NOT NULL REFERENCES disciplina(codigo),
                        PRIMARY KEY (estudante_id, disciplina_codigo)
                    );

                    CREATE TABLE IF NOT EXISTS pre_requisito (
                        disciplina_codigo TEXT NOT NULL REFERENCES disciplina(codigo),
                        pre_requisito_codigo TEXT NOT NULL REFERENCES disciplina(codigo),
                        PRIMARY KEY (disciplina_codigo, pre_requisito_codigo)
                    );

                    CREATE TABLE IF NOT EXISTS professor (
                        id INTEGER PRIMARY KEY,
                        nome TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS oferta (
                        id INTEGER PRIMARY KEY,
                        disciplina_codigo TEXT NOT NULL REFERENCES disciplina(codigo),
                        semestre TEXT NOT NULL,
                        turma TEXT NOT NULL,
                        professor_id INTEGER NOT NULL REFERENCES professor(id)
                    );

                    CREATE TABLE IF NOT EXISTS horario (
                        id INTEGER PRIMARY KEY,
                        oferta_id INTEGER NOT NULL REFERENCES oferta(id),
                        dia_semana TEXT NOT NULL,
                        hora_inicio TEXT NOT NULL,
                        hora_fim TEXT NOT NULL
                    );

                    CREATE TABLE IF NOT EXISTS oferta_professor_adicional (
                        oferta_id INTEGER NOT NULL REFERENCES oferta(id) ON DELETE CASCADE,
                        professor_id INTEGER NOT NULL REFERENCES professor(id),
                        PRIMARY KEY (oferta_id, professor_id)
                    );

                    CREATE TABLE IF NOT EXISTS plano_semestral (
                        id INTEGER PRIMARY KEY,
                        estudante_id INTEGER NOT NULL REFERENCES estudante(id),
                        semestre TEXT NOT NULL,
                        UNIQUE (estudante_id, semestre)
                    );

                    CREATE TABLE IF NOT EXISTS plano_oferta (
                        plano_id INTEGER NOT NULL REFERENCES plano_semestral(id) ON DELETE CASCADE,
                        oferta_id INTEGER NOT NULL REFERENCES oferta(id),
                        posicao INTEGER NOT NULL,
                        PRIMARY KEY (plano_id, oferta_id)
                    );

                    CREATE TABLE IF NOT EXISTS avaliacao_professor (
                        id INTEGER PRIMARY KEY,
                        estudante_id INTEGER NOT NULL REFERENCES estudante(id),
                        professor_id INTEGER NOT NULL REFERENCES professor(id),
                        nota INTEGER NOT NULL,
                        comentario TEXT NOT NULL
                    );
                """)
                colunas = conexao.execute("PRAGMA table_info(estudante)").fetchall()
                if not any(coluna["name"] == "limite_disciplinas" for coluna in colunas):
                    conexao.execute("""
                        ALTER TABLE estudante
                        ADD COLUMN limite_disciplinas INTEGER NOT NULL DEFAULT 0
                            CHECK (limite_disciplinas >= 0)
                    """)

    def executar_atualizacao(self, sql: str, parametros: tuple = ()) -> int:
        """Retorna as linhas afetadas após o commit, ou -1 em caso de falha."""
        try:
            with self.transacao() as conexao:
                linhas = conexao.execute(sql, parametros).rowcount
            return linhas
        except sqlite3.Error:
            logging.exception("Não foi possível salvar os dados.")
            return -1

    def consultar(self, sql: str, parametros: tuple = ()) -> list[sqlite3.Row]:
        # A falha de leitura é tratada pelo controller; não vira uma lista vazia.
        with closing(self._conectar()) as conexao:
            return conexao.execute(sql, parametros).fetchall()
