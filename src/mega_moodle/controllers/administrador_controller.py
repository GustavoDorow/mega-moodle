from datetime import time

from mega_moodle.controllers.resultado_operacao import ResultadoOperacao
from mega_moodle.daos.disciplina_dao import DisciplinaDAO
from mega_moodle.daos.oferta_dao import OfertaDAO
from mega_moodle.daos.professor_dao import ProfessorDAO
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.administrador import Administrador
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.horario import Horario
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.professor import Professor
from mega_moodle.models.tipo_disciplina import TipoDisciplina


class AdministradorController:
    def __init__(
        self,
        administrador: Administrador,
        disciplina_dao: DisciplinaDAO,
        professor_dao: ProfessorDAO,
        oferta_dao: OfertaDAO,
    ) -> None:
        self.administrador = administrador
        self.disciplina_dao = disciplina_dao
        self.professor_dao = professor_dao
        self.oferta_dao = oferta_dao
        self.disciplinas = disciplina_dao.listar()
        self.professores = professor_dao.listar()
        self.ofertas = oferta_dao.listar(self.disciplinas, self.professores)

    def cadastrar_disciplina(
        self,
        codigo: str,
        nome: str,
        carga_horaria: int,
        fase_sugerida: int,
        tipo: TipoDisciplina,
    ) -> ResultadoOperacao:
        if not codigo.strip():
            return ResultadoOperacao(False, "Informe o código.", campo="codigo")
        if not nome.strip():
            return ResultadoOperacao(False, "Informe o nome.", campo="nome")
        try:
            disciplina = self.administrador.cadastrar_disciplina(
                codigo.strip().upper(), nome.strip(), carga_horaria, fase_sugerida, tipo
            )
        except ValueError as erro:
            return ResultadoOperacao(False, str(erro))

        status = self.disciplina_dao.cadastrar(disciplina)
        if status is StatusPersistencia.DUPLICADO:
            return ResultadoOperacao(False, "Já existe uma disciplina com esse código.")
        if status is StatusPersistencia.ERRO:
            return ResultadoOperacao(False, "Não foi possível salvar a disciplina.")

        self.disciplinas.append(disciplina)
        self.disciplinas.sort(key=lambda item: item.codigo)
        return ResultadoOperacao(True, "Disciplina cadastrada com sucesso.")

    def adicionar_pre_requisito(
        self, disciplina: Disciplina | None, pre_requisito: Disciplina | None
    ) -> ResultadoOperacao:
        if disciplina is None:
            return ResultadoOperacao(False, "Selecione a disciplina.", campo="disciplina")
        if pre_requisito is None:
            return ResultadoOperacao(False, "Selecione o pré-requisito.", campo="pre_requisito")
        if pre_requisito.codigo == disciplina.codigo:
            return ResultadoOperacao(
                False,
                "A disciplina não pode ser pré-requisito dela mesma.",
                campo="pre_requisito",
            )

        status = self.disciplina_dao.adicionar_pre_requisito(
            disciplina.codigo, pre_requisito.codigo
        )
        if status is StatusPersistencia.DUPLICADO:
            return ResultadoOperacao(False, "Esse pré-requisito já está cadastrado.")
        if status is StatusPersistencia.ERRO:
            return ResultadoOperacao(False, "Não foi possível salvar o pré-requisito.")

        # Só altera a disciplina depois de confirmar a gravação no banco.
        self.administrador.definir_pre_requisitos(disciplina, pre_requisito)
        return ResultadoOperacao(
            True,
            "Pré-requisito adicionado com sucesso.",
            disciplinas=list(disciplina.pre_requisitos),
        )

    def remover_pre_requisito(
        self, disciplina: Disciplina | None, pre_requisito: Disciplina | None
    ) -> ResultadoOperacao:
        if disciplina is None:
            return ResultadoOperacao(False, "Selecione a disciplina.", campo="disciplina")
        if pre_requisito is None or not any(
            item.codigo == pre_requisito.codigo for item in disciplina.pre_requisitos
        ):
            return ResultadoOperacao(
                False,
                "Selecione um pré-requisito cadastrado para a disciplina.",
                campo="pre_requisito",
            )

        status = self.disciplina_dao.remover_pre_requisito(
            disciplina.codigo, pre_requisito.codigo
        )
        if status is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível remover o pré-requisito.")

        disciplina.remover_pre_requisito(pre_requisito)
        return ResultadoOperacao(
            True,
            "Pré-requisito removido com sucesso.",
            disciplinas=list(disciplina.pre_requisitos),
        )

    def cadastrar_professor(self, identificacao: int, nome: str) -> ResultadoOperacao:
        if not nome.strip():
            return ResultadoOperacao(False, "Informe o nome do professor.", campo="nome")
        try:
            professor = self.administrador.cadastrar_professor(identificacao, nome.strip())
        except ValueError as erro:
            return ResultadoOperacao(False, str(erro))

        status = self.professor_dao.cadastrar(professor)
        if status is StatusPersistencia.DUPLICADO:
            return ResultadoOperacao(False, "Já existe um professor com essa identificação.")
        if status is StatusPersistencia.ERRO:
            return ResultadoOperacao(False, "Não foi possível salvar o professor.")

        self.professores.append(professor)
        self.professores.sort(key=lambda item: item.id)
        return ResultadoOperacao(True, "Professor cadastrado com sucesso.")

    def cadastrar_oferta(
        self,
        disciplina: Disciplina | None,
        semestre: str,
        turma: str,
        professor: Professor | None,
        horarios: list[Horario] | None = None,
        professores_adicionais: list[Professor] | None = None,
    ) -> ResultadoOperacao:
        if disciplina is None:
            return ResultadoOperacao(False, "Selecione a disciplina.", campo="disciplina")
        if not semestre.strip():
            return ResultadoOperacao(False, "Informe o semestre.", campo="semestre")
        if not turma.strip():
            return ResultadoOperacao(False, "Informe a turma.", campo="turma")
        if professor is None:
            return ResultadoOperacao(False, "Selecione o professor.", campo="professor")
        if not horarios:
            return ResultadoOperacao(False, "Informe pelo menos um horário.", campo="fim")
        try:
            oferta = self.administrador.cadastrar_oferta(
                semestre.strip(), turma.strip(), disciplina, professor, horarios
            )
        except ValueError as erro:
            return ResultadoOperacao(False, str(erro))

        docentes = {item.id: item for item in professores_adicionais or []}
        docentes.pop(professor.id, None)
        oferta.professores_adicionais.extend(docentes.values())

        if self.oferta_dao.cadastrar(oferta) is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível salvar a oferta.")

        # O id da oferta é gerado pelo banco; por isso a lista é lida de novo.
        self.ofertas = self.oferta_dao.listar(self.disciplinas, self.professores)
        return ResultadoOperacao(True, "Oferta cadastrada com sucesso.")

    def registrar_horario(
        self, oferta: Oferta | None, dia_semana: DiaSemana, hora_inicio: time, hora_fim: time
    ) -> ResultadoOperacao:
        if oferta is None:
            return ResultadoOperacao(False, "Selecione a oferta.", campo="oferta")
        try:
            horario = Horario(dia_semana, hora_inicio, hora_fim)
        except ValueError as erro:
            return ResultadoOperacao(False, str(erro), campo="fim")

        if self.oferta_dao.registrar_horario(oferta.id, horario) is not StatusPersistencia.OK:
            return ResultadoOperacao(False, "Não foi possível salvar o horário.")

        # Só altera a oferta depois de confirmar a gravação no banco.
        oferta.horarios.append(horario)
        return ResultadoOperacao(True, "Horário registrado com sucesso.")
