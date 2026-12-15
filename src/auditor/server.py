import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import analisar, analisar_explain, demo
from .web import pagina


class Manipulador(BaseHTTPRequestHandler):
    def _json(self, valor, status=200):
        corpo = json.dumps(valor, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):  # noqa: N802
        if self.path == "/":
            corpo = pagina().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.end_headers()
            self.wfile.write(corpo)
        elif self.path == "/api/health":
            self._json({"ok": True, "agente": "ara717", "porta": 7170})
        elif self.path == "/api/demo":
            self._json(demo())
        else:
            self._json({"erro": "não encontrado"}, 404)

    def do_POST(self):  # noqa: N802
        tamanho = min(int(self.headers.get("Content-Length") or 0), 2_000_000)
        bruto = self.rfile.read(tamanho).decode("utf-8", "replace")
        texto = bruto
        try:
            dados = json.loads(bruto)
            if isinstance(dados, dict) and isinstance(dados.get("texto"), str):
                texto = dados["texto"]
        except json.JSONDecodeError:
            pass
        if self.path == "/api/analisar":
            self._json(analisar(texto))
        elif self.path == "/api/explain":
            self._json(analisar_explain(texto))
        else:
            self._json({"erro": "não encontrado"}, 404)

    def log_message(self, *args):  # silêncio no terminal
        pass


def servir(porta: int = 7170) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"🗄️ ARA 717 em http://127.0.0.1:{porta} (Ctrl+C para sair)")
    servidor.serve_forever()
