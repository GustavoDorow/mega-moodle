import os
import unittest
from datetime import time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.main import criar_controller
from mega_moodle.models.dia_semana import DiaSemana
from mega_moodle.models.horario import Horario
from mega_moodle.models.tipo_disciplina import TipoDisciplina
from mega_moodle.views.gui import MegaMoodleWindow

SEGUNDA = DiaSemana.SEGUNDA


class PlanejamentoTest(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / "teste.db"
        cadastro = criar_controller(self.caminho)
        cadastro.cadastrar_usuario(1, "Admin", "Administrador")
        admin = cadastro.administrador_controller
        admin.cadastrar_disciplina("INE1", "Algoritmos", 72, 1, TipoDisciplina.OBRIGATORIA)
        admin.cadastrar_disciplina("INE2", "Estruturas", 72, 2, TipoDisciplina.OBRIGATORIA)
        admin.cadastrar_disciplina("INE3", "Optativa", 72, 1, TipoDisciplina.OPTATIVA)
        admin.cadastrar_disciplina("INE4", "Banco", 72, 3, TipoDisciplina.OBRIGATORIA)
        ine1, ine2, ine3, ine4 = admin.disciplinas
        self.assertTrue(admin.adicionar_pre_requisito(ine2, ine1).sucesso)
        self.assertFalse(admin.adicionar_pre_requisito(ine1, ine1).sucesso)
        admin.cadastrar_professor(10, "Ana")
        admin.cadastrar_professor(11, "Bruno")
        ana, bruno = admin.professores
        # INE3 tem duas turmas com o mesmo horário; a nota do professor desempata.
        for disciplina, turma, professor, inicio in [
            (ine1, "01", ana, 8), (ine2, "01", ana, 10), (ine3, "01", ana, 14),
            (ine3, "02", bruno, 14), (ine4, "01", ana, 8),
        ]:
            horario = Horario(SEGUNDA, time(inicio), time(inicio + 2))
            self.assertTrue(
                admin.cadastrar_oferta(disciplina, "2027.1", turma, professor, [horario]).sucesso
            )

        self.cadastro = criar_controller(self.caminho)
        self.cadastro.cadastrar_usuario(2, "David", "Estudante")
        self.estudante = self.cadastro.estudante_controller
        self.estudante.registrar_disponibilidade(SEGUNDA, time(8), time(18))

    def codigos(self, itens):
        return [getattr(item, "disciplina", item).codigo for item in itens]

    def test_dados_do_administrador_persistem_ao_reabrir(self):
        self.cadastro.cadastrar_usuario(1, "Admin", "Administrador")
        admin = self.cadastro.administrador_controller
        self.assertEqual(self.codigos(admin.disciplinas[1].pre_requisitos), ["INE1"])
        self.assertEqual(len(admin.ofertas), 5)
        self.assertEqual(admin.ofertas[0].horarios[0].hora_inicio, time(8))
        self.assertEqual(self.estudante.semestres(), ["2027.1"])

    def test_elegiveis_e_pendentes_seguem_historico(self):
        ine1, ine2 = self.estudante.catalogo_disciplinas[:2]
        elegiveis = self.estudante.consultar_disciplinas_elegiveis("2027.1").disciplinas
        self.assertEqual(self.codigos(elegiveis), ["INE1", "INE3", "INE4"])
        self.assertEqual(self.codigos(self.estudante.consultar_pre_requisitos_pendentes(ine2).disciplinas), ["INE1"])

        self.estudante.registrar_disciplina_concluida(ine1)
        elegiveis = self.estudante.consultar_disciplinas_elegiveis("2027.1").disciplinas
        self.assertEqual(self.codigos(elegiveis), ["INE2", "INE3", "INE4"])
        self.assertEqual(self.estudante.consultar_pre_requisitos_pendentes(ine2).disciplinas, [])

    def test_gerar_plano_prioriza_e_respeita_regras(self):
        self.assertFalse(self.estudante.gerar_plano("2027.1").sucesso)  # limite não definido
        professor = self.estudante.professores[1]  # Bruno
        self.assertFalse(self.estudante.avaliar_professor(professor, 11, "").sucesso)
        self.assertTrue(self.estudante.avaliar_professor(professor, 9, "Ótimo").sucesso)
        self.assertEqual(professor.nota_media, 9)

        self.estudante.definir_limite_disciplinas(2)
        resultado = self.estudante.gerar_plano("2027.1")
        # INE1 (fase 1) antes de INE4 (fase 3); INE2 falta pré-requisito; INE4 conflita com INE1.
        self.assertEqual(self.codigos(resultado.ofertas), ["INE1", "INE3"])
        self.assertEqual(resultado.ofertas[1].professor.nome, "Bruno")  # RN06
        self.assertEqual(resultado.mensagem, "Plano válido.")

    def test_alterar_plano_revalida(self):
        self.estudante.definir_limite_disciplinas(1)
        ofertas = self.estudante.consultar_ofertas("2027.1").ofertas
        self.estudante.adicionar_oferta(ofertas[0])  # INE1 segunda 8h
        resultado = self.estudante.adicionar_oferta(ofertas[4])  # INE4 segunda 8h
        self.assertIn("Conflito de horário: INE1 e INE4.", resultado.mensagem)
        self.assertIn("Limite: o plano tem 2 disciplina(s) e o limite é 1.", resultado.mensagem)
        resultado = self.estudante.adicionar_oferta(ofertas[1])  # INE2 sem INE1 concluída
        self.assertIn("Pré-requisitos: INE2 exige INE1.", resultado.mensagem)

        self.estudante.remover_oferta(ofertas[4])
        resultado = self.estudante.remover_oferta(ofertas[1])
        self.assertEqual(resultado.mensagem, "Plano válido.")
        self.assertFalse(self.estudante.adicionar_oferta(ofertas[0]).sucesso)  # já está no plano

    def test_falha_ao_salvar_avaliacao_nao_altera_media(self):
        professor = self.estudante.professores[0]
        with patch.object(
            self.estudante.professor_dao, "registrar_avaliacao",
            return_value=StatusPersistencia.ERRO,
        ):
            self.assertFalse(self.estudante.avaliar_professor(professor, 10, "").sucesso)
        self.assertEqual(professor.avaliacoes, [])
        self.assertEqual(self.estudante.estudante.avaliacoes_realizadas, [])

    def test_planos_por_semestre_persistem_com_id_e_ordem(self):
        self.cadastro.cadastrar_usuario(1, "Admin", "Administrador")
        admin = self.cadastro.administrador_controller
        self.assertTrue(admin.cadastrar_oferta(
            admin.disciplinas[0], "2027.2", "01", admin.professores[0],
            [Horario(SEGUNDA, time(8), time(10))],
        ).sucesso)
        self.cadastro.cadastrar_usuario(2, "David", "Estudante")
        estudante = self.cadastro.estudante_controller
        estudante.definir_limite_disciplinas(2)
        primeiro = estudante.gerar_plano("2027.1")
        primeiro_id = estudante.plano.id
        self.assertGreater(primeiro_id, 0)
        self.assertTrue(estudante.gerar_plano("2027.2").sucesso)
        self.assertNotEqual(estudante.plano.id, primeiro_id)

        reaberto = criar_controller(self.caminho)
        reaberto.cadastrar_usuario(2, "David", "Estudante")
        estudante = reaberto.estudante_controller
        resultado = estudante.selecionar_plano("2027.1")
        self.assertEqual(estudante.plano.id, primeiro_id)
        self.assertEqual(self.codigos(resultado.ofertas), self.codigos(primeiro.ofertas))
        self.assertTrue(estudante.remover_oferta(resultado.ofertas[0]).sucesso)
        self.assertEqual(estudante.plano.id, primeiro_id)
        self.assertEqual(self.codigos(estudante.selecionar_plano("2027.2").ofertas), ["INE1"])

        reaberto.cadastrar_usuario(3, "Outro estudante", "Estudante")
        self.assertEqual(reaberto.estudante_controller.estudante.planos_semestrais, [])

    def test_inclusao_manual_acusa_aula_fora_da_disponibilidade(self):
        self.cadastro.cadastrar_usuario(3, "Outro estudante", "Estudante")
        estudante = self.cadastro.estudante_controller
        estudante.definir_limite_disciplinas(1)
        oferta = estudante.consultar_ofertas("2027.1").ofertas[0]
        self.assertEqual(estudante.gerar_plano("2027.1").ofertas, [])
        resultado = estudante.adicionar_oferta(oferta)
        self.assertIn("Disponibilidade", resultado.mensagem)
        self.assertFalse(estudante.plano.valido)

    def test_oferta_exige_horario_e_preserva_todos_os_professores(self):
        self.cadastro.cadastrar_usuario(1, "Admin", "Administrador")
        admin = self.cadastro.administrador_controller
        ana, bruno = admin.professores
        disciplina = admin.disciplinas[0]
        self.assertFalse(admin.cadastrar_oferta(disciplina, "2027.2", "01", ana).sucesso)
        self.assertTrue(admin.cadastrar_oferta(
            disciplina, "2027.2", "01", ana, [Horario(SEGUNDA, time(8), time(10))],
            professores_adicionais=[ana, bruno, bruno],
        ).sucesso)

        reaberto = criar_controller(self.caminho)
        reaberto.cadastrar_usuario(2, "David", "Estudante")
        oferta = reaberto.estudante_controller.consultar_ofertas("2027.2").ofertas[0]
        self.assertEqual([professor.id for professor in oferta.professores], [ana.id, bruno.id])
        self.assertEqual(len(oferta.horarios), 1)

    def test_remover_concluida_e_recuperar_avaliacoes_por_estudante(self):
        disciplina = self.estudante.catalogo_disciplinas[0]
        professor = self.estudante.professores[0]
        self.assertTrue(self.estudante.registrar_disciplina_concluida(disciplina).sucesso)
        self.assertTrue(self.estudante.avaliar_professor(professor, 8, "Aula clara").sucesso)
        self.assertTrue(self.estudante.remover_disciplina_concluida(disciplina).sucesso)
        reaberto = criar_controller(self.caminho)
        reaberto.cadastrar_usuario(2, "David", "Estudante")
        estudante = reaberto.estudante_controller.estudante
        self.assertEqual(estudante.disciplinas_concluidas, [])
        self.assertEqual([avaliacao.nota for avaliacao in estudante.avaliacoes_realizadas], [8])
        reaberto.cadastrar_usuario(3, "Outro estudante", "Estudante")
        self.assertEqual(reaberto.estudante_controller.estudante.avaliacoes_realizadas, [])


class PlanejamentoGUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_campo_obrigatorio_mostra_mensagem_junto_ao_campo(self):
        with TemporaryDirectory() as pasta:
            janela = MegaMoodleWindow(criar_controller(Path(pasta) / "teste.db"))
            self.addCleanup(janela.close)
            janela.nome_usuario.setText("Admin")
            janela._cadastrar_usuario()
            with patch("mega_moodle.views.gui.QMessageBox.warning") as aviso:
                janela._cadastrar_professor()
                aviso.assert_not_called()
            self.assertEqual(janela.erros[janela.nome_professor].text(), "Informe o nome do professor.")
            self.assertFalse(janela.erros[janela.nome_professor].isHidden())

    def test_avaliacao_aparece_para_outro_estudante_ao_trocar_perfil(self):
        with TemporaryDirectory() as pasta:
            cadastro = criar_controller(Path(pasta) / "teste.db")
            self.assertTrue(cadastro.carregar_dados_exemplo().sucesso)
            janela = MegaMoodleWindow(cadastro)
            self.addCleanup(janela.close)

            def abrir_perfil(identificacao):
                janela.identificacao.setValue(identificacao)
                janela.nome_usuario.setText("Estudante")
                janela.perfil.setCurrentText("Estudante")
                janela._cadastrar_usuario()

            abrir_perfil(1001)
            janela.professor_avaliacao.setCurrentText("Carla Dias")
            janela.nota.setValue(7)
            janela.comentario.setText("Comentário novo")
            with patch.object(janela, "_exibir_mensagem"):
                janela._avaliar_professor()

            janela._voltar_cadastro()
            abrir_perfil(1002)
            self.assertEqual(janela.professor_avaliacao.currentText(), "Carla Dias")
            self.assertEqual(janela.media_professor.text(), "7,5 / 10")
            self.assertEqual(janela.lista_avaliacoes.item(0).text(), "Nota 7 | Comentário novo")


class DadosExemploTest(unittest.TestCase):
    def test_dados_exemplo_carregam_uma_vez_e_geram_plano(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        cadastro = criar_controller(Path(pasta.name) / "teste.db")
        self.assertTrue(cadastro.carregar_dados_exemplo().sucesso)
        self.assertFalse(cadastro.carregar_dados_exemplo().sucesso)

        cadastro.cadastrar_usuario(1001, "Estudante Exemplo", "Estudante")
        resultado = cadastro.estudante_controller.gerar_plano("2026.1")
        codigos = [oferta.disciplina.codigo for oferta in resultado.ofertas]
        self.assertEqual(codigos, ["INE5403", "INE5404", "INE5453"])
        self.assertEqual(resultado.mensagem, "Plano válido.")
