from mega_moodle.daos.banco_dados import BancoDados
from mega_moodle.daos.status_persistencia import StatusPersistencia
from mega_moodle.models.disciplina import Disciplina
from mega_moodle.models.tipo_disciplina import TipoDisciplina


class DisciplinaDAO:
    def __init__(self, banco: BancoDados) -> None:
        self.banco = banco

    def cadastrar(self, disciplina: Disciplina) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO disciplina (codigo, nome, carga_horaria, fase_sugerida, tipo)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (codigo) DO NOTHING
            """,
            (
                disciplina.codigo,
                disciplina.nome,
                disciplina.carga_horaria,
                disciplina.fase_sugerida,
                disciplina.tipo.value,
            ),
        )
        if linhas == 1:
            return StatusPersistencia.OK
        if linhas == 0:
            return StatusPersistencia.DUPLICADO
        return StatusPersistencia.ERRO

    def listar(self) -> list[Disciplina]:
        linhas = self.banco.consultar("SELECT * FROM disciplina ORDER BY codigo")
        disciplinas = [
            Disciplina(
                codigo=linha["codigo"],
                nome=linha["nome"],
                carga_horaria=linha["carga_horaria"],
                fase_sugerida=linha["fase_sugerida"],
                tipo=TipoDisciplina(linha["tipo"]),
            )
            for linha in linhas
        ]
        # Liga cada disciplina aos objetos dos seus pré-requisitos.
        por_codigo = {disciplina.codigo: disciplina for disciplina in disciplinas}
        linhas = self.banco.consultar(
            "SELECT * FROM pre_requisito ORDER BY pre_requisito_codigo"
        )
        for linha in linhas:
            disciplina = por_codigo[linha["disciplina_codigo"]]
            disciplina.pre_requisitos.append(por_codigo[linha["pre_requisito_codigo"]])
        return disciplinas

    def adicionar_pre_requisito(
        self, codigo_disciplina: str, codigo_pre_requisito: str
    ) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            INSERT INTO pre_requisito (disciplina_codigo, pre_requisito_codigo)
            VALUES (?, ?)
            ON CONFLICT (disciplina_codigo, pre_requisito_codigo) DO NOTHING
            """,
            (codigo_disciplina, codigo_pre_requisito),
        )
        if linhas == 1:
            return StatusPersistencia.OK
        if linhas == 0:
            return StatusPersistencia.DUPLICADO
        return StatusPersistencia.ERRO

    def remover_pre_requisito(
        self, codigo_disciplina: str, codigo_pre_requisito: str
    ) -> StatusPersistencia:
        linhas = self.banco.executar_atualizacao(
            """
            DELETE FROM pre_requisito
            WHERE disciplina_codigo = ? AND pre_requisito_codigo = ?
            """,
            (codigo_disciplina, codigo_pre_requisito),
        )
        return StatusPersistencia.OK if linhas == 1 else StatusPersistencia.ERRO
