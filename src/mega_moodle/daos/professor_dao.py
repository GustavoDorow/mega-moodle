from mega_moodle.daos.banco_dados import BancoDados
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.avaliacao_professor import AvaliacaoProfessor
from mega_moodle.models.professor import Professor


class ProfessorDAO:
    def __init__(self, banco: BancoDados) -> None:
        self.banco = banco

    def cadastrar(self, professor: Professor) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO professor (id, nome) VALUES (?, ?)
            ON CONFLICT (id) DO NOTHING
            """,
            (professor.id, professor.nome),
        )
        if linhas == 1:
            return StatusPersistencia.OK
        if linhas == 0:
            return StatusPersistencia.DUPLICADO
        return StatusPersistencia.ERRO

    def registrar_avaliacao(
        self, estudante_id: int, professor_id: int, avaliacao: AvaliacaoProfessor
    ) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO avaliacao_professor
                (estudante_id, professor_id, nota, comentario)
            VALUES (?, ?, ?, ?)
            """,
            (estudante_id, professor_id, avaliacao.nota, avaliacao.comentario),
        )
        return StatusPersistencia.OK if linhas == 1 else StatusPersistencia.ERRO

    def listar(self) -> list[Professor]:
        linhas = self.banco.consultar("SELECT * FROM professor ORDER BY id")
        professores = [Professor(id=linha["id"], nome=linha["nome"]) for linha in linhas]

        por_id = {professor.id: professor for professor in professores}
        linhas = self.banco.consultar("SELECT * FROM avaliacao_professor ORDER BY id")
        for linha in linhas:
            por_id[linha["professor_id"]].avaliacoes.append(
                AvaliacaoProfessor(
                    id=linha["id"], nota=linha["nota"], comentario=linha["comentario"]
                )
            )
        for professor in professores:
            professor.calcular_nota_media()
        return professores

    def listar_avaliacoes_realizadas(self, estudante_id: int) -> list[AvaliacaoProfessor]:
        linhas = self.banco.consultar(
            "SELECT id, nota, comentario FROM avaliacao_professor WHERE estudante_id = ? ORDER BY id",
            (estudante_id,),
        )
        return [
            AvaliacaoProfessor(linha["id"], linha["nota"], linha["comentario"])
            for linha in linhas
        ]
