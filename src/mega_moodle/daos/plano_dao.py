import logging
import sqlite3

from mega_moodle.daos.banco_dados import BancoDados
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.plano_semestral import PlanoSemestral


class PlanoDAO:
    def __init__(self, banco: BancoDados) -> None:
        self.banco = banco

    def salvar(self, estudante_id: int, plano: PlanoSemestral) -> int | None:
        try:
            with self.banco.transacao() as conexao:
                linha = conexao.execute(
                    """
                    INSERT INTO plano_semestral (estudante_id, semestre) VALUES (?, ?)
                    ON CONFLICT (estudante_id, semestre)
                    DO UPDATE SET semestre = excluded.semestre
                    RETURNING id
                    """,
                    (estudante_id, plano.semestre),
                ).fetchone()
                plano_id = linha["id"]
                conexao.execute("DELETE FROM plano_oferta WHERE plano_id = ?", (plano_id,))
                conexao.executemany(
                    "INSERT INTO plano_oferta (plano_id, oferta_id, posicao) VALUES (?, ?, ?)",
                    [(plano_id, oferta.id, posicao) for posicao, oferta in enumerate(plano.ofertas)],
                )
            return plano_id
        except sqlite3.Error:
            logging.exception("Não foi possível salvar o plano semestral.")
            return None

    def listar(self, estudante_id: int, ofertas: list[Oferta]) -> list[PlanoSemestral]:
        por_id = {oferta.id: oferta for oferta in ofertas}
        linhas = self.banco.consultar(
            """
            SELECT plano.id, plano.semestre, item.oferta_id
            FROM plano_semestral AS plano
            LEFT JOIN plano_oferta AS item ON item.plano_id = plano.id
            WHERE plano.estudante_id = ?
            ORDER BY plano.semestre, item.posicao
            """,
            (estudante_id,),
        )
        planos: dict[int, PlanoSemestral] = {}
        for linha in linhas:
            plano_id = linha["id"]
            if plano_id not in planos:
                planos[plano_id] = PlanoSemestral(linha["semestre"], id=plano_id)
            if linha["oferta_id"] is not None:
                oferta = por_id.get(linha["oferta_id"])
                if oferta is None:
                    raise ValueError("Uma oferta salva no plano não pôde ser carregada.")
                planos[plano_id].ofertas.append(oferta)
        return list(planos.values())
