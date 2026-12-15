import json
import sys

from .core import analisar, analisar_explain, demo, grafico_svg, relatorio_texto
from .server import servir

USO = """ARA 717 — Auditor de Banco (arquivo de fichário)
Uso:
  ara717 demo                  demonstração determinística offline
  ara717 analisar [arquivo]    audita SQL/log (arquivo ou stdin) [--json]
  ara717 explain [arquivo]     resume um EXPLAIN em texto [--json]
  ara717 grafico [arquivo]     SVG de risco da demo
  ara717 serve                 UI em http://127.0.0.1:7170
  ara717 --version | --help
"""


def _ler(args: list[str]) -> str:
    arquivos = [a for a in args if not a.startswith("--")]
    if arquivos and arquivos[0] != "-":
        with open(arquivos[0], encoding="utf-8") as f:
            return f.read()
    return sys.stdin.read()


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "help"):
        print(USO)
        return 0
    cmd, resto = args[0], args[1:]
    if cmd in ("--version", "-v"):
        print("ara717 1.0.0")
    elif cmd == "demo":
        print(relatorio_texto(demo()), end="")
    elif cmd == "grafico":
        svg = grafico_svg(demo())
        arquivos = [a for a in resto if not a.startswith("--")]
        if arquivos:
            with open(arquivos[0], "w", encoding="utf-8") as f:
                f.write(svg)
            print("gráfico gravado em", arquivos[0])
        else:
            print(svg, end="")
    elif cmd == "analisar":
        r = analisar(_ler(resto))
        print(json.dumps(r, ensure_ascii=False, indent=2) if "--json" in resto else relatorio_texto(r), end="" if "--json" not in resto else "\n")
    elif cmd == "explain":
        r = analisar_explain(_ler(resto))
        if "--json" in resto:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            for n in r["nos"]:
                print(f"{n['no']} {n['tabela']} custo={n['custo_total']} linhas~{n['linhas']}")
            for a in r["alertas"]:
                print("⚠️", a)
    elif cmd == "serve":
        servir()
    else:
        print("comando desconhecido:", cmd, file=sys.stderr)
        print(USO, file=sys.stderr)
        return 2
    return 0
