from dataclasses import dataclass


# Escala de nota adotada: inteiro de 0 a 10.
NOTA_MINIMA = 0
NOTA_MAXIMA = 10


@dataclass
class AvaliacaoProfessor:
    id: int
    nota: int
    comentario: str = ""

    def validar_nota(self) -> bool:
        return (
            isinstance(self.nota, int)
            and not isinstance(self.nota, bool)
            and NOTA_MINIMA <= self.nota <= NOTA_MAXIMA
        )
