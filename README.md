![demonstração](assets/demo.gif)

# 🗄️ ARA 717 — Auditor de Banco

<img src="assets/logo.svg" width="96" alt="logo do ARA 717">

> Consultas lentas viram fichas; o índice remissivo aponta o remédio.

Ferramenta **local e privada** da família ARA (Engenharia & Qualidade): roda na sua máquina, só com a biblioteca padrão de Python, sem nuvem, sem CDN e sem mandar dado nenhum para fora.

## O que faz

Audita SQL de arquivo ou log **sem tocar em banco nenhum**: normaliza literais, agrupa consultas repetidas e detecta o padrão **N+1**, pontua risco (0–100) por achados reais — `SELECT *`, varredura sem `WHERE`/`LIMIT`, `LIKE '%…%'`, `JOIN` sem `ON`, função sobre coluna, `NOT IN`, `OFFSET` grande — e **sugere o `CREATE INDEX`** a partir de `WHERE`/`JOIN`/`ORDER BY`. Também resume saídas de `EXPLAIN` em texto, alertando para Seq Scan e Nested Loop grandes.

## Demonstração (valores conferidos)

```
🗄️ ARA 717 Auditor de Banco — 13 consultas, 7 únicas, risco médio 23.7/100
 1. risco  53 ×1 produtos      SELECT * … WHERE nome LIKE ?        (LIKE % + SELECT *)
 2. risco  35 ×6 pedido_itens  [N+1] SELECT item_id … pedido_id = ?
    índice: CREATE INDEX idx_pedido_itens_pedido_id ON pedido_itens (pedido_id);
 4. risco  25 ×2 pedidos       SELECT * … cliente_id = ? ORDER BY criado_em
    índice: CREATE INDEX idx_pedidos_cliente_id_criado_em ON pedidos (cliente_id, criado_em);
```

![print da interface](assets/print.png)

![gráfico gerado pelo próprio agente](assets/grafico.svg)

## Como rodar

```sh
./bin/ara717 demo                    # demonstração determinística offline
./bin/ara717 analisar exemplo/consultas.sql
./bin/ara717 explain exemplo/explain.txt
./bin/ara717 grafico assets/grafico.svg
./bin/ara717 serve                   # http://127.0.0.1:7170
```

## Interface web

`./bin/ara717 serve` abre em `http://127.0.0.1:7170` (só localhost) — um **arquivo de fichário de madeira**: índice remissivo com as tabelas, gavetas com puxador e fichas de papel pautado por consulta, selo vermelho nos N+1.

## API JSON

`GET /api/health` · `GET /api/demo` · `POST /api/analisar` e `POST /api/explain` com `{"texto": "…"}`

## Testes

```sh
make test   # 9 testes `unittest`: normalização, N+1 da demo, achados e risco, índice sugerido, EXPLAIN, gráfico determinístico e servidor.
make check  # testes + demo + gráfico byte a byte
```

## Privacidade

Tudo acontece localmente: nenhum arquivo, log ou consulta sai da máquina, e o servidor escuta apenas em `127.0.0.1:7170`.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
