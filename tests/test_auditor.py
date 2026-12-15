import json
import os
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from auditor.core import (  # noqa: E402
    analisar, analisar_explain, auditar_consulta, demo, grafico_svg, normalizar,
)
from auditor.server import Manipulador  # noqa: E402


class TestNucleo(unittest.TestCase):
    def test_normalizar_literais(self):
        self.assertEqual(
            normalizar("SELECT * FROM pedidos WHERE id = 42 AND nome = 'ana'"),
            "SELECT * FROM pedidos WHERE id = ? AND nome = ?")

    def test_demo_totais_e_n1(self):
        r = demo()
        self.assertEqual(r["total_consultas"], 13)
        self.assertEqual(r["consultas_unicas"], 7)
        n1 = [f for f in r["fichas"] if f["n_mais_1"]]
        self.assertEqual(len(n1), 1)
        self.assertEqual(n1[0]["tabela"], "pedido_itens")
        self.assertEqual(n1[0]["repeticoes"], 6)

    def test_like_com_percentual_e_select_estrela(self):
        f = auditar_consulta("SELECT * FROM produtos WHERE nome LIKE '%cadeira%'")
        problemas = " ".join(a["problema"] for a in f["achados"])
        self.assertIn("LIKE", problemas)
        self.assertIn("SELECT *", problemas)
        self.assertEqual(f["risco"], 53)

    def test_indice_sugerido_where_e_order(self):
        f = auditar_consulta(
            "SELECT id FROM pedidos WHERE cliente_id = 1 ORDER BY criado_em DESC LIMIT 20")
        self.assertEqual(f["indice_sugerido"],
                         "CREATE INDEX idx_pedidos_cliente_id_criado_em ON pedidos (cliente_id, criado_em);")
        self.assertEqual(f["risco"], 0)

    def test_join_sem_on_e_sem_where(self):
        self.assertGreater(auditar_consulta(
            "SELECT p.id FROM pedidos p JOIN clientes c WHERE c.ativo = 1")["risco"], 0)
        f = auditar_consulta("SELECT id FROM pedidos")
        self.assertTrue(any("varredura" in a["problema"] for a in f["achados"]))

    def test_explain(self):
        texto = ("Seq Scan on pedidos  (cost=0.00..18432.50 rows=120000 width=96)\n"
                 "Index Scan using idx on clientes  (cost=0.42..8.44 rows=1 width=64)\n")
        r = analisar_explain(texto)
        self.assertEqual(len(r["nos"]), 2)
        self.assertEqual(r["custo_maximo"], 18432.50)
        self.assertTrue(any("Seq Scan" in a for a in r["alertas"]))

    def test_grafico_deterministico(self):
        self.assertEqual(grafico_svg(demo()), grafico_svg(demo()))
        self.assertIn("N+1", grafico_svg(demo()))

    def test_vazio(self):
        r = analisar("")
        self.assertEqual(r["total_consultas"], 0)
        self.assertEqual(r["risco_medio"], 0.0)


class TestServidor(unittest.TestCase):
    def test_health_demo_e_analisar(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as resp:
                self.assertTrue(json.load(resp)["ok"])
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as resp:
                self.assertEqual(json.load(resp)["total_consultas"], 13)
            pedido = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"texto": "SELECT * FROM pedidos;"}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(pedido) as resp:
                self.assertGreater(json.load(resp)["fichas"][0]["risco"], 0)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as resp:
                self.assertIn("ARA 717", resp.read().decode())
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()
