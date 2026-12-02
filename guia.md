## Gustavo

Dados de exemplo -> carregar_dados_exemplo() em cadastro_controller.py -> _carregar_dados_exemplo em gui.py

Definir pré-requisitos (RF02) -> adicionar_pre_requisito() / remover_pre_requisito() em administrador_controller.py -> _adicionar_pre_requisito / _remover_pre_requisito em gui.py

Cadastrar professor (RF13) -> cadastrar_professor() em administrador_controller.py -> _cadastrar_professor em gui.py

Cadastrar oferta (RF06, RN02) -> cadastrar_oferta() em administrador_controller.py -> _cadastrar_oferta em gui.py

Definir horários da oferta (RF10, RN03) -> registrar_horario() em administrador_controller.py -> _registrar_horario em gui.py

Verificar pré-requisitos (RN01) -> verificar_pre_requisitos() / obter_pre_requisitos_pendentes() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Verificar disponibilidade (RF04, RF09) -> verificar_disponibilidade() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Priorizar disciplinas (RN05) -> priorizar_ofertas() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Considerar nota do professor (RF15, RN06) -> considerar_nota_professor() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Detectar conflitos de horário (RN03, RF10) -> detectar_conflitos() em planejador_semestral.py -> gerar_plano() / validar_plano() em estudante_controller.py -> _gerar_plano / _validar_plano em gui.py

Verificar oferta (RN02) -> SEM MÉTODO PRÓPRIO: linha 90 de gerar_plano() e linha 118 de validar_plano() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Verificar limite de disciplinas (RN04) -> SEM MÉTODO PRÓPRIO: linha 98 de gerar_plano() e linha 134 de validar_plano() em planejador_semestral.py -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

# David

Consultar disciplinas ofertadas (RF06) -> consultar_ofertas() em estudante_controller.py -> _consultar_ofertas em gui.py

Consultar disciplinas elegíveis (RF07) -> consultar_disciplinas_elegiveis() em estudante_controller.py -> _consultar_elegiveis em gui.py

Consultar pré-requisitos pendentes (RF08) -> consultar_pre_requisitos_pendentes() em estudante_controller.py -> _consultar_pendencias em gui.py

Gerar plano semestral (RF09) -> gerar_plano() em estudante_controller.py -> _gerar_plano em gui.py

Alterar plano semestral (RF11, RF12) -> adicionar_oferta() / remover_oferta() em estudante_controller.py -> _adicionar_oferta / _remover_oferta em gui.py

Validar plano semestral (RF10, RF12) -> validar_plano() em estudante_controller.py -> _validar_plano em gui.py

Avaliar professor (RF14) -> avaliar_professor() em estudante_controller.py -> _avaliar_professor em gui.py

Remover do histórico (RF03) -> remover_disciplina_concluida() em estudante_controller.py -> _remover_disciplina_concluida em gui.py

# Entregas anteriores

Cadastrar disciplina (RF01) [entrega 1, passar rápido] -> cadastrar_disciplina() em administrador_controller.py -> _cadastrar_disciplina em gui.py

Informar disponibilidade (RF04) -> registrar_disponibilidade() em estudante_controller.py -> _registrar_disponibilidade em gui.py

Definir limite de disciplinas (RF05) -> definir_limite_disciplinas() em estudante_controller.py -> _salvar_limite em gui.py

Registrar disciplinas concluídas (RF03) -> registrar_disciplina_concluida() em estudante_controller.py -> _registrar_disciplina_concluida em gui.py
