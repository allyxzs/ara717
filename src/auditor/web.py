"""UI-objeto: arquivo de fichário com gavetas e índice remissivo."""

def pagina() -> str:
    return """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 717 · Auditor de Banco</title><style>
*{box-sizing:border-box}body{margin:0;background:#6b4f35;color:#3d2c1c;font-family:Georgia,serif}
.armario{max-width:1060px;margin:22px auto;padding:24px;background:linear-gradient(180deg,#8a6a48,#75582f);
 border:8px solid #4a3721;border-radius:10px;box-shadow:0 18px 40px #0008}
h1{margin:0;color:#f7ecd2;font-size:29px}.sub{color:#e8d9b8;font-style:italic}
.indice{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
.indice span{background:#f3ead8;border:1px solid #4a3721;border-radius:3px 10px 3px 3px;padding:5px 12px;font-family:monospace}
.gaveta{background:#5d4429;border:3px solid #4a3721;border-radius:8px;padding:16px;margin:14px 0}
.gaveta h2{margin:0 0 10px;color:#f7ecd2;font-size:18px}
.puxador{width:150px;height:16px;border:3px solid #d9c48f;border-top:0;border-radius:0 0 12px 12px;margin:0 auto 12px}
.ficha{background:#fdf6e0;border-left:8px solid #2e7d6b;padding:12px 16px;margin:10px 0;box-shadow:3px 4px 0 #0005}
.ficha.alto{border-left-color:#b03a2e}.ficha.medio{border-left-color:#d4a017}
.ficha code{font-family:monospace;font-size:13px;word-break:break-word}
.risco{float:right;font-size:28px;font-weight:bold;color:#b03a2e}
.ficha p{margin:5px 0;font-size:14px}.selo{background:#b03a2e;color:#fff;padding:2px 9px;border-radius:999px;font-family:monospace;font-size:12px}
textarea{width:100%;min-height:120px;font-family:monospace;padding:11px;background:#fdf6e0;border:2px solid #4a3721}
button{background:#b03a2e;color:#fff;border:0;padding:11px 22px;border-radius:4px;cursor:pointer;font-size:15px;margin:10px 8px 0 0}
button.sec{background:#4a3721}footer{color:#e8d9b8;font-size:13px}
</style></head><body><div class="armario">
<h1>🗄️ Fichário do Auditor · ARA 717</h1>
<p class="sub">Cada consulta vira uma ficha; o índice remissivo aponta as tabelas e as gavetas guardam os achados por risco. Cole SQL (ou o log) — nada sai desta máquina e nenhum banco é acessado.</p>
<div class="indice" id="indice"><span>abrindo gavetas…</span></div>
<div class="gaveta"><div class="puxador"></div><h2 id="resumo">Fichas</h2><div id="fichas"></div></div>
<div class="gaveta"><div class="puxador"></div><h2>Nova auditoria</h2>
<textarea id="sql" placeholder="SELECT * FROM pedidos WHERE cliente_id = 42;"></textarea>
<button onclick="auditar()">Auditar</button><button class="sec" onclick="demo()">Fichas da demo</button></div>
<footer>Local e privado · 127.0.0.1:7170 · API: GET /api/demo · POST /api/analisar {"texto":"…"} · POST /api/explain</footer>
</div><script>
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function mostrar(r){
 document.getElementById('indice').innerHTML=Object.entries(r.por_tabela).map(([t,n])=>'<span>'+esc(t)+' · '+n+'</span>').join('')||'<span>sem fichas</span>';
 document.getElementById('resumo').textContent='Fichas — '+r.total_consultas+' consultas, '+r.consultas_unicas+' únicas, risco médio '+r.risco_medio+'/100';
 document.getElementById('fichas').innerHTML=r.fichas.map(f=>
  '<article class="ficha '+(f.risco>=50?'alto':f.risco>=20?'medio':'')+'"><span class="risco">'+f.risco+'</span>'+
  (f.n_mais_1?'<span class="selo">N+1 ×'+f.repeticoes+'</span> ':'<b>×'+f.repeticoes+'</b> ')+'<code>'+esc(f.sql)+'</code>'+
  f.achados.map(a=>'<p><b>('+a.gravidade+')</b> '+esc(a.problema)+'<br>→ '+esc(a.sugestao)+'</p>').join('')+
  (f.indice_sugerido?'<p>Índice remissivo: <code>'+esc(f.indice_sugerido)+'</code></p>':'')+'</article>').join('');
}
async function demo(){mostrar(await (await fetch('/api/demo')).json());}
async function auditar(){const t=document.getElementById('sql').value.trim();if(!t)return demo();
 mostrar(await (await fetch('/api/analisar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texto:t})})).json());}
demo();
</script></body></html>"""
