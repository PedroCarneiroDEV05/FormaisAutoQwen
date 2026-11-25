"""Interface de linha de comando (CLI) para o tutor de AFDs FormaisAutoQwen."""

from __future__ import annotations

from pathlib import Path

from .tutor import TutorAFD

EXEMPLO_TEXTO_VALIDO = """nome = AFD Binário Terminado em 1
Q = {q0, q1}
Sigma = {0, 1}
q0 = q0
F = {q1}
delta(q0, 0) = q0
delta(q0, 1) = q1
delta(q1, 0) = q0
delta(q1, 1) = q1"""

EXEMPLO_TEXTO_INVALIDO = """nome = Autômato com Não Determinismo e Transição Faltante
Q = {A, B}
Sigma = {0, 1}
q0 = A
F = {B}
A, 0 -> A
A, 1 -> B
B, 1 -> A
B, 1 -> B"""

AJUDA_CLI = """
Comandos disponíveis no Tutor FormaisAutoQwen:
  /afd           - Informar um novo AFD (formato texto ou JSON)
  /arquivo PATH  - Carregar e validar AFD de um arquivo (.json ou .txt)
  /exemplo       - Carregar AFD de exemplo válido (palavras terminadas em 1)
  /exemplo-erro  - Carregar exemplo inválido (não determinístico + incompleto)
  /validar       - Exibir diagnóstico estrutural completo do AFD atual
  /completar     - Completar AFD determinístico incompleto usando estado poço
  /testar PAL    - Simular uma ou mais palavras (use "" ou ε para palavra vazia)
  /status        - Verificar disponibilidade do Qwen3-0.6B e adaptador LoRA
  /carregar-llm  - Tentar carregar o modelo Qwen3-0.6B (+ LoRA se configurado)
  /ajuda         - Mostrar esta lista de comandos
  /sair          - Encerrar o tutor

Qualquer texto digitado sem '/' será enviado como pergunta ao tutor.
""".strip()


def _ler_bloco_multilinha() -> str:
    print("Cole a definição do AFD (texto ou JSON). Digite 'FIM' em uma linha isolada para concluir:")
    linhas: list[str] = []
    while True:
        try:
            linha = input()
        except EOFError:
            break
        if linha.strip().upper() == "FIM":
            break
        linhas.append(linha)
    return "\n".join(linhas)


def executar_cli(tutor: TutorAFD) -> None:
    """Executa o loop interativo do tutor de AFDs no terminal."""
    print("=" * 68)
    print("FormaisAutoQwen V3 — Tutor de Autômatos Finitos Determinísticos")
    print("=" * 68)
    status = tutor.status_modelo()
    print(f"Status LLM: {status.mensagem}")
    print("Digite /ajuda para ver os comandos ou faça uma pergunta.\n")

    while True:
        try:
            entrada = input("Você> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando tutor.")
            break

        if not entrada:
            continue

        if entrada in {"/sair", "/exit", "/quit"}:
            print("Encerrando tutor.")
            break

        if entrada == "/ajuda":
            print(f"\n{AJUDA_CLI}\n")
            continue

        if entrada == "/status":
            st = tutor.status_modelo()
            print(f"\n[Status do Modelo]\n- Mensagem: {st.mensagem}")
            print(f"- Dispositivo: {st.dispositivo_detectado}")
            print(f"- Carregado em memória: {'Sim' if st.modelo_carregado else 'Não'}")
            print(f"- Adaptador LoRA: {st.adaptador_configurado or '(nenhum)'}\n")
            continue

        if entrada == "/carregar-llm":
            print("\nTentando carregar Qwen3-0.6B...")
            try:
                st = tutor.carregar_modelo_llm()
                print(f"Sucesso: {st.mensagem}\n")
            except Exception as exc:
                print(f"Não foi possível carregar o LLM: {exc}\n")
            continue

        if entrada == "/exemplo":
            val = tutor.carregar_afd_texto(EXEMPLO_TEXTO_VALIDO)
            print(f"\nExemplo válido carregado:\n{EXEMPLO_TEXTO_VALIDO}\n")
            print(f"{val.resumo_didatico()}\n")
            continue

        if entrada == "/exemplo-erro":
            val = tutor.carregar_afd_texto(EXEMPLO_TEXTO_INVALIDO)
            print(f"\nExemplo inválido carregado:\n{EXEMPLO_TEXTO_INVALIDO}\n")
            print(f"{val.resumo_didatico()}\n")
            continue

        if entrada == "/afd":
            bloco = _ler_bloco_multilinha()
            try:
                if bloco.lstrip().startswith("{"):
                    val = tutor.carregar_afd_json(bloco)
                else:
                    val = tutor.carregar_afd_texto(bloco)
                print(f"\n{val.resumo_didatico()}\n")
            except Exception as exc:
                print(f"\nErro ao interpretar o AFD: {exc}\n")
            continue

        if entrada.startswith("/arquivo"):
            partes = entrada.split(maxsplit=1)
            if len(partes) < 2:
                print("\nUso: /arquivo caminho/para/afd.json\n")
                continue
            try:
                val = tutor.carregar_afd_arquivo(Path(partes[1].strip()))
                print(f"\n{val.resumo_didatico()}\n")
            except Exception as exc:
                print(f"\nErro ao carregar arquivo: {exc}\n")
            continue

        if entrada == "/validar":
            if tutor.validacao_atual is None:
                print("\nNenhum AFD carregado. Use /afd, /arquivo ou /exemplo.\n")
            else:
                print(f"\n{tutor.validacao_atual.resumo_didatico()}\n")
            continue

        if entrada == "/completar":
            try:
                val = tutor.completar_afd_atual()
                print("\nAFD completado com estado poço:")
                if tutor.afd_atual:
                    print(tutor.afd_atual.formatar_definicao_formal())
                print(f"\n{val.resumo_didatico()}\n")
            except Exception as exc:
                print(f"\n{exc}\n")
            continue

        if entrada.startswith("/testar"):
            resto = entrada[len("/testar"):].strip()
            palavras = ['""'] if resto == '""' else (resto.split() if resto else [""])
            for p in palavras:
                palavra_real = "" if p == '""' else p
                try:
                    res = tutor.simular_palavra(palavra_real)
                    print(f"\n{res.explicacao_didatica()}\n")
                except Exception as exc:
                    print(f"\nErro na simulação: {exc}\n")
                    break
            continue

        if entrada.startswith("/"):
            print(f"\nComando desconhecido: {entrada}. Digite /ajuda.\n")
            continue

        resposta = tutor.perguntar(entrada)
        print(f"\nTutor ({resposta.origem})> {resposta.texto}\n")
