from dataclasses import dataclass, field

from mega_moodle.models.oferta import Oferta


@dataclass
class PlanoSemestral:
    semestre: str
    valido: bool = False
    ofertas: list[Oferta] = field(default_factory=list)
    id: int = 0

    def validar(self, problemas: list[str]) -> bool:
        self.valido = not problemas
        return self.valido

    def adicionar_oferta(self, oferta: Oferta) -> bool:
        # Uma disciplina entra no plano só uma vez, mesmo tendo várias turmas.
        if any(item.disciplina.codigo == oferta.disciplina.codigo for item in self.ofertas):
            return False
        self.ofertas.append(oferta)
        return True

    def remover_oferta(self, oferta: Oferta) -> bool:
        restantes = [item for item in self.ofertas if item.id != oferta.id]
        if len(restantes) == len(self.ofertas):
            return False
        self.ofertas = restantes
        return True

    def quantidade_disciplinas(self) -> int:
        return len(self.ofertas)
