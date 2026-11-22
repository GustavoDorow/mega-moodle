from datetime import time

from mega_moodle.daos.banco_dados import BancoDados
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.horario import Horario
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.professor import Professor


class OfertaDAO:
    def __init__(self, banco: BancoDados) -> None:
        self.banco = banco

    def cadastrar(self, oferta: Oferta) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO oferta (disciplina_codigo, semestre, turma, professor_id)
            VALUES (?, ?, ?, ?)
            """,
            (oferta.disciplina.codigo, oferta.semestre, oferta.turma, oferta.professor.id),
        )
        return StatusPersistencia.OK if linhas == 1 else StatusPersistencia.ERRO

    def registrar_horario(self, oferta_id: int, horario: Horario) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO horario (oferta_id, dia_semana, hora_inicio, hora_fim)
            VALUES (?, ?, ?, ?)
            """,
            (
                oferta_id,
                horario.dia_semana.value,
                horario.hora_inicio.isoformat(),
                horario.hora_fim.isoformat(),
            ),
        )
        return StatusPersistencia.OK if linhas == 1 else StatusPersistencia.ERRO

    def listar(
        self, disciplinas: list[Disciplina], professores: list[Professor]
    ) -> list[Oferta]:
        """Liga cada oferta às disciplinas e aos professores já carregados."""
        por_codigo = {disciplina.codigo: disciplina for disciplina in disciplinas}
        por_id = {professor.id: professor for professor in professores}
        linhas = self.banco.consultar(
            "SELECT * FROM oferta ORDER BY semestre, disciplina_codigo, turma"
        )
        ofertas = [
            Oferta(
                id=linha["id"],
                semestre=linha["semestre"],
                turma=linha["turma"],
                disciplina=por_codigo[linha["disciplina_codigo"]],
                professor=por_id[linha["professor_id"]],
            )
            for linha in linhas
        ]

        por_oferta = {oferta.id: oferta for oferta in ofertas}
        linhas = self.banco.consultar("SELECT * FROM horario ORDER BY id")
        for linha in linhas:
            por_oferta[linha["oferta_id"]].horarios.append(
                Horario(
                    dia_semana=DiaSemana(linha["dia_semana"]),
                    hora_inicio=time.fromisoformat(linha["hora_inicio"]),
                    hora_fim=time.fromisoformat(linha["hora_fim"]),
                )
            )
        return ofertas
