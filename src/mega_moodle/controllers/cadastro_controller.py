import sqlite3
from datetime import time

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
from mega_moodle.models.avaliacao_professor import AvaliacaoProfessor
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.disponibilidade import Disponibilidade
from mega_moodle.models.estudante import Estudante
from mega_moodle.models.horario import Horario
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.professor import Professor
from mega_moodle.models.tipo_disciplina import TipoDisciplina

# Identificação do estudante criado pelos dados de exemplo.
ESTUDANTE_EXEMPLO = 1001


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

    def carregar_dados_exemplo(self) -> ResultadoOperacao:
        """Grava um conjunto pequeno de dados para demonstrar todas as funcionalidades."""
        if self.estudante_dao.buscar_por_id(ESTUDANTE_EXEMPLO) is not None:
            return ResultadoOperacao(False, "Os dados de exemplo já foram carregados.")

        obrigatoria = TipoDisciplina.OBRIGATORIA
        optativa = TipoDisciplina.OPTATIVA
        disciplinas = [
            Disciplina("INE5401", "Introdução à Computação", 36, 1, obrigatoria),
            Disciplina("INE5402", "Programação Orientada a Objetos I", 108, 1, obrigatoria),
            Disciplina("INE5403", "Fundamentos de Matemática Discreta", 72, 1, obrigatoria),
            Disciplina("INE5404", "Programação Orientada a Objetos II", 90, 2, obrigatoria),
            Disciplina("INE5405", "Probabilidade e Estatística", 72, 2, obrigatoria),
            Disciplina("INE5408", "Estruturas de Dados", 108, 3, obrigatoria),
            Disciplina("INE5417", "Engenharia de Software I", 90, 4, obrigatoria),
            Disciplina("INE5453", "Introdução à Ciência de Dados", 72, 5, optativa),
        ]
        # (disciplina, pré-requisito)
        pre_requisitos = [
            ("INE5404", "INE5402"),
            ("INE5408", "INE5404"),
            ("INE5417", "INE5404"),
        ]
        professores = [
            Professor(1, "Ana Souza"),
            Professor(2, "Bruno Lima"),
            Professor(3, "Carla Dias"),
        ]
        segunda, terca, quarta, quinta = (
            DiaSemana.SEGUNDA, DiaSemana.TERCA, DiaSemana.QUARTA, DiaSemana.QUINTA
        )
        # (semestre, turma, disciplina, professor, horários das aulas)
        ofertas = [
            ("2026.1", "A", "INE5401", 2, [(terca, time(8, 20), time(10, 0))]),
            ("2026.1", "A", "INE5403", 3, [(quarta, time(10, 10), time(11, 50))]),
            ("2026.1", "A", "INE5404", 1, [(segunda, time(8, 20), time(10, 0)),
                                           (quarta, time(8, 20), time(10, 0))]),
            ("2026.1", "B", "INE5404", 2, [(segunda, time(8, 20), time(10, 0)),
                                           (quarta, time(8, 20), time(10, 0))]),
            ("2026.1", "A", "INE5405", 2, [(segunda, time(8, 20), time(10, 0))]),
            ("2026.1", "A", "INE5408", 3, [(terca, time(10, 10), time(11, 50))]),
            ("2026.1", "A", "INE5453", 3, [(quinta, time(13, 30), time(15, 10))]),
            ("2026.2", "A", "INE5417", 1, [(segunda, time(13, 30), time(15, 10))]),
        ]
        estudante = Estudante(ESTUDANTE_EXEMPLO, "Estudante Exemplo")
        concluidas = ["INE5401", "INE5402"]
        disponibilidades = [
            Disponibilidade(segunda, time(8, 0), time(12, 0)),
            Disponibilidade(terca, time(8, 0), time(12, 0)),
            Disponibilidade(quarta, time(8, 0), time(12, 0)),
            Disponibilidade(quinta, time(13, 30), time(17, 30)),
        ]
        # (professor, nota)
        avaliacoes = [(1, 10), (2, 6), (3, 8)]

        status: list[StatusPersistencia] = []
        for disciplina in disciplinas:
            status.append(self.disciplina_dao.cadastrar(disciplina))
        for codigo, pre_requisito in pre_requisitos:
            status.append(self.disciplina_dao.adicionar_pre_requisito(codigo, pre_requisito))
        for professor in professores:
            status.append(self.professor_dao.cadastrar(professor))

        por_codigo = {disciplina.codigo: disciplina for disciplina in disciplinas}
        por_id = {professor.id: professor for professor in professores}
        for semestre, turma, codigo, professor_id, _ in ofertas:
            oferta = Oferta(0, semestre, turma, por_codigo[codigo], por_id[professor_id])
            status.append(self.oferta_dao.cadastrar(oferta))

        # O id da oferta é gerado pelo banco; por isso as ofertas são lidas de novo.
        salvas = self.oferta_dao.listar(self.disciplina_dao.listar(), self.professor_dao.listar())
        for semestre, turma, codigo, _, horarios in ofertas:
            for oferta in salvas:
                if (oferta.semestre, oferta.turma, oferta.disciplina.codigo) == (
                    semestre, turma, codigo
                ):
                    for dia, inicio, fim in horarios:
                        horario = Horario(dia, inicio, fim)
                        status.append(self.oferta_dao.registrar_horario(oferta.id, horario))

        status.append(self.estudante_dao.salvar(estudante))
        status.append(self.estudante_dao.atualizar_limite(estudante.id, 3))
        for codigo in concluidas:
            status.append(self.historico_dao.registrar(estudante.id, codigo))
        for disponibilidade in disponibilidades:
            status.append(self.disponibilidade_dao.registrar(estudante.id, disponibilidade))
        for professor_id, nota in avaliacoes:
            avaliacao = AvaliacaoProfessor(0, nota, "Avaliação de exemplo")
            status.append(
                self.professor_dao.registrar_avaliacao(estudante.id, professor_id, avaliacao)
            )

        if StatusPersistencia.ERRO in status:
            return ResultadoOperacao(False, "Não foi possível gravar todos os dados de exemplo.")
        return ResultadoOperacao(
            True,
            "Dados de exemplo carregados. Entre como Estudante com a identificação "
            f"{ESTUDANTE_EXEMPLO} e o nome Estudante Exemplo.",
        )
