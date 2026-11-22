from dataclasses import dataclass, field

from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.horario import Horario
from mega_moodle.models.professor import Professor


@dataclass
class Oferta:
    id: int  # 0 enquanto a oferta ainda não foi salva no banco
    semestre: str
    turma: str
    disciplina: Disciplina
    professor: Professor
    horarios: list[Horario] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.semestre or not self.turma:
            raise ValueError("Informe o semestre e a turma.")
