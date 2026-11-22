from dataclasses import dataclass, field

from mega_moodle.models.avaliacao_professor import AvaliacaoProfessor


@dataclass
class Professor:
    id: int
    nome: str
    nota_media: float = 0.0
    avaliacoes: list[AvaliacaoProfessor] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.nome:
            raise ValueError("Informe o nome do professor.")

    def calcular_nota_media(self) -> float:
        notas = [avaliacao.nota for avaliacao in self.avaliacoes]
        self.nota_media = sum(notas) / len(notas) if notas else 0.0
        return self.nota_media
