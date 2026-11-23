from dataclasses import replace
from datetime import time

from mega_moodle.controllers.resultado_operacao import ResultadoOperacao
from mega_moodle.daos.disponibilidade_dao import DisponibilidadeDAO
from mega_moodle.daos.estudante_dao import EstudanteDAO
from mega_moodle.daos.historico_dao import HistoricoDAO
from mega_moodle.daos.plano_dao import PlanoDAO
from mega_moodle.daos.professor_dao import ProfessorDAO
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.avaliacao_professor import (
    NOTA_MAXIMA,
    NOTA_MINIMA,
    AvaliacaoProfessor,
)
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.disponibilidade import Disponibilidade
from mega_moodle.models.estudante import MAX_LIMITE_DISCIPLINAS, Estudante
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.planejador_semestral import PlanejadorSemestral
from mega_moodle.models.plano_semestral import PlanoSemestral
from mega_moodle.models.professor import Professor


class EstudanteController:
    def __init__(
        self,
        estudante: Estudante,
        disponibilidade_dao: DisponibilidadeDAO,
        estudante_dao: EstudanteDAO,
        historico_dao: HistoricoDAO,
        catalogo_disciplinas: list[Disciplina] | None = None,
        professor_dao: ProfessorDAO | None = None,
        professores: list[Professor] | None = None,
        ofertas: list[Oferta] | None = None,
        plano_dao: PlanoDAO | None = None,
    ) -> None:
        self.estudante = estudante
        self.disponibilidade_dao = disponibilidade_dao
        self.estudante_dao = estudante_dao
        self.historico_dao = historico_dao
        self.catalogo_disciplinas: list[Disciplina] = (
            catalogo_disciplinas if catalogo_disciplinas is not None else []
        )
        self.professor_dao = professor_dao
        self.professores: list[Professor] = professores if professores is not None else []
        self.ofertas: list[Oferta] = ofertas if ofertas is not None else []
        self.plano_dao = plano_dao
        self.planejador = PlanejadorSemestral()
        self.plano: PlanoSemestral | None = None

    def carregar_estudante(self) -> None:
        """Carrega disponibilidades e histórico do estudante a partir dos DAOs."""
        self.estudante.disponibilidades = self.disponibilidade_dao.listar(self.estudante.id)
        self.estudante.disciplinas_concluidas = self.historico_dao.listar_concluidas(
            self.estudante.id
        )
        if self.professor_dao is not None:
            self.estudante.avaliacoes_realizadas = self.professor_dao.listar_avaliacoes_realizadas(
                self.estudante.id
            )
        if self.plano_dao is not None:
            self.estudante.planos_semestrais = self.plano_dao.listar(
                self.estudante.id, self.ofertas
            )
            self._revalidar_planos()

    def _revalidar_planos(self) -> None:
        for plano in self.estudante.planos_semestrais:
            self.planejador.validar_plano(self.estudante, plano)

    @property
    def disciplinas(self) -> list[Disciplina]:
        return self.catalogo_disciplinas

    def definir_limite_disciplinas(self, limite: int) -> ResultadoOperacao:
        if not self.estudante.validar_limite_disciplinas(limite):
            return ResultadoOperacao(
                False,
                f"Informe um limite de disciplinas inteiro entre 1 e {MAX_LIMITE_DISCIPLINAS}.",
            )

        status = self.estudante_dao.atualizar_limite(self.estudante.id, limite)
        if status is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível salvar o limite de disciplinas.")

        self.estudante.definir_limite_disciplinas(limite)
        self._revalidar_planos()
        return ResultadoOperacao(
            True, "Limite de disciplinas salvo com sucesso.", limite=limite
        )

    def registrar_disponibilidade(
        self, dia_semana: DiaSemana, hora_inicio: time, hora_fim: time
    ) -> ResultadoOperacao:
        try:
            disponibilidade = Disponibilidade(dia_semana, hora_inicio, hora_fim)
        except ValueError as erro:
            return ResultadoOperacao(False, str(erro), campo="fim")

        status = self.disponibilidade_dao.registrar(self.estudante.id, disponibilidade)
        if status is StatusPersistencia.ERRO:
            return ResultadoOperacao(False, "Não foi possível salvar a disponibilidade.")

        # Só altera o estudante depois de confirmar a gravação no banco.
        self.estudante.definir_disponibilidade(dia_semana, hora_inicio, hora_fim)
        self._revalidar_planos()
        return ResultadoOperacao(True, "Disponibilidade registrada com sucesso.")

    def registrar_disciplina_concluida(
        self, disciplina: Disciplina
    ) -> ResultadoOperacao:
        status = self.historico_dao.registrar(self.estudante.id, disciplina.codigo)
        if status is StatusPersistencia.DUPLICADO:
            return ResultadoOperacao(False, "Disciplina já registrada como concluída.")
        if status is StatusPersistencia.ERRO:
            return ResultadoOperacao(False, "Não foi possível salvar a disciplina concluída.")

        # Só altera o estudante depois de confirmar a gravação no banco.
        self.estudante.registrar_disciplina_concluida(disciplina)
        self._revalidar_planos()
        return ResultadoOperacao(
            True,
            "Disciplina concluída registrada com sucesso.",
            disciplinas=list(self.estudante.disciplinas_concluidas),
        )

    def avaliar_professor(
        self, professor: Professor | None, nota: int, comentario: str
    ) -> ResultadoOperacao:
        if professor is None:
            return ResultadoOperacao(False, "Selecione o professor.", campo="professor")
        avaliacao = AvaliacaoProfessor(0, nota, comentario.strip())
        if not avaliacao.validar_nota():
            return ResultadoOperacao(
                False,
                f"Informe uma nota inteira de {NOTA_MINIMA} a {NOTA_MAXIMA}.",
                campo="nota",
            )

        status = self.professor_dao.registrar_avaliacao(
            self.estudante.id, professor.id, avaliacao
        )
        if status is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível salvar a avaliação.")

        # Só altera a nota média depois de confirmar a gravação no banco.
        self.estudante.avaliar_professor(professor, avaliacao)
        return ResultadoOperacao(True, "Avaliação registrada para o professor.")

    def remover_disciplina_concluida(self, disciplina: Disciplina) -> ResultadoOperacao:
        status = self.historico_dao.remover(self.estudante.id, disciplina.codigo)
        if status is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível remover a disciplina concluída.")

        self.estudante.remover_disciplina_concluida(disciplina)
        self._revalidar_planos()
        return ResultadoOperacao(
            True,
            "Disciplina removida do histórico.",
            disciplinas=list(self.estudante.disciplinas_concluidas),
        )

    def semestres(self) -> list[str]:
        semestres = {oferta.semestre for oferta in self.ofertas if oferta.horarios}
        semestres.update(plano.semestre for plano in self.estudante.planos_semestrais)
        return sorted(semestres)

    def consultar_ofertas(self, semestre: str) -> ResultadoOperacao:
        if not semestre:
            return ResultadoOperacao(False, "Selecione o semestre.", campo="semestre")
        ofertas = [
            oferta for oferta in self.ofertas
            if oferta.semestre == semestre and oferta.horarios
        ]
        return ResultadoOperacao(True, "Ofertas do semestre.", ofertas=ofertas)

    def consultar_disciplinas_elegiveis(self, semestre: str) -> ResultadoOperacao:
        if not semestre:
            return ResultadoOperacao(False, "Selecione o semestre.", campo="semestre")
        elegiveis = self.planejador.obter_disciplinas_elegiveis(
            self.estudante, semestre, self.ofertas
        )
        return ResultadoOperacao(True, "Disciplinas elegíveis.", disciplinas=elegiveis)

    def consultar_pre_requisitos_pendentes(
        self, disciplina: Disciplina | None
    ) -> ResultadoOperacao:
        if disciplina is None:
            return ResultadoOperacao(False, "Selecione a disciplina.", campo="disciplina")
        pendentes = self.planejador.obter_pre_requisitos_pendentes(self.estudante, disciplina)
        return ResultadoOperacao(True, "Pré-requisitos pendentes.", disciplinas=pendentes)

    def gerar_plano(self, semestre: str) -> ResultadoOperacao:
        if not semestre:
            return ResultadoOperacao(False, "Selecione o semestre.", campo="semestre")
        if self.estudante.limite_disciplinas == 0:
            return ResultadoOperacao(
                False, "Defina o limite de disciplinas antes de gerar o plano."
            )
        plano = self.planejador.gerar_plano(self.estudante, semestre, self.ofertas)
        return self._salvar_plano(plano)

    def _plano_do_semestre(self, semestre: str) -> PlanoSemestral | None:
        return next(
            (plano for plano in self.estudante.planos_semestrais if plano.semestre == semestre),
            None,
        )

    def selecionar_plano(self, semestre: str) -> ResultadoOperacao:
        self.plano = self._plano_do_semestre(semestre)
        if self.plano is None:
            return ResultadoOperacao(True, "", ofertas=[])
        return self.validar_plano()

    def _salvar_plano(self, plano: PlanoSemestral) -> ResultadoOperacao:
        problemas = self.planejador.validar_plano(self.estudante, plano)
        if self.plano_dao is not None:
            plano_id = self.plano_dao.salvar(self.estudante.id, plano)
            if plano_id is None:
                return ResultadoOperacao(False, "Não foi possível salvar o plano semestral.")
            plano.id = plano_id

        planos = self.estudante.planos_semestrais
        anterior = self._plano_do_semestre(plano.semestre)
        if anterior is None:
            planos.append(plano)
        else:
            planos[planos.index(anterior)] = plano
        self.plano = plano
        return self._resultado_plano(plano, problemas)

    def adicionar_oferta(self, oferta: Oferta | None) -> ResultadoOperacao:
        if oferta is None:
            return ResultadoOperacao(False, "Selecione a oferta.", campo="oferta")
        if not oferta.horarios:
            return ResultadoOperacao(False, "A oferta precisa ter pelo menos um horário.")
        salvo = self._plano_do_semestre(oferta.semestre)
        plano = (
            replace(salvo, ofertas=list(salvo.ofertas))
            if salvo
            else PlanoSemestral(oferta.semestre)
        )
        if not plano.adicionar_oferta(oferta):
            return ResultadoOperacao(
                False, "A disciplina já está no plano.", campo="oferta"
            )
        # RF12: o plano é verificado de novo após a alteração.
        return self._salvar_plano(plano)

    def remover_oferta(self, oferta: Oferta | None) -> ResultadoOperacao:
        if oferta is None:
            return ResultadoOperacao(False, "Selecione a oferta.", campo="oferta")
        salvo = self._plano_do_semestre(oferta.semestre)
        if salvo is None:
            return ResultadoOperacao(False, "A oferta não está no plano.", campo="oferta")
        plano = replace(salvo, ofertas=list(salvo.ofertas))
        if not plano.remover_oferta(oferta):
            return ResultadoOperacao(False, "A oferta não está no plano.", campo="oferta")
        # RF12: o plano é verificado de novo após a alteração.
        return self._salvar_plano(plano)

    def validar_plano(self) -> ResultadoOperacao:
        if self.plano is None:
            return ResultadoOperacao(False, "Gere ou monte um plano antes de validar.")
        problemas = self.planejador.validar_plano(self.estudante, self.plano)
        return self._resultado_plano(self.plano, problemas)

    @staticmethod
    def _resultado_plano(plano: PlanoSemestral, problemas: list[str]) -> ResultadoOperacao:
        mensagem = "Plano válido." if not problemas else "\n".join(problemas)
        return ResultadoOperacao(True, mensagem, ofertas=list(plano.ofertas))
