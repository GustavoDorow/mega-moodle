from dataclasses import dataclass, field

from mega_moodle.models.tipo_disciplina import TipoDisciplina


@dataclass
class Disciplina:
    codigo: str
    nome: str
    carga_horaria: int
    fase_sugerida: int
    tipo: TipoDisciplina
    pre_requisitos: list["Disciplina"] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.codigo or not self.nome:
            raise ValueError("Informe o código e o nome.")
        if self.carga_horaria <= 0 or self.fase_sugerida <= 0:
            raise ValueError("A carga horária e a fase devem ser maiores que zero.")

    def adicionar_pre_requisito(self, disciplina: "Disciplina") -> bool:
        if disciplina.codigo == self.codigo or any(
            item.codigo == disciplina.codigo for item in self.pre_requisitos
        ):
            return False
        self.pre_requisitos.append(disciplina)
        return True

    def remover_pre_requisito(self, disciplina: "Disciplina") -> bool:
        restantes = [item for item in self.pre_requisitos if item.codigo != disciplina.codigo]
        if len(restantes) == len(self.pre_requisitos):
            return False
        self.pre_requisitos = restantes
        return True
