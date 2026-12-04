"""Interface Web local opcional usando apenas a biblioteca padrão (http.server)."""

from __future__ import annotations

import json
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .cli import EXEMPLO_TEXTO_INVALIDO, EXEMPLO_TEXTO_VALIDO
from .tutor import TutorAFD

HTML_PAGINA = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>FormaisAutoQwen V4 — Tutor de AFDs</title>
  <style>
    :root {
      --bg: #0f172a;
      --card: #1e293b;
      --border: #334155;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --ok: #22c55e;
      --err: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      padding: 20px;
    }
    header {
      max-width: 1200px;
      margin: 0 auto 16px auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }
    h1 { font-size: 1.35rem; margin: 0; }
    .badge {
      padding: 6px 12px;
      border-radius: 999px;
      background: var(--card);
      border: 1px solid var(--border);
      font-size: 0.85rem;
      color: var(--muted);
    }
    .grid {
      max-width: 1200px;
      margin: 0 auto;
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
    }
    @media (max-width: 900px) {
      .grid { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    h2 { font-size: 1.05rem; margin: 0; color: var(--accent); }
    textarea, input[type="text"] {
      width: 100%;
      background: #0b1220;
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.9rem;
    }
    textarea { min-height: 185px; resize: vertical; }
    .row { display: flex; gap: 8px; flex-wrap: wrap; }
    button {
      background: var(--accent);
      color: #082f49;
      border: none;
      border-radius: 8px;
      padding: 8px 14px;
      font-weight: 600;
      cursor: pointer;
    }
    button.sec {
      background: #334155;
      color: var(--text);
    }
    pre {
      margin: 0;
      background: #0b1220;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      white-space: pre-wrap;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.85rem;
      max-height: 280px;
      overflow-y: auto;
    }
    .chat-log {
      flex: 1;
      min-height: 300px;
      max-height: 440px;
      overflow-y: auto;
      background: #0b1220;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 12px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .msg {
      padding: 10px 12px;
      border-radius: 8px;
      white-space: pre-wrap;
      font-size: 0.9rem;
      line-height: 1.45;
    }
    .msg.user { background: #1d4ed8; align-self: flex-end; max-width: 85%; }
    .msg.tutor { background: #1e293b; border: 1px solid var(--border); align-self: flex-start; max-width: 95%; }
    .ok { color: var(--ok); }
    .err { color: var(--err); }
  </style>
</head>
<body>
  <header>
    <h1>FormaisAutoQwen V4 — Tutor de AFDs</h1>
    <div class="badge" id="statusBadge">Verificando status do modelo...</div>
  </header>

  <main class="grid">
    <section class="card">
      <h2>1. Definição, Validação e Simulação de AFD</h2>
      <div class="row">
        <button class="sec" onclick="carregarExemplo('valido')">Exemplo Válido</button>
        <button class="sec" onclick="carregarExemplo('invalido')">Exemplo Inválido</button>
        <button onclick="validarAFD()">Validar AFD</button>
        <button class="sec" onclick="completarAFD()">Completar c/ Estado Poço</button>
      </div>
      <textarea id="afdInput" placeholder="Informe o AFD em texto (Q=..., Sigma=..., delta(...)=...) ou JSON"></textarea>
      <pre id="validacaoOut">Carregue ou informe um AFD e clique em "Validar AFD".</pre>

      <h2>2. Testar Palavra</h2>
      <div class="row">
        <input id="palavraInput" type="text" placeholder="Ex.: 1101, 100 ou ε (vazio para palavra vazia)" style="flex:1" />
        <button onclick="simularPalavra()">Simular</button>
      </div>
      <pre id="simulacaoOut">O passo a passo da simulação aparecerá aqui.</pre>
    </section>

    <section class="card">
      <h2>3. Conversar com o Tutor</h2>
      <div class="chat-log" id="chatLog">
        <div class="msg tutor">Olá! Você pode validar e simular AFDs à esquerda e tirar dúvidas comigo aqui.</div>
      </div>
      <div class="row">
        <input id="chatInput" type="text" placeholder="Pergunte sobre AFDs ou sobre o autômato carregado..." style="flex:1"
               onkeydown="if(event.key==='Enter'){enviarPergunta()}" />
        <button onclick="enviarPergunta()">Enviar</button>
      </div>
    </section>
  </main>

  <script>
    const EXEMPLO_VALIDO = __EXEMPLO_VALIDO__;
    const EXEMPLO_INVALIDO = __EXEMPLO_INVALIDO__;

    async function api(rota, body = null) {
      const opts = body === null
        ? { method: 'GET' }
        : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
      const resp = await fetch(rota, opts);
      return await resp.json();
    }

    async function atualizarStatus() {
      const st = await api('/api/status');
      const el = document.getElementById('statusBadge');
      el.textContent = st.modelo_carregado
        ? `LLM ativo: ${st.base_model_id}`
        : `Motor Simbólico ativo (LLM offline)`;
    }

    function carregarExemplo(tipo) {
      document.getElementById('afdInput').value = tipo === 'valido' ? EXEMPLO_VALIDO : EXEMPLO_INVALIDO;
      validarAFD();
    }

    async function validarAFD() {
      const texto = document.getElementById('afdInput').value;
      const res = await api('/api/validar', { texto });
      document.getElementById('validacaoOut').textContent = res.erro ? `Erro: ${res.erro}` : res.resumo;
    }

    async function completarAFD() {
      const res = await api('/api/completar', {});
      if (res.erro) {
        document.getElementById('validacaoOut').textContent = `Erro: ${res.erro}`;
        return;
      }
      document.getElementById('validacaoOut').textContent = `${res.definicao}\n\n${res.resumo}`;
    }

    async function simularPalavra() {
      const palavra = document.getElementById('palavraInput').value;
      const res = await api('/api/simular', { palavra });
      document.getElementById('simulacaoOut').textContent = res.erro ? `Erro: ${res.erro}` : res.explicacao;
    }

    async function enviarPergunta() {
      const input = document.getElementById('chatInput');
      const pergunta = input.value.trim();
      if (!pergunta) return;
      input.value = '';
      const log = document.getElementById('chatLog');
      log.innerHTML += `<div class="msg user"></div>`;
      log.lastElementChild.textContent = pergunta;

      const placeholder = document.createElement('div');
      placeholder.className = 'msg tutor';
      placeholder.textContent = 'Gerando resposta...';
      log.appendChild(placeholder);
      log.scrollTop = log.scrollHeight;

      try {
        const res = await api('/api/chat', { pergunta });
        placeholder.textContent = `[${res.origem}] ${res.texto}`;
      } catch (err) {
        placeholder.textContent = `Erro ao consultar tutor: ${err}`;
      }
      log.scrollTop = log.scrollHeight;
    }

    carregarExemplo('valido');
    atualizarStatus();
  </script>
</body>
</html>
"""


class TutorHTTPHandler(BaseHTTPRequestHandler):
    """Manipulador HTTP para a interface web local do TutorAFD."""

    def __init__(self, *args: Any, tutor: TutorAFD, **kwargs: Any) -> None:
        self.tutor = tutor
        super().__init__(*args, **kwargs)

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _enviar_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        corpo = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _ler_json(self) -> dict[str, Any]:
        tamanho = int(self.headers.get("Content-Length", "0"))
        bruto = self.rfile.read(tamanho) if tamanho > 0 else b"{}"
        return json.loads(bruto.decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/":
            pagina = (
                HTML_PAGINA
                .replace("__EXEMPLO_VALIDO__", json.dumps(EXEMPLO_TEXTO_VALIDO, ensure_ascii=False))
                .replace("__EXEMPLO_INVALIDO__", json.dumps(EXEMPLO_TEXTO_INVALIDO, ensure_ascii=False))
            ).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(pagina)))
            self.end_headers()
            self.wfile.write(pagina)
            return

        if self.path == "/api/status":
            st = self.tutor.status_modelo()
            self._enviar_json(
                {
                    "modelo_carregado": st.modelo_carregado,
                    "pronto_para_carregar": st.pronto_para_carregar,
                    "dispositivo": st.dispositivo_detectado,
                    "base_model_id": self.tutor.qwen.config.base_model_id,
                    "adaptador": st.adaptador_configurado,
                    "mensagem": st.mensagem,
                }
            )
            return

        self._enviar_json({"erro": "Rota não encontrada."}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        try:
            dados = self._ler_json()
        except Exception as exc:
            self._enviar_json({"erro": f"JSON inválido: {exc}"}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/validar":
            texto = str(dados.get("texto", ""))
            try:
                if texto.lstrip().startswith("{"):
                    val = self.tutor.carregar_afd_json(texto)
                else:
                    val = self.tutor.carregar_afd_texto(texto)
                self._enviar_json(
                    {
                        "valido_como_afd": val.valido_como_afd,
                        "deterministico": val.deterministico,
                        "completo": val.completo,
                        "resumo": val.resumo_didatico(),
                    }
                )
            except Exception as exc:
                self._enviar_json({"erro": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/completar":
            try:
                val = self.tutor.completar_afd_atual()
                definicao = self.tutor.afd_atual.formatar_definicao_formal() if self.tutor.afd_atual else ""
                self._enviar_json({"definicao": definicao, "resumo": val.resumo_didatico()})
            except Exception as exc:
                self._enviar_json({"erro": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/simular":
            palavra = str(dados.get("palavra", ""))
            try:
                res = self.tutor.simular_palavra(palavra)
                self._enviar_json(
                    {
                        "sucesso_execucao": res.sucesso_execucao,
                        "aceita": res.aceita,
                        "estado_final_alcancado": res.estado_final_alcancado,
                        "explicacao": res.explicacao_didatica(),
                    }
                )
            except Exception as exc:
                self._enviar_json({"erro": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/chat":
            pergunta = str(dados.get("pergunta", ""))
            resp = self.tutor.perguntar(pergunta)
            self._enviar_json(
                {
                    "origem": resp.origem,
                    "texto": resp.texto,
                    "llm_disponivel": resp.llm_disponivel,
                    "erro": resp.erro,
                }
            )
            return

        self._enviar_json({"erro": "Rota não encontrada."}, status=HTTPStatus.NOT_FOUND)


def executar_web_ui(tutor: TutorAFD, host: str = "127.0.0.1", port: int = 7860) -> None:
    """Inicia servidor HTTP local para a interface Web do tutor."""
    handler = partial(TutorHTTPHandler, tutor=tutor)
    servidor = ThreadingHTTPServer((host, port), handler)
    print(f"Interface Web disponível em http://{host}:{port}")
    print("Pressione Ctrl+C para encerrar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor Web.")
    finally:
        servidor.server_close()
