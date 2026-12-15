"""ARA 717 — Auditor de Banco: consultas lentas, índices faltando e N+1.

Analisa SQL (log ou arquivo) e saídas de EXPLAIN em texto, tudo local:
normaliza consultas, pontua riscos, sugere índices a partir de
WHERE/JOIN/ORDER BY e detecta o padrão N+1 (mesma consulta repetida).
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict

_RE_STRING = re.compile(r"'[^']*'")
_RE_NUMERO = re.compile(r"\b\d+(?:\.\d+)?\b")
_RE_IN_LIST = re.compile(r"\(\s*\?(?:\s*,\s*\?)+\)")
_RE_ESPACOS = re.compile(r"\s+")


def normalizar(sql: str) -> str:
    """Troca literais por ? — consultas iguais viram a mesma ficha."""
    s = _RE_STRING.sub("?", sql.strip().rstrip(";"))
    s = _RE_NUMERO.sub("?", s)
    s = _RE_IN_LIST.sub("(?)", s)
    return _RE_ESPACOS.sub(" ", s)


def _tabela(sql: str) -> str:
    m = re.search(r"\b(?:FROM|UPDATE|INTO|JOIN)\s+([A-Za-z_][\w.]*)", sql, re.I)
    return m.group(1).lower() if m else "?"


def _colunas(sql: str) -> list[str]:
    """Colunas candidatas a índice: igualdade em WHERE/JOIN + ORDER BY."""
    cols: list[str] = []
    for m in re.finditer(r"\b(?:WHERE|AND|OR|ON)\s+(?:\w+\.)?(\w+)\s*=", sql, re.I):
        if m.group(1).lower() not in cols:
            cols.append(m.group(1).lower())
    m = re.search(r"\bORDER\s+BY\s+(.+?)(?:\bLIMIT\b|$)", sql, re.I)
    if m:
        for parte in m.group(1).split(","):
            nome = re.sub(r"(?i)\b(ASC|DESC)\b", "", parte).strip().split(".")[-1].strip().lower()
            if re.fullmatch(r"\w+", nome) and nome not in cols:
                cols.append(nome)
    return cols


def auditar_consulta(sql: str) -> dict:
    norm = normalizar(sql)
    alto = norm.upper()
    tabela = _tabela(norm)
    achados: list[dict] = []

    def achado(gravidade: str, problema: str, sugestao: str) -> None:
        achados.append({"gravidade": gravidade, "problema": problema, "sugestao": sugestao})

    if re.search(r"SELECT\s+\*", alto):
        achado("media", "SELECT * traz colunas demais (rede, memória, índice de cobertura inviável)",
               "Liste só as colunas usadas.")
    if alto.startswith("SELECT") and "WHERE" not in alto and "LIMIT" not in alto:
        achado("alta", "SELECT sem WHERE e sem LIMIT: varredura completa da tabela",
               "Filtre por uma coluna indexada ou pagine com LIMIT.")
    if re.search(r"LIKE\s+'%", sql, re.I) or "LIKE ?" in alto and "%" in sql:
        achado("alta", "LIKE com % no início não usa índice B-tree",
               "Use índice trigram (pg_trgm), busca textual ou prefixo fixo.")
    if re.search(r"\bJOIN\b", alto) and not re.search(r"\bJOIN\b.+\bON\b", alto):
        achado("alta", "JOIN sem ON vira produto cartesiano", "Adicione a condição de junção.")
    if re.search(r"\bWHERE\b[^;]*\b(LOWER|UPPER|DATE|CAST)\s*\(", alto):
        achado("media", "Função sobre coluna no WHERE impede uso de índice comum",
               "Crie índice funcional ou normalize o dado na escrita.")
    if re.search(r"\bORDER\s+BY\b", alto) and "LIMIT" not in alto and alto.startswith("SELECT"):
        achado("baixa", "ORDER BY sem LIMIT ordena o resultado inteiro",
               "Pagine (LIMIT) ou garanta índice na ordem pedida.")
    if re.search(r"\bNOT\s+IN\s*\(", alto):
        achado("media", "NOT IN com subconsulta sofre com NULLs e costuma ser lento",
               "Prefira NOT EXISTS.")
    if re.search(r"\bOFFSET\s+\?", alto):
        achado("baixa", "OFFSET grande relê e descarta linhas a cada página",
               "Use paginação por cursor (keyset).")

    cols = _colunas(norm)
    indice = None
    if cols and tabela != "?":
        indice = f"CREATE INDEX idx_{tabela}_{'_'.join(cols)} ON {tabela} ({', '.join(cols)});"
    pesos = {"alta": 35, "media": 18, "baixa": 7}
    risco = min(100, sum(pesos[a["gravidade"]] for a in achados))
    return {
        "sql": norm, "tabela": tabela, "risco": risco, "achados": achados,
        "colunas_indice": cols, "indice_sugerido": indice,
        "impressao": hashlib.sha256(norm.lower().encode()).hexdigest()[:10],
    }


def dividir_consultas(texto: str) -> list[str]:
    """Aceita .sql (separado por ;) ou log com uma consulta por linha."""
    limpo = "\n".join(l for l in texto.splitlines() if not l.strip().startswith("--"))
    if ";" in limpo:
        return [c.strip() for c in limpo.split(";") if re.search(r"\b(SELECT|UPDATE|DELETE|INSERT)\b", c, re.I)]
    return [l.strip() for l in limpo.splitlines() if re.search(r"\b(SELECT|UPDATE|DELETE|INSERT)\b", l, re.I)]


def analisar(texto: str, limiar_n1: int = 5) -> dict:
    consultas = dividir_consultas(texto)
    contagem: Counter[str] = Counter()
    exemplares: dict[str, str] = {}
    for c in consultas:
        norm = normalizar(c)
        contagem[norm.lower()] += 1
        exemplares.setdefault(norm.lower(), c)
    fichas = []
    for chave, total in contagem.items():
        ficha = auditar_consulta(exemplares[chave])
        ficha["repeticoes"] = total
        ficha["n_mais_1"] = total >= limiar_n1
        if ficha["n_mais_1"]:
            ficha["achados"].insert(0, {
                "gravidade": "alta",
                "problema": f"Padrão N+1: esta consulta rodou {total}× (provável laço buscando um a um)",
                "sugestao": "Busque em lote (IN/JOIN) ou faça eager loading.",
            })
            ficha["risco"] = min(100, ficha["risco"] + 35)
        fichas.append(ficha)
    fichas.sort(key=lambda f: (-f["risco"], -f["repeticoes"], f["impressao"]))
    por_tabela: dict[str, int] = defaultdict(int)
    for f in fichas:
        por_tabela[f["tabela"]] += f["repeticoes"]
    return {
        "total_consultas": len(consultas),
        "consultas_unicas": len(fichas),
        "fichas": fichas,
        "indices_sugeridos": sorted({f["indice_sugerido"] for f in fichas if f["indice_sugerido"]}),
        "por_tabela": dict(sorted(por_tabela.items(), key=lambda kv: -kv[1])),
        "risco_medio": round(sum(f["risco"] for f in fichas) / len(fichas), 1) if fichas else 0.0,
    }


def analisar_explain(texto: str) -> dict:
    """Lê um EXPLAIN (texto estilo PostgreSQL) e resume os nós caros."""
    nos = []
    for linha in texto.splitlines():
        m = re.search(r"^\s*(?:->\s*)?([A-Z][A-Za-z ]+?)(?:\s+on\s+(\w+))?\s+\(cost=([\d.]+)\.\.([\d.]+)\s+rows=(\d+)", linha)
        if m:
            nos.append({"no": m.group(1).strip(), "tabela": m.group(2) or "",
                        "custo_total": float(m.group(4)), "linhas": int(m.group(5))})
    alertas = []
    for n in nos:
        if n["no"].lower().startswith("seq scan") and n["linhas"] >= 1000:
            alertas.append(f"Seq Scan em {n['tabela'] or '?'} lendo ~{n['linhas']} linhas — provável índice faltando.")
        if "nested loop" in n["no"].lower() and n["linhas"] >= 10000:
            alertas.append(f"Nested Loop com ~{n['linhas']} linhas — considere hash join/índice.")
    return {"nos": nos, "alertas": alertas,
            "custo_maximo": max((n["custo_total"] for n in nos), default=0.0)}


DEMO_SQL = """SELECT * FROM pedidos WHERE cliente_id = 42 ORDER BY criado_em DESC;
SELECT * FROM pedidos WHERE cliente_id = 77 ORDER BY criado_em DESC;
SELECT id, total FROM pedidos WHERE status = 'aberto';
SELECT nome FROM clientes WHERE LOWER(email) = 'ana@exemplo.com';
SELECT * FROM produtos WHERE nome LIKE '%cadeira%';
SELECT item_id FROM pedido_itens WHERE pedido_id = 101;
SELECT item_id FROM pedido_itens WHERE pedido_id = 102;
SELECT item_id FROM pedido_itens WHERE pedido_id = 103;
SELECT item_id FROM pedido_itens WHERE pedido_id = 104;
SELECT item_id FROM pedido_itens WHERE pedido_id = 105;
SELECT item_id FROM pedido_itens WHERE pedido_id = 106;
SELECT p.id FROM pedidos p JOIN clientes c WHERE c.ativo = 1;
DELETE FROM sessoes WHERE expira_em < '2026-01-01';
"""


def demo() -> dict:
    return analisar(DEMO_SQL)


def relatorio_texto(r: dict) -> str:
    linhas = [f"🗄️ ARA 717 Auditor de Banco — {r['total_consultas']} consultas, "
              f"{r['consultas_unicas']} únicas, risco médio {r['risco_medio']}/100"]
    for i, f in enumerate(r["fichas"], 1):
        marca = " [N+1]" if f["n_mais_1"] else ""
        linhas.append(f"{i:2d}. risco {f['risco']:3d} ×{f['repeticoes']} {f['tabela']}{marca}  {f['sql']}")
        for a in f["achados"]:
            linhas.append(f"    ({a['gravidade']}) {a['problema']} → {a['sugestao']}")
        if f["indice_sugerido"]:
            linhas.append(f"    índice: {f['indice_sugerido']}")
    return "\n".join(linhas) + "\n"


def grafico_svg(r: dict) -> str:
    fichas = r["fichas"][:8]
    altura = 70 + len(fichas) * 44
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="{altura}" viewBox="0 0 820 {altura}">',
              '<rect width="820" height="100%" fill="#f3ead8"/>',
              f'<text x="28" y="36" font-family="monospace" font-size="20" fill="#4a3721">ARA 717 · risco por consulta ({r["total_consultas"]} consultas)</text>']
    for i, f in enumerate(fichas):
        y = 58 + i * 44
        cor = "#b03a2e" if f["risco"] >= 50 else "#d4a017" if f["risco"] >= 20 else "#2e7d6b"
        rotulo = (f"{f['tabela']} ×{f['repeticoes']} " + ("N+1 " if f["n_mais_1"] else "") + f["sql"])[:64]
        rotulo = rotulo.replace("&", "&amp;").replace("<", "&lt;")
        partes.append(f'<text x="28" y="{y + 14}" font-family="monospace" font-size="13" fill="#4a3721">{rotulo}</text>')
        partes.append(f'<rect x="28" y="{y + 18}" width="{f["risco"] * 6}" height="16" rx="3" fill="{cor}"/>'
                      f'<text x="{36 + f["risco"] * 6}" y="{y + 31}" font-family="monospace" font-size="14" fill="#4a3721">{f["risco"]}</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
