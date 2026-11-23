from dataclasses import dataclass

from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.horario import Horario
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.professor import Professor
from mega_moodle.models.tipo_disciplina import TipoDisciplina


@dataclass
class Administrador:
    id: int
    nome: str

    def definir_pre_requisitos(self, disciplina: Disciplina, pre_requisito: Disciplina) -> bool:
        return disciplina.adicionar_pre_requisito(pre_requisito)

    def cadastrar_disciplina(
        self,
        codigo: str,
        nome: str,
        carga_horaria: int,
        fase_sugerida: int,
        tipo: TipoDisciplina,
    ) -> Disciplina:
        return Disciplina(codigo, nome, carga_horaria, fase_sugerida, tipo)

    def cadastrar_professor(self, identificacao: int, nome: str) -> Professor:
        return Professor(identificacao, nome)

    def cadastrar_oferta(
        self,
        semestre: str,
        turma: str,
        disciplina: Disciplina,
        professor: Professor,
        horarios: list[Horario],
    ) -> Oferta:
        if not horarios:
            raise ValueError("Informe pelo menos um horário.")
        return Oferta(0, semestre, turma, disciplina, professor, list(horarios))
