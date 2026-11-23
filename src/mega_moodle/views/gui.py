from PySide6.QtCore import QTime, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTimeEdit,
    QWidget,
)

from mega_moodle.controllers.administrador_controller import AdministradorController
from mega_moodle.controllers.cadastro_controller import ESTUDANTE_EXEMPLO, CadastroController
from mega_moodle.controllers.estudante_controller import EstudanteController
from mega_moodle.controllers.resultado_operacao import ResultadoOperacao
from mega_moodle.models.avaliacao_professor import NOTA_MAXIMA, NOTA_MINIMA
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.estudante import MAX_LIMITE_DISCIPLINAS
from mega_moodle.models.horario import Horario
from mega_moodle.models.oferta import Oferta
from mega_moodle.models.tipo_disciplina import TipoDisciplina


class MegaMoodleWindow(QMainWindow):
    def __init__(self, controller: CadastroController) -> None:
        super().__init__()
        self.controller = controller
        self.administrador_controller: AdministradorController | None = None
        self.estudante_controller: EstudanteController | None = None
        self.professor_avaliacao_id: int | None = None
        self.erros: dict[QWidget, QLabel] = {}
        self.setWindowTitle("Mega Moodle")
        self.resize(800, 600)
        self.setCentralWidget(self._cadastro())

    @staticmethod
    def _formulario() -> tuple[QWidget, QFormLayout]:
        tela = QWidget()
        return tela, QFormLayout(tela)

    def _campo(
        self, form: QFormLayout, rotulo: str, campo: QWidget, obrigatorio: bool = True
    ) -> None:
        """RNF01: asterisco no campo obrigatório e mensagem de validação logo abaixo."""
        form.addRow(f"{rotulo} *" if obrigatorio else rotulo, campo)
        erro = QLabel(styleSheet="color: red")
        erro.hide()
        form.addRow(erro)
        self.erros[campo] = erro

    def _cadastro(self) -> QWidget:
        self.erros = {}
        tela, form = self._formulario()
        form.addRow(QLabel("Cadastro"))

        self.identificacao = QSpinBox(maximum=99999999)
        self.nome_usuario = QLineEdit()
        self.perfil = QComboBox()
        self.perfil.addItems(["Administrador", "Estudante"])

        self._campo(form, "Identificação", self.identificacao)
        self._campo(form, "Nome", self.nome_usuario)
        self._campo(form, "Perfil", self.perfil)
        form.addRow(self._botao("Cadastrar", self._cadastrar_usuario))
        form.addRow(self._botao("Carregar dados de exemplo", self._carregar_dados_exemplo))
        return tela

    def _carregar_dados_exemplo(self) -> None:
        resultado = self.controller.carregar_dados_exemplo()
        self._exibir_mensagem("Dados de exemplo", resultado.mensagem, resultado.sucesso)
        if resultado.sucesso:
            self.identificacao.setValue(ESTUDANTE_EXEMPLO)
            self.nome_usuario.setText("Estudante Exemplo")
            self.perfil.setCurrentText("Estudante")

    def _cadastrar_usuario(self) -> None:
        self._limpar_erros()
        perfil = self.perfil.currentText()
        resultado = self.controller.cadastrar_usuario(
            self.identificacao.value(), self.nome_usuario.text(), perfil
        )
        if not resultado.sucesso:
            self._exibir_erro("Cadastro", resultado, {"nome": self.nome_usuario})
            return

        self.administrador_controller = self.controller.administrador_controller
        self.estudante_controller = self.controller.estudante_controller
        tela = self._admin() if perfil == "Administrador" else self._estudante()
        self.setCentralWidget(tela)

    # ----- Administrador -----

    def _admin(self) -> QWidget:
        self.erros = {}
        tela, form = self._formulario()
        nome = self.administrador_controller.administrador.nome
        form.addRow(QLabel(f"Administrador: {nome}"), self._botao("Sair", self._voltar_cadastro))

        abas = QTabWidget()
        abas.addTab(self._aba_disciplinas(), "Disciplinas")
        abas.addTab(self._aba_pre_requisitos(), "Pré-requisitos")
        abas.addTab(self._aba_professores(), "Professores")
        abas.addTab(self._aba_ofertas(), "Ofertas")
        abas.addTab(self._aba_horarios(), "Horários")
        form.addRow(abas)

        self._atualizar_disciplinas()
        self._atualizar_professores()
        self._atualizar_ofertas()
        return tela

    def _aba_disciplinas(self) -> QWidget:
        tela, form = self._formulario()
        self.codigo = QLineEdit()
        self.nome_disciplina = QLineEdit()
        self.carga = QSpinBox(minimum=1, maximum=999, value=72)
        self.fase = QSpinBox(minimum=1, maximum=20)
        self.tipo = QComboBox()
        for tipo in TipoDisciplina:
            self.tipo.addItem(tipo.value, tipo)

        self._campo(form, "Código", self.codigo)
        self._campo(form, "Nome", self.nome_disciplina)
        self._campo(form, "Carga horária", self.carga)
        self._campo(form, "Fase", self.fase)
        self._campo(form, "Tipo", self.tipo)
        form.addRow(self._botao("Cadastrar disciplina", self._cadastrar_disciplina))

        self.lista = QListWidget()
        form.addRow(self.lista)
        return tela

    def _cadastrar_disciplina(self) -> None:
        self._limpar_erros()
        resultado = self.administrador_controller.cadastrar_disciplina(
            self.codigo.text(),
            self.nome_disciplina.text(),
            self.carga.value(),
            self.fase.value(),
            self.tipo.currentData(),
        )
        if not resultado.sucesso:
            campos = {"codigo": self.codigo, "nome": self.nome_disciplina}
            self._exibir_erro("Disciplina", resultado, campos)
            return

        self._atualizar_disciplinas()
        self.codigo.clear()
        self.nome_disciplina.clear()

    def _atualizar_disciplinas(self) -> None:
        disciplinas = self.administrador_controller.disciplinas
        self.lista.clear()
        for disciplina in disciplinas:
            self.lista.addItem(
                f"{disciplina.codigo} | {disciplina.nome} | "
                f"{disciplina.carga_horaria} h | {disciplina.fase_sugerida}ª fase | "
                f"{disciplina.tipo.value}"
            )
        for combo in (self.disciplina_pre_requisito, self.pre_requisito, self.disciplina_oferta):
            combo.clear()
            for disciplina in disciplinas:
                combo.addItem(f"{disciplina.codigo} - {disciplina.nome}", disciplina)

    def _aba_pre_requisitos(self) -> QWidget:
        tela, form = self._formulario()
        self.disciplina_pre_requisito = QComboBox()
        self.pre_requisito = QComboBox()
        self._campo(form, "Disciplina", self.disciplina_pre_requisito)
        self._campo(form, "Pré-requisito", self.pre_requisito)
        form.addRow(
            self._botao("Adicionar pré-requisito", self._adicionar_pre_requisito),
            self._botao("Remover pré-requisito", self._remover_pre_requisito),
        )

        self.lista_pre_requisitos = QListWidget()
        form.addRow("Pré-requisitos da disciplina", self.lista_pre_requisitos)
        self.disciplina_pre_requisito.currentIndexChanged.connect(
            self._atualizar_lista_pre_requisitos
        )
        return tela

    def _adicionar_pre_requisito(self) -> None:
        self._limpar_erros()
        resultado = self.administrador_controller.adicionar_pre_requisito(
            self.disciplina_pre_requisito.currentData(), self.pre_requisito.currentData()
        )
        self._mostrar_pre_requisitos(resultado)

    def _remover_pre_requisito(self) -> None:
        self._limpar_erros()
        resultado = self.administrador_controller.remover_pre_requisito(
            self.disciplina_pre_requisito.currentData(), self.pre_requisito.currentData()
        )
        self._mostrar_pre_requisitos(resultado)

    def _mostrar_pre_requisitos(self, resultado: ResultadoOperacao) -> None:
        if not resultado.sucesso:
            campos = {
                "disciplina": self.disciplina_pre_requisito,
                "pre_requisito": self.pre_requisito,
            }
            self._exibir_erro("Pré-requisito", resultado, campos)
            return
        self._atualizar_lista_pre_requisitos()

    def _atualizar_lista_pre_requisitos(self) -> None:
        self.lista_pre_requisitos.clear()
        disciplina = self.disciplina_pre_requisito.currentData()
        if disciplina is None:
            return
        for pre_requisito in disciplina.pre_requisitos:
            self.lista_pre_requisitos.addItem(f"{pre_requisito.codigo} - {pre_requisito.nome}")

    def _aba_professores(self) -> QWidget:
        tela, form = self._formulario()
        self.id_professor = QSpinBox(maximum=99999999)
        self.nome_professor = QLineEdit()
        self._campo(form, "Identificação", self.id_professor)
        self._campo(form, "Nome do professor", self.nome_professor)
        form.addRow(self._botao("Cadastrar professor", self._cadastrar_professor))

        self.lista_professores = QListWidget()
        form.addRow(self.lista_professores)
        return tela

    def _cadastrar_professor(self) -> None:
        self._limpar_erros()
        resultado = self.administrador_controller.cadastrar_professor(
            self.id_professor.value(), self.nome_professor.text()
        )
        if not resultado.sucesso:
            self._exibir_erro("Professor", resultado, {"nome": self.nome_professor})
            return

        self._atualizar_professores()
        self.nome_professor.clear()

    def _atualizar_professores(self) -> None:
        self.lista_professores.clear()
        self.professor_oferta.clear()
        for professor in self.administrador_controller.professores:
            texto = f"{professor.id} | {professor.nome}"
            self.lista_professores.addItem(texto)
            item = QListWidgetItem(texto, self.professor_oferta)
            item.setData(Qt.ItemDataRole.UserRole, professor)

    def _aba_ofertas(self) -> QWidget:
        tela, form = self._formulario()
        self.disciplina_oferta = QComboBox()
        self.semestre = QLineEdit()
        self.turma = QLineEdit()
        self.professor_oferta = QListWidget(maximumHeight=90)
        self.professor_oferta.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        self.dia_primeiro_horario = QComboBox()
        for dia in DiaSemana:
            self.dia_primeiro_horario.addItem(dia.value, dia)
        self.inicio_primeiro_horario = QTimeEdit(QTime(8, 0), displayFormat="HH:mm")
        self.fim_primeiro_horario = QTimeEdit(QTime(10, 0), displayFormat="HH:mm")
        self._campo(form, "Disciplina", self.disciplina_oferta)
        self._campo(form, "Semestre", self.semestre)
        self._campo(form, "Turma", self.turma)
        self._campo(form, "Professores", self.professor_oferta)
        self._campo(form, "Dia da primeira aula", self.dia_primeiro_horario)
        self._campo(form, "Início", self.inicio_primeiro_horario)
        self._campo(form, "Fim", self.fim_primeiro_horario)
        form.addRow(self._botao("Cadastrar oferta", self._cadastrar_oferta))

        self.lista_ofertas = QListWidget()
        form.addRow(self.lista_ofertas)
        return tela

    def _cadastrar_oferta(self) -> None:
        self._limpar_erros()
        try:
            horario = Horario(
                self.dia_primeiro_horario.currentData(),
                self.inicio_primeiro_horario.time().toPython(),
                self.fim_primeiro_horario.time().toPython(),
            )
        except ValueError as erro:
            self._exibir_erro(
                "Oferta", ResultadoOperacao(False, str(erro), campo="fim"),
                {"fim": self.fim_primeiro_horario},
            )
            return

        professores = [
            item.data(Qt.ItemDataRole.UserRole) for item in self.professor_oferta.selectedItems()
        ]
        resultado = self.administrador_controller.cadastrar_oferta(
            self.disciplina_oferta.currentData(),
            self.semestre.text(),
            self.turma.text(),
            professores[0] if professores else None,
            horarios=[horario],
            professores_adicionais=professores[1:],
        )
        if not resultado.sucesso:
            campos = {
                "disciplina": self.disciplina_oferta,
                "semestre": self.semestre,
                "turma": self.turma,
                "professor": self.professor_oferta,
                "fim": self.fim_primeiro_horario,
            }
            self._exibir_erro("Oferta", resultado, campos)
            return

        self._atualizar_ofertas()
        self.turma.clear()

    def _atualizar_ofertas(self) -> None:
        self.lista_ofertas.clear()
        self.oferta_horario.clear()
        for oferta in self.administrador_controller.ofertas:
            texto = f"{oferta.semestre} | {self._texto_oferta(oferta)}"
            self.lista_ofertas.addItem(texto)
            self.oferta_horario.addItem(texto, oferta)

    def _aba_horarios(self) -> QWidget:
        tela, form = self._formulario()
        self.oferta_horario = QComboBox()
        self.dia_horario = QComboBox()
        for dia in DiaSemana:
            self.dia_horario.addItem(dia.value, dia)
        self.inicio_horario = QTimeEdit(QTime(8, 0), displayFormat="HH:mm")
        self.fim_horario = QTimeEdit(QTime(10, 0), displayFormat="HH:mm")

        self._campo(form, "Oferta", self.oferta_horario)
        self._campo(form, "Dia", self.dia_horario)
        self._campo(form, "Início", self.inicio_horario)
        self._campo(form, "Fim", self.fim_horario)
        form.addRow(self._botao("Registrar horário", self._registrar_horario))

        self.lista_horarios = QListWidget()
        form.addRow("Horários da oferta", self.lista_horarios)
        self.oferta_horario.currentIndexChanged.connect(self._atualizar_lista_horarios)
        return tela

    def _registrar_horario(self) -> None:
        self._limpar_erros()
        resultado = self.administrador_controller.registrar_horario(
            self.oferta_horario.currentData(),
            self.dia_horario.currentData(),
            self.inicio_horario.time().toPython(),
            self.fim_horario.time().toPython(),
        )
        if not resultado.sucesso:
            campos = {"oferta": self.oferta_horario, "fim": self.fim_horario}
            self._exibir_erro("Horário", resultado, campos)
            return

        indice = self.oferta_horario.currentIndex()
        self._atualizar_ofertas()
        self.oferta_horario.setCurrentIndex(indice)

    def _atualizar_lista_horarios(self) -> None:
        self.lista_horarios.clear()
        oferta = self.oferta_horario.currentData()
        if oferta is None:
            return
        for horario in oferta.horarios:
            self.lista_horarios.addItem(
                f"{horario.dia_semana.value}: "
                f"{horario.hora_inicio:%H:%M} às {horario.hora_fim:%H:%M}"
            )

    # ----- Estudante -----

    def _estudante(self) -> QWidget:
        self.erros = {}
        tela, form = self._formulario()
        form.addRow(
            QLabel(f"Estudante: {self.estudante_controller.estudante.nome}"),
            self._botao("Sair", self._voltar_cadastro),
        )

        abas = QTabWidget()
        abas.addTab(self._aba_dados(), "Meus dados")
        abas.addTab(self._aba_consultas(), "Consultas")
        abas.addTab(self._aba_plano(), "Plano semestral")
        abas.addTab(self._aba_avaliar_professor(), "Avaliar professor")
        form.addRow(abas)
        return tela

    def _aba_dados(self) -> QWidget:
        tela, form = self._formulario()
        self.limite_atual = QLabel()
        limite = self.estudante_controller.estudante.limite_disciplinas
        self._atualizar_limite(limite)
        self.limite_disciplinas = QSpinBox(
            minimum=0,
            maximum=MAX_LIMITE_DISCIPLINAS,
            value=limite or 1,
        )
        form.addRow("Limite atual", self.limite_atual)
        self._campo(form, "Novo limite", self.limite_disciplinas)
        form.addRow(self._botao("Salvar limite", self._salvar_limite))

        self.dia = QComboBox()
        for dia in DiaSemana:
            self.dia.addItem(dia.value, dia)
        self.inicio = QTimeEdit(QTime(8, 0), displayFormat="HH:mm")
        self.fim = QTimeEdit(QTime(12, 0), displayFormat="HH:mm")

        self._campo(form, "Dia", self.dia)
        self._campo(form, "Início", self.inicio)
        self._campo(form, "Fim", self.fim)
        form.addRow(self._botao("Registrar", self._registrar_disponibilidade))

        self.lista = QListWidget()
        form.addRow(self.lista)
        self._atualizar_disponibilidades()

        self.disciplina_concluida = QComboBox()
        for disciplina in self.estudante_controller.catalogo_disciplinas:
            self.disciplina_concluida.addItem(
                f"{disciplina.codigo} - {disciplina.nome}", disciplina
            )
        self.botao_registrar_concluida = self._botao(
            "Registrar disciplina concluída", self._registrar_disciplina_concluida
        )
        tem_disciplinas = bool(self.estudante_controller.catalogo_disciplinas)
        self.disciplina_concluida.setEnabled(tem_disciplinas)
        self.botao_registrar_concluida.setEnabled(tem_disciplinas)

        self._campo(form, "Disciplina", self.disciplina_concluida)
        form.addRow(self.botao_registrar_concluida)

        self.lista_concluidas = QListWidget()
        form.addRow("Histórico", self.lista_concluidas)
        self.botao_remover_concluida = self._botao(
            "Remover do histórico", self._remover_disciplina_concluida
        )
        self.botao_remover_concluida.setEnabled(False)
        self.lista_concluidas.currentRowChanged.connect(
            lambda linha: self.botao_remover_concluida.setEnabled(linha >= 0)
        )
        form.addRow(self.botao_remover_concluida)
        self._atualizar_lista_concluidas(self.estudante_controller.estudante.disciplinas_concluidas)

        return tela

    def _registrar_disciplina_concluida(self) -> None:
        disciplina = self.disciplina_concluida.currentData()
        if disciplina is None:
            return

        resultado = self.estudante_controller.registrar_disciplina_concluida(disciplina)
        self._mostrar_resultado_historico(resultado)

    def _remover_disciplina_concluida(self) -> None:
        item = self.lista_concluidas.currentItem()
        if item is None:
            return
        disciplina = item.data(Qt.ItemDataRole.UserRole)
        self._mostrar_resultado_historico(
            self.estudante_controller.remover_disciplina_concluida(disciplina)
        )

    def _mostrar_resultado_historico(self, resultado: ResultadoOperacao) -> None:
        if resultado.sucesso and resultado.disciplinas is not None:
            self._atualizar_lista_concluidas(resultado.disciplinas)
            self._atualizar_plano_atual()
        self._exibir_mensagem("Disciplina concluída", resultado.mensagem, sucesso=resultado.sucesso)

    def _atualizar_lista_concluidas(self, disciplinas: list[Disciplina]) -> None:
        self.lista_concluidas.clear()
        for disciplina in disciplinas:
            item = QListWidgetItem(f"{disciplina.codigo} - {disciplina.nome}", self.lista_concluidas)
            item.setData(Qt.ItemDataRole.UserRole, disciplina)

    _atualizar_historico = _atualizar_lista_concluidas

    def _salvar_limite(self) -> None:
        resultado = self.estudante_controller.definir_limite_disciplinas(
            self.limite_disciplinas.value()
        )
        if not resultado.sucesso:
            self._exibir_mensagem("Limite de disciplinas", resultado.mensagem, sucesso=False)
            return

        self._atualizar_limite(resultado.limite)
        self._atualizar_plano_atual()
        self._exibir_mensagem("Limite de disciplinas", resultado.mensagem, sucesso=True)

    def _atualizar_limite(self, limite: int | None) -> None:
        self.limite_atual.setText(str(limite) if limite else "Não definido")

    def _registrar_disponibilidade(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.registrar_disponibilidade(
            self.dia.currentData(),
            self.inicio.time().toPython(),
            self.fim.time().toPython(),
        )
        if not resultado.sucesso:
            self._exibir_erro("Disponibilidade", resultado, {"fim": self.fim})
            return

        self._atualizar_disponibilidades()
        self._atualizar_plano_atual()

    def _atualizar_disponibilidades(self) -> None:
        self.lista.clear()
        for disponibilidade in self.estudante_controller.estudante.disponibilidades:
            self.lista.addItem(
                f"{disponibilidade.dia_semana.value}: "
                f"{disponibilidade.hora_inicio:%H:%M} às "
                f"{disponibilidade.hora_fim:%H:%M}"
            )

    def _aba_consultas(self) -> QWidget:
        tela, form = self._formulario()
        self.semestre_consulta = QComboBox()
        self.semestre_consulta.addItems(self.estudante_controller.semestres())
        self._campo(form, "Semestre", self.semestre_consulta)
        form.addRow(
            self._botao("Consultar ofertas", self._consultar_ofertas),
            self._botao("Consultar elegíveis", self._consultar_elegiveis),
        )
        self.lista_consulta = QListWidget()
        form.addRow("Resultados", self.lista_consulta)

        self.disciplina_pendencias = QComboBox()
        for disciplina in self.estudante_controller.catalogo_disciplinas:
            self.disciplina_pendencias.addItem(
                f"{disciplina.codigo} - {disciplina.nome}", disciplina
            )
        self._campo(form, "Disciplina", self.disciplina_pendencias)
        form.addRow(self._botao("Consultar pendências", self._consultar_pendencias))
        self.lista_pendencias = QListWidget()
        form.addRow("Pré-requisitos pendentes", self.lista_pendencias)
        return tela

    def _consultar_ofertas(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.consultar_ofertas(
            self.semestre_consulta.currentText()
        )
        if not resultado.sucesso:
            self._exibir_erro("Ofertas", resultado, {"semestre": self.semestre_consulta})
            return

        self.lista_consulta.clear()
        for oferta in resultado.ofertas:
            self.lista_consulta.addItem(self._texto_oferta(oferta))

    def _consultar_elegiveis(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.consultar_disciplinas_elegiveis(
            self.semestre_consulta.currentText()
        )
        if not resultado.sucesso:
            self._exibir_erro("Elegíveis", resultado, {"semestre": self.semestre_consulta})
            return

        self.lista_consulta.clear()
        for disciplina in resultado.disciplinas:
            self.lista_consulta.addItem(f"{disciplina.codigo} - {disciplina.nome}")

    def _consultar_pendencias(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.consultar_pre_requisitos_pendentes(
            self.disciplina_pendencias.currentData()
        )
        if not resultado.sucesso:
            campos = {"disciplina": self.disciplina_pendencias}
            self._exibir_erro("Pré-requisitos pendentes", resultado, campos)
            return

        self.lista_pendencias.clear()
        for disciplina in resultado.disciplinas:
            self.lista_pendencias.addItem(f"{disciplina.codigo} - {disciplina.nome}")

    def _aba_plano(self) -> QWidget:
        tela, form = self._formulario()
        self.semestre_plano = QComboBox()
        self.semestre_plano.addItems(self.estudante_controller.semestres())
        self._campo(form, "Semestre", self.semestre_plano)
        form.addRow(self._botao("Gerar sugestão", self._gerar_plano))

        self.oferta_plano = QComboBox()
        self._campo(form, "Oferta", self.oferta_plano)
        form.addRow(
            self._botao("Adicionar oferta", self._adicionar_oferta),
            self._botao("Remover oferta", self._remover_oferta),
        )
        form.addRow(self._botao("Validar plano", self._validar_plano))

        self.lista_plano = QListWidget()
        form.addRow("Plano atual", self.lista_plano)
        self.resultado_validacao = QLabel(wordWrap=True)
        form.addRow("Validação", self.resultado_validacao)

        self.semestre_plano.currentTextChanged.connect(self._atualizar_ofertas_plano)
        self._atualizar_ofertas_plano()
        return tela

    def _atualizar_ofertas_plano(self) -> None:
        self.oferta_plano.clear()
        resultado = self.estudante_controller.consultar_ofertas(
            self.semestre_plano.currentText()
        )
        if resultado.sucesso:
            for oferta in resultado.ofertas:
                self.oferta_plano.addItem(self._texto_oferta(oferta), oferta)
        self._atualizar_plano_atual()

    def _atualizar_plano_atual(self) -> None:
        semestre = self.semestre_plano.currentText()
        self._mostrar_plano(self.estudante_controller.selecionar_plano(semestre))

    def _gerar_plano(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.gerar_plano(self.semestre_plano.currentText())
        self._mostrar_plano(resultado)

    def _adicionar_oferta(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.adicionar_oferta(self.oferta_plano.currentData())
        self._mostrar_plano(resultado)

    def _remover_oferta(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.remover_oferta(self.oferta_plano.currentData())
        self._mostrar_plano(resultado)

    def _validar_plano(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.validar_plano()
        self._mostrar_plano(resultado)

    def _mostrar_plano(self, resultado: ResultadoOperacao) -> None:
        if not resultado.sucesso:
            campos = {"semestre": self.semestre_plano, "oferta": self.oferta_plano}
            self._exibir_erro("Plano semestral", resultado, campos)
            return

        self.lista_plano.clear()
        for prioridade, oferta in enumerate(resultado.ofertas, start=1):
            self.lista_plano.addItem(f"{self._texto_oferta(oferta)} | prioridade {prioridade}")
        self.resultado_validacao.setText(resultado.mensagem)

    def _aba_avaliar_professor(self) -> QWidget:
        tela, form = self._formulario()
        self.professor_avaliacao = QComboBox()
        for professor in self.estudante_controller.professores:
            self.professor_avaliacao.addItem(professor.nome, professor)
            if professor.id == self.professor_avaliacao_id:
                self.professor_avaliacao.setCurrentIndex(self.professor_avaliacao.count() - 1)
        self.nota = QSpinBox(minimum=NOTA_MINIMA, maximum=NOTA_MAXIMA)
        self.comentario = QLineEdit()

        self._campo(form, "Professor", self.professor_avaliacao)
        self._campo(form, "Nota", self.nota)
        self._campo(form, "Comentário", self.comentario, obrigatorio=False)
        form.addRow(self._botao("Registrar avaliação", self._avaliar_professor))

        self.media_professor = QLabel()
        self.lista_avaliacoes = QListWidget(wordWrap=True)
        form.addRow("Nota média", self.media_professor)
        form.addRow("Avaliações", self.lista_avaliacoes)
        self.professor_avaliacao.currentIndexChanged.connect(self._atualizar_avaliacoes)
        self._atualizar_avaliacoes()
        return tela

    def _atualizar_avaliacoes(self) -> None:
        professor = self.professor_avaliacao.currentData()
        self.lista_avaliacoes.clear()
        if professor is not None:
            self.professor_avaliacao_id = professor.id
        if professor is None or not professor.avaliacoes:
            self.media_professor.setText("Sem avaliações" if professor else "—")
            return

        media = f"{professor.nota_media:.1f}".replace(".", ",")
        self.media_professor.setText(f"{media} / {NOTA_MAXIMA}")
        for avaliacao in reversed(professor.avaliacoes):
            texto = f"Nota {avaliacao.nota}"
            if avaliacao.comentario:
                texto += f" | {avaliacao.comentario}"
            self.lista_avaliacoes.addItem(texto)

    def _avaliar_professor(self) -> None:
        self._limpar_erros()
        resultado = self.estudante_controller.avaliar_professor(
            self.professor_avaliacao.currentData(), self.nota.value(), self.comentario.text()
        )
        if not resultado.sucesso:
            campos = {"professor": self.professor_avaliacao, "nota": self.nota}
            self._exibir_erro("Avaliar professor", resultado, campos)
            return

        self.comentario.clear()
        self._atualizar_avaliacoes()
        self._exibir_mensagem("Avaliar professor", resultado.mensagem, sucesso=True)

    # ----- Comum -----

    @staticmethod
    def _texto_oferta(oferta: Oferta) -> str:
        horarios = ", ".join(
            f"{horario.dia_semana.value} {horario.hora_inicio:%H:%M}-{horario.hora_fim:%H:%M}"
            for horario in oferta.horarios
        )
        professores = ", ".join(professor.nome for professor in oferta.professores)
        return (
            f"{oferta.disciplina.codigo} - {oferta.disciplina.nome} | "
            f"Turma {oferta.turma} | {professores} | {horarios or 'Sem horário'}"
        )

    def _exibir_erro(
        self, titulo: str, resultado: ResultadoOperacao, campos: dict[str, QWidget]
    ) -> None:
        """Mostra a validação junto ao campo; outras falhas aparecem em uma caixa de diálogo."""
        campo = campos.get(resultado.campo)
        if campo is None:
            self._exibir_mensagem(titulo, resultado.mensagem, sucesso=False)
            return
        self.erros[campo].setText(resultado.mensagem)
        self.erros[campo].show()

    def _limpar_erros(self) -> None:
        for erro in self.erros.values():
            erro.hide()

    def _exibir_mensagem(self, titulo: str, mensagem: str, sucesso: bool = True) -> None:
        if sucesso:
            QMessageBox.information(self, titulo, mensagem)
        else:
            QMessageBox.warning(self, titulo, mensagem)

    @staticmethod
    def _botao(texto: str, acao) -> QPushButton:
        botao = QPushButton(texto)
        botao.clicked.connect(acao)
        return botao

    def _voltar_cadastro(self) -> None:
        self.administrador_controller = None
        self.estudante_controller = None
        self.setCentralWidget(self._cadastro())
