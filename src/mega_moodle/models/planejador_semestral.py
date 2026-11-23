from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.estudante import Estudante
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.plano_semestral import PlanoSemestral
from mega_moodle.models.tipo_disciplina import TipoDisciplina


class PlanejadorSemestral:
    """Regras do planejamento do semestre. Não acessa DAO nem banco."""

    def obter_pre_requisitos_pendentes(
        self, estudante: Estudante, disciplina: Disciplina
    ) -> list[Disciplina]:
        concluidas = [item.codigo for item in estudante.disciplinas_concluidas]
        return [item for item in disciplina.pre_requisitos if item.codigo not in concluidas]

    def verificar_pre_requisitos(self, estudante: Estudante, disciplina: Disciplina) -> bool:
        # RN01: todos os pré-requisitos precisam estar concluídos.
        return not self.obter_pre_requisitos_pendentes(estudante, disciplina)

    def obter_disciplinas_elegiveis(
        self, estudante: Estudante, semestre: str, ofertas: list[Oferta]
    ) -> list[Disciplina]:
        concluidas = [item.codigo for item in estudante.disciplinas_concluidas]
        elegiveis: list[Disciplina] = []
        for oferta in ofertas:
            disciplina = oferta.disciplina
            if oferta.semestre != semestre or not oferta.horarios:  # RN02
                continue
            if disciplina.codigo in concluidas:
                continue
            if any(item.codigo == disciplina.codigo for item in elegiveis):
                continue  # outra turma da mesma disciplina
            if self.verificar_pre_requisitos(estudante, disciplina):
                elegiveis.append(disciplina)
        return elegiveis

    def verificar_disponibilidade(self, estudante: Estudante, oferta: Oferta) -> bool:
        """Cada aula da oferta precisa caber em uma disponibilidade do mesmo dia."""
        if not oferta.horarios:
            return False
        for horario in oferta.horarios:
            cabe = any(
                disponibilidade.dia_semana is horario.dia_semana
                and disponibilidade.hora_inicio <= horario.hora_inicio
                and horario.hora_fim <= disponibilidade.hora_fim
                for disponibilidade in estudante.disponibilidades
            )
            if not cabe:
                return False
        return True

    def detectar_conflitos(self, oferta: Oferta, outra: Oferta) -> bool:
        """RN03: duas ofertas conflitam se alguma aula se sobrepõe no mesmo dia."""
        for horario in oferta.horarios:
            for outro in outra.horarios:
                if (
                    horario.dia_semana is outro.dia_semana
                    and horario.hora_inicio < outro.hora_fim
                    and outro.hora_inicio < horario.hora_fim
                ):
                    return True
        return False

    def considerar_nota_professor(self, ofertas: list[Oferta]) -> list[Oferta]:
        def nota_docentes(oferta: Oferta) -> float:
            professores = oferta.professores
            return sum(professor.nota_media for professor in professores) / len(professores)

        return sorted(ofertas, key=nota_docentes, reverse=True)

    def priorizar_ofertas(self, ofertas: list[Oferta]) -> list[Oferta]:
        # RN05: obrigatórias antes das optativas e, entre as obrigatórias,
        # a fase sugerida mais antiga. O sorted do Python mantém a ordem
        # anterior nos empates, então a RN06 vale depois dos critérios da RN05.
        def criterio_academico(oferta: Oferta) -> tuple[int, int]:
            if oferta.disciplina.tipo is TipoDisciplina.OBRIGATORIA:
                return (0, oferta.disciplina.fase_sugerida)
            return (1, 0)

        return sorted(self.considerar_nota_professor(ofertas), key=criterio_academico)

    def gerar_plano(
        self, estudante: Estudante, semestre: str, ofertas: list[Oferta]
    ) -> PlanoSemestral:
        concluidas = [item.codigo for item in estudante.disciplinas_concluidas]
        candidatas = [
            oferta
            for oferta in ofertas
            if oferta.semestre == semestre  # RN02
            and oferta.disciplina.codigo not in concluidas  # histórico
            and self.verificar_pre_requisitos(estudante, oferta.disciplina)  # RN01
            and self.verificar_disponibilidade(estudante, oferta)
        ]

        plano = PlanoSemestral(semestre)
        for oferta in self.priorizar_ofertas(candidatas):
            if plano.quantidade_disciplinas() >= estudante.limite_disciplinas:  # RN04
                break
            if any(self.detectar_conflitos(oferta, item) for item in plano.ofertas):  # RN03
                continue
            plano.adicionar_oferta(oferta)
        self.validar_plano(estudante, plano)
        return plano

    def validar_plano(self, estudante: Estudante, plano: PlanoSemestral) -> list[str]:
        """Devolve os problemas encontrados; o plano é válido quando a lista é vazia."""
        problemas: list[str] = []
        concluidas = {disciplina.codigo for disciplina in estudante.disciplinas_concluidas}
        for oferta in plano.ofertas:
            codigo = oferta.disciplina.codigo
            if codigo in concluidas:
                problemas.append(f"Histórico: {codigo} já foi concluída.")
            if not oferta.horarios:
                problemas.append(f"Horário: {codigo} não tem aulas cadastradas.")
            elif not self.verificar_disponibilidade(estudante, oferta):
                problemas.append(f"Disponibilidade: {codigo} tem aulas fora dos horários disponíveis.")
            if oferta.semestre != plano.semestre:  # RN02
                problemas.append(f"Oferta: {codigo} não é ofertada em {plano.semestre}.")
            pendentes = self.obter_pre_requisitos_pendentes(estudante, oferta.disciplina)
            if pendentes:  # RN01
                codigos = ", ".join(item.codigo for item in pendentes)
                problemas.append(f"Pré-requisitos: {codigo} exige {codigos}.")

        for posicao, oferta in enumerate(plano.ofertas):
            for outra in plano.ofertas[posicao + 1:]:
                if self.detectar_conflitos(oferta, outra):  # RN03
                    problemas.append(
                        f"Conflito de horário: {oferta.disciplina.codigo} "
                        f"e {outra.disciplina.codigo}."
                    )

        quantidade = plano.quantidade_disciplinas()
        if quantidade > estudante.limite_disciplinas:  # RN04
            problemas.append(
                f"Limite: o plano tem {quantidade} disciplina(s) e o limite "
                f"é {estudante.limite_disciplinas}."
            )

        plano.validar(problemas)
        return problemas
