from dataclasses import dataclass

from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.oferta import Oferta


@dataclass
class ResultadoOperacao:
    sucesso: bool
    mensagem: str
    limite: int | None = None
    disciplinas: list[Disciplina] | None = None
    ofertas: list[Oferta] | None = None
    campo: str | None = None  # campo da tela que recebeu a mensagem de validação
