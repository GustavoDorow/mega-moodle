import sqlite3

from mega_moodle.controllers.administrador_controller import AdministradorController
from mega_moodle.controllers.estudante_controller import EstudanteController
from mega_moodle.controllers.resultado_operacao import ResultadoOperacao
from mega_moodle.daos.disciplina_dao import DisciplinaDAO
from mega_moodle.daos.disponibilidade_dao import DisponibilidadeDAO
from mega_moodle.daos.estudante_dao import EstudanteDAO
from mega_moodle.daos.historico_dao import HistoricoDAO
from mega_moodle.daos.oferta_dao import OfertaDAO
from mega_moodle.daos.professor_dao import ProfessorDAO
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.administrador import Administrador
from mega_moodle.models.estudante import Estudante


class CadastroController:
    def __init__(
        self,
        disciplina_dao: DisciplinaDAO,
        estudante_dao: EstudanteDAO,
        disponibilidade_dao: DisponibilidadeDAO,
        historico_dao: HistoricoDAO,
        professor_dao: ProfessorDAO,
        oferta_dao: OfertaDAO,
    ) -> None:
        self.disciplina_dao = disciplina_dao
        self.estudante_dao = estudante_dao
        self.disponibilidade_dao = disponibilidade_dao
        self.historico_dao = historico_dao
        self.professor_dao = professor_dao
        self.oferta_dao = oferta_dao
        self.administrador_controller: AdministradorController | None = None
        self.estudante_controller: EstudanteController | None = None

    def cadastrar_usuario(
        self, identificacao: int, nome: str, perfil: str
    ) -> ResultadoOperacao:
        nome = nome.strip()
        if not nome:
            return ResultadoOperacao(False, "Informe o nome.", campo="nome")
        if perfil not in ("Administrador", "Estudante"):
            return ResultadoOperacao(False, "Selecione um perfil válido.")

        try:
            if perfil == "Administrador":
                administrador = Administrador(identificacao, nome)
                self.administrador_controller = AdministradorController(
                    administrador, self.disciplina_dao, self.professor_dao, self.oferta_dao
                )
            else:
                estudante = Estudante(identificacao, nome)
                if self.estudante_dao.salvar(estudante) is StatusPersistencia.ERRO:
                    return ResultadoOperacao(False, "Não foi possível salvar o estudante.")
                estudante = self.estudante_dao.buscar_por_id(identificacao)
                if estudante is None:
                    return ResultadoOperacao(
                        False, "Não foi possível carregar os dados do perfil."
                    )
                catalogo = self.disciplina_dao.listar()
                professores = self.professor_dao.listar()
                ofertas = self.oferta_dao.listar(catalogo, professores)
                controller = EstudanteController(
                    estudante,
                    self.disponibilidade_dao,
                    self.estudante_dao,
                    self.historico_dao,
                    catalogo,
                    self.professor_dao,
                    professores,
                    ofertas,
                )
                controller.carregar_estudante()
                self.estudante_controller = controller
        except (sqlite3.Error, ValueError):
            self.administrador_controller = None
            self.estudante_controller = None
            return ResultadoOperacao(False, "Não foi possível carregar os dados do perfil.")

        return ResultadoOperacao(True, "Perfil carregado.")
