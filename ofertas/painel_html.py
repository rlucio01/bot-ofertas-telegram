"""A página HTML do painel de controle (servida por painel.py)."""

PAGINA = r"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bot de Ofertas — Painel (Telegram + WhatsApp)</title>
<style>
  :root{
    --bg:#0f1216; --card:#171b22; --card2:#1e232c; --bd:#2a303b; --tx:#e7ebf0;
    --mut:#95a0b0; --ac:#ff6a3d; --ac2:#ff8a63; --ok:#25c281; --wa:#25d366;
    --warn:#e0b341; --err:#e8574a; --bolha:#005c4b;
  }
  @media (prefers-color-scheme:light){
    :root{ --bg:#f2f4f7; --card:#fff; --card2:#f7f9fb; --bd:#dde2e9; --tx:#1b2230;
           --mut:#5a6472; --ac:#f2542d; --ac2:#e0431c; --bolha:#d9fdd3; }
  }
  *{box-sizing:border-box}
  body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--tx);
       line-height:1.5;font-size:15px}
  .wrap{max-width:860px;margin:0 auto;padding:20px 16px 60px}
  header{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:8px 0 22px}
  header h1{font-size:20px;margin:0;font-weight:700}
  header h1 .em{font-size:22px}
  .pill{display:inline-flex;align-items:center;gap:7px;font-size:13px;font-weight:600;
        padding:5px 12px;border-radius:99px;background:var(--card2);border:1px solid var(--bd)}
  .dot{width:9px;height:9px;border-radius:99px;background:var(--mut)}
  .dot.on{background:var(--ok);box-shadow:0 0 0 3px rgba(37,194,129,.2)}
  .dot.warn{background:var(--warn)}
  .grow{flex:1}
  button{font:inherit;cursor:pointer;border:1px solid var(--bd);border-radius:9px;padding:9px 15px;font-weight:600;
         background:var(--card2);color:var(--tx);transition:.15s}
  button:hover{border-color:var(--ac)}
  button:disabled{opacity:.5;cursor:not-allowed}
  button.pri{background:var(--ac);color:#fff;border-color:var(--ac)}
  button.pri:hover{background:var(--ac2)}
  button.wa{background:var(--wa);color:#fff;border-color:var(--wa)}
  button.stop{background:var(--err);color:#fff;border-color:var(--err)}
  .card{background:var(--card);border:1px solid var(--bd);border-radius:14px;padding:18px;
        margin-bottom:16px}
  .card h2{font-size:15px;margin:0 0 14px;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .card h2 .n{min-width:22px;height:22px;padding:0 6px;border-radius:99px;background:var(--ac);color:#fff;font-size:13px;
              display:grid;place-items:center;font-weight:700}
  .card h2 .n.wa{background:var(--wa)}
  .grp{font-size:12px;text-transform:uppercase;letter-spacing:.5px;color:var(--mut);
       margin:16px 0 8px;font-weight:700}
  .grp:first-of-type{margin-top:0}
  .fld{margin-bottom:12px}
  .fld label{display:flex;align-items:center;gap:8px;font-weight:600;font-size:13.5px;margin-bottom:4px}
  .fld .tick{font-size:12px}
  .fld input{width:100%;padding:9px 11px;border-radius:8px;border:1px solid var(--bd);
             background:var(--bg);color:var(--tx);font:inherit}
  .fld input:focus{outline:0;border-color:var(--ac)}
  .fld .help{font-size:12.5px;color:var(--mut);margin-top:3px}
  .row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
  .log{background:#0a0c10;color:#cdd6e0;font-family:'Cascadia Code',Consolas,monospace;font-size:12.5px;
       border-radius:9px;padding:12px;height:220px;overflow:auto;white-space:pre-wrap;border:1px solid var(--bd)}
  @media (prefers-color-scheme:light){.log{background:#12151b;color:#cdd6e0}}
  .muted{color:var(--mut);font-size:13px}
  .aviso{background:rgba(224,179,65,.12);border:1px solid rgba(224,179,65,.4);border-radius:10px;padding:10px 12px;font-size:13px;margin-top:12px}
  .qrbox{display:flex;gap:18px;align-items:center;flex-wrap:wrap}
  .qrbox img{width:220px;height:220px;border-radius:10px;background:#fff;padding:6px}
  .passos{margin:0;padding-left:18px;font-size:14px}
  .bolha{background:var(--bolha);border-radius:10px;padding:8px;max-width:420px;margin-top:12px}
  .bolha img{width:100%;border-radius:8px;display:block;margin-bottom:6px}
  .bolha .txt{white-space:pre-wrap;word-break:break-word;font-size:14px;padding:2px 4px}
  .toast{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:var(--ok);color:#fff;
         padding:10px 18px;border-radius:10px;font-weight:600;opacity:0;transition:.3s;pointer-events:none;z-index:9}
  .toast.show{opacity:1}
  .toast.err{background:var(--err)}
  .ids{margin-top:10px}
  .idbtn{display:block;width:100%;text-align:left;margin-top:6px}
  .nichos-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:8px}
  .nicho{display:flex;align-items:center;gap:9px;padding:10px 12px;border:1px solid var(--bd);
         border-radius:10px;background:var(--bg);cursor:pointer;user-select:none;transition:.12s}
  .nicho:hover{border-color:var(--ac)}
  .nicho.on{border-color:var(--ac);background:color-mix(in srgb,var(--ac) 14%,transparent)}
  .nicho .emo{font-size:19px}
  .nicho .nm{font-size:13.5px;font-weight:600}
  .nicho .ck{margin-left:auto;font-size:13px;color:var(--ac);opacity:0}
  .nicho.on .ck{opacity:1}
  .tabs{display:flex;gap:8px;margin-bottom:8px}
  .tab{padding:5px 11px;font-size:12.5px}
  .tab.on{border-color:var(--ac);color:var(--ac)}
  .hide{display:none}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1><span class="em">🔥</span> Bot de Ofertas</h1>
    <span class="grow"></span>
    <span class="pill"><span class="dot" id="dotWa"></span><span id="sttWa">WhatsApp…</span></span>
    <span class="pill"><span class="dot" id="dot"></span><span id="stt">verificando…</span></span>
    <button class="pri" id="btnBot" onclick="toggleBot()">Ligar bot</button>
  </header>

  <!-- 1. Conectar WhatsApp -->
  <div class="card">
    <h2><span class="n wa">📲</span> Conectar WhatsApp <span class="muted" id="waContador" style="font-weight:400"></span></h2>
    <div id="waBox" class="muted">carregando…</div>
    <div class="fld" style="margin-top:14px">
      <label>Canal ou Grupo do WhatsApp (opcional — pode colocar mais de um separado por vírgula)</label>
      <input type="text" id="f_WHATSAPP_CANAL" placeholder="https://whatsapp.com/channel/... ou https://chat.whatsapp.com/...">
      <div class="help">Canal: ⋮ → Informações do canal → Compartilhar link (número precisa ser admin). Grupo: link de convite ou selecione abaixo.</div>
    </div>
    <div class="row">
      <button class="wa" onclick="salvarCanal()">💾 Salvar e verificar</button>
      <button onclick="listarGrupos()">👥 Listar grupos</button>
      <button onclick="postTesteWa()">✉️ Enviar post de teste</button>
      <span class="muted" id="canalInfo"></span>
    </div>
    <div class="ids hide" id="gruposBox"></div>
    <div class="aviso">⚠️ A conexão WhatsApp não é oficial: existe risco de banimento. Use um <b>chip separado</b> e poste só nos seus canais/grupos.</div>
  </div>

  <!-- 2. Configuração Telegram & Afiliados -->
  <div class="card">
    <h2><span class="n">1</span> Telegram &amp; Contas de Afiliado</h2>
    <div id="campos"></div>
    <div class="row" style="margin-top:14px">
      <button class="pri" onclick="salvar()">💾 Salvar</button>
      <button onclick="detectarIds()">🔎 Detectar IDs do Telegram</button>
    </div>
    <div class="ids hide" id="idsBox"></div>
  </div>

  <!-- 3. Categorias -->
  <div class="card">
    <h2><span class="n">🎯</span> Categorias / Nichos</h2>
    <p class="muted" style="margin:-6px 0 12px">
      Marque os nichos desejados. <b>Nada marcado = pega ofertas de tudo.</b>
    </p>
    <div class="nichos-grid" id="nichosGrid">carregando…</div>
    <div class="row" style="margin-top:14px">
      <button class="pri" onclick="salvarNichos()">💾 Salvar categorias</button>
      <button onclick="limparNichos()">Limpar (pegar tudo)</button>
      <span class="muted" id="nichosMsg"></span>
    </div>
  </div>

  <!-- 4. Publicar link avulso -->
  <div class="card">
    <h2><span class="n">🔗</span> Publicar um link</h2>
    <div class="row">
      <input type="text" id="linkAvulso" placeholder="Cole um link de produto (ML, Shopee, Amazon, AliExpress, Terabyte)" style="flex:1;min-width:260px">
      <button class="pri" id="btnPrevia" onclick="gerarPrevia()">👀 Gerar prévia</button>
    </div>
    <div id="previa" class="hide">
      <div class="bolha"><img id="pvImg" class="hide" alt=""><div class="txt" id="pvTxt"></div></div>
      <div class="row" style="margin-top:10px">
        <button class="pri" onclick="publicar('ambos')">🚀 Postar nos dois</button>
        <button onclick="publicar('telegram')">✈️ Só Telegram</button>
        <button class="wa" onclick="publicar('whatsapp')">📲 Só WhatsApp</button>
        <button onclick="document.getElementById('previa').classList.add('hide')">Descartar</button>
      </div>
    </div>
  </div>

  <!-- 5. Instalação e testes -->
  <div class="card">
    <h2><span class="n">2</span> Instalação e testes</h2>
    <div class="row">
      <button onclick="acao('instalar-navegador')" id="a_nav">⬇️ Instalar navegador</button>
      <button onclick="acao('ml-login')" id="a_ml">🔑 Login Mercado Livre</button>
      <button onclick="pararAcao()" id="a_fim" class="pri hide">✅ Terminei o login</button>
      <button onclick="acao('testar-ml')">🧪 ML</button>
      <button onclick="acao('testar-shopee')">🧪 Shopee</button>
      <button onclick="acao('testar-amazon')">🧪 Amazon</button>
      <button onclick="acao('testar-aliexpress')">🧪 AliExpress</button>
      <button onclick="acao('testar-terabyte')">🧪 Terabyte</button>
    </div>
    <p class="muted" style="margin:10px 0 6px">Saída:</p>
    <div class="log" id="logAcao">—</div>
  </div>

  <!-- 6. Logs ao vivo -->
  <div class="card">
    <h2><span class="n">3</span> Bot ao vivo</h2>
    <div class="tabs">
      <button class="tab on" id="tabBot" onclick="trocarLog('bot')">Logs do Bot</button>
      <button class="tab" id="tabPonte" onclick="trocarLog('ponte')">Logs da Ponte WhatsApp</button>
    </div>
    <div class="log" id="logBot">O bot está desligado. Configure acima e clique em “Ligar bot”.</div>
    <div class="log hide" id="logPonte">Sem logs da ponte ainda.</div>
  </div>

  <p class="muted" style="text-align:center">
    Feche a janela do terminal para desligar o painel.
  </p>
</div>
<div class="toast" id="toast"></div>

<script>
const $ = s => document.querySelector(s);
let CFG = {}, statusAtual = {}, logAtivo = "bot";

const CAMPOS = [
  ["TELEGRAM_BOT_TOKEN","Token do bot","Telegram",true,"Crie no @BotFather com /newbot e cole aqui."],
  ["TELEGRAM_OWNER_ID","Seu user ID","Telegram",false,"Use “Detectar IDs” depois de salvar o token."],
  ["TELEGRAM_CHAT_ID","ID do canal","Telegram",false,"O canal onde o bot posta. Use “Detectar IDs”."],
  ["ML_ETIQUETA","Etiqueta do afiliado","Mercado Livre",false,"A “Etiqueta em uso” do Linkbuilder."],
  ["AMAZON_TAG","Tag de associado","Amazon",false,"Sua tag do Amazon Associados (ex: seunome-20)."],
  ["AMAZON_CREDENTIAL_ID","Creators API — ID","Amazon",false,"Opcional (busca automática oficial)."],
  ["AMAZON_CREDENTIAL_SECRET","Creators API — Secret","Amazon",true,"Opcional. Aparece só uma vez."],
  ["SHOPEE_APP_ID","App ID","Shopee",false,"Painel de afiliados > “Abrir API”."],
  ["SHOPEE_APP_SECRET","App Secret","Shopee",true,"Painel de afiliados > “Abrir API”."],
  ["ALIEXPRESS_APP_KEY","App Key","AliExpress",false,"portals.aliexpress.com > Tools > API."],
  ["ALIEXPRESS_APP_SECRET","App Secret","AliExpress",true,"portals.aliexpress.com > Tools > API."],
  ["ALIEXPRESS_TRACKING_ID","Tracking ID","AliExpress",false,"No Portals, aba Account."],
  ["TERABYTE_PARCEIRO","Código de parceiro (p=)","Terabyte",false,"Central do Cliente > Parceiros > Links."],
];

const esc = s => String(s||"").replace(/[&<>]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));
const fmtWa = s => esc(s).replace(/\*([^*\n]+)\*/g,"<b>$1</b>").replace(/~([^~\n]+)~/g,"<s>$1</s>").replace(/(^|\s)_([^_\n]+)_/g,"$1<i>$2</i>");

async function api(rota, corpo){
  const r = await fetch(rota, corpo===undefined ? {} : {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(corpo)});
  const j = await r.json().catch(()=>({}));
  if(!r.ok || j.erro) throw new Error(j.erro || ("HTTP "+r.status));
  return j;
}

function montarCampos(){
  let html = "", grupo = "";
  for(const [k,rot,grp,seg,ajuda] of CAMPOS){
    if(grp!==grupo){ html += `<div class="grp">${grp}</div>`; grupo = grp; }
    const set = CFG[k+"__set"];
    const tick = set ? `<span class="tick" style="color:var(--ok)">✓ preenchido</span>` : "";
    const ph = seg && set ? "•••••• (preenchido — deixe em branco para manter)" : "";
    html += `<div class="fld">
      <label>${rot} ${tick}</label>
      <input id="f_${k}" type="${seg?'password':'text'}" placeholder="${ph}" value="${seg?'':esc(CFG[k]||'')}">
      <div class="help">${ajuda}</div></div>`;
  }
  $("#campos").innerHTML = html;
  $("#f_WHATSAPP_CANAL").value = CFG.WHATSAPP_CANAL || "";
}

async function carregarCfg(){ CFG = await api("/api/config"); montarCampos(); }

async function salvar(){
  const body = {};
  for(const [k] of CAMPOS){ body[k] = $("#f_"+k).value.trim(); }
  try{
    await api("/api/config", body);
    toast(statusAtual.bot_rodando ? "Salvo! Reinicie o bot para aplicar." : "Configuração salva!");
    await carregarCfg(); atualizar();
  }catch(e){ toast(e.message, true); }
}

async function salvarCanal(){
  try{
    await api("/api/config", {WHATSAPP_CANAL: $("#f_WHATSAPP_CANAL").value.trim()});
    const c = await api("/api/canal/verificar", {});
    $("#canalInfo").textContent = `✓ ${c.nome || "destino"}` + (c.seguidores!=null ? ` · ${c.seguidores} membros/seguidores` : "");
    toast("Destino do WhatsApp verificado!");
    atualizar();
  }catch(e){ toast(e.message, true); }
}

async function listarGrupos(){
  const box = $("#gruposBox"); box.classList.remove("hide");
  box.innerHTML = `<p class="muted">Carregando grupos do WhatsApp…</p>`;
  try{
    const r = await api("/api/whatsapp/grupos");
    const gs = r.grupos || [];
    if(!gs.length){ box.innerHTML = `<p class="muted">Nenhum grupo encontrado neste número.</p>`; return; }
    box.innerHTML = `<p class="muted">Clique em um grupo para preencher o destino (não esqueça de verificar/salvar):</p>`
      + gs.map(g => `<button class="idbtn" onclick="escolherGrupo('${esc(g.jid)}')">👥 ${esc(g.nome)} — <code>${esc(g.jid)}</code> (${g.papel})</button>`).join("");
  }catch(e){
    box.innerHTML = `<p class="muted" style="color:var(--warn)">${esc(e.message)}</p>`;
  }
}
function escolherGrupo(jid){ $("#f_WHATSAPP_CANAL").value = jid; toast("Grupo selecionado — clique em Salvar e verificar."); }

async function postTesteWa(){
  try{ await api("/api/canal/teste", {}); toast("Post de teste enviado no WhatsApp!"); }
  catch(e){ toast(e.message, true); }
}

async function detectarIds(){
  const box = $("#idsBox"); box.classList.remove("hide");
  box.innerHTML = `<p class="muted">Consultando o Telegram…</p>`;
  const r = await fetch("/api/detectar-ids",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"}).then(x=>x.json());
  if(r.erro){ box.innerHTML = `<p class="muted" style="color:var(--warn)">${esc(r.erro)}</p>`; return; }
  if(r.vazio){
    box.innerHTML = `<p class="muted">Nada encontrado ainda. No Telegram: mande <b>/start</b> e <b>/id</b> para o
      bot, e <b>encaminhe um post do canal</b> para ele. Depois clique de novo.</p>`; return;
  }
  let h = "";
  if(r.pessoas.length){ h += `<p class="muted">Clique no <b>seu usuário</b> (define o dono):</p>`;
    for(const p of r.pessoas) h += `<button class="idbtn" onclick="setId('TELEGRAM_OWNER_ID','${p.id}')">👤 ${esc(p.nome)} — <code>${p.id}</code></button>`; }
  if(r.canais.length){ h += `<p class="muted" style="margin-top:10px">Clique no <b>seu canal</b>:</p>`;
    for(const c of r.canais) h += `<button class="idbtn" onclick="setId('TELEGRAM_CHAT_ID','${c.id}')">📢 ${esc(c.nome)} — <code>${c.id}</code></button>`; }
  box.innerHTML = h;
}
function setId(campo,val){ $("#f_"+campo).value = val; toast("Preenchido — não esqueça de salvar."); }

function renderWa(){
  const w = statusAtual.whatsapp || {}, box = $("#waBox");
  if(!statusAtual.ponte_rodando){
    box.innerHTML = `<p class="muted" style="margin:0 0 8px">A ponte do WhatsApp está desligada.</p><button class="wa" onclick="ligarPonte()">Ligar ponte WhatsApp</button>`;
    return;
  }
  if(w.conectado){
    box.innerHTML = `<p style="margin:0 0 8px">✅ Conectado como <b>+${esc(w.numero||"?")}</b></p>
      <button onclick="sairWa()">Desconectar este número</button>`;
    return;
  }
  if(w.qr){
    box.innerHTML = `<div class="qrbox"><img src="${w.qr}" alt="QR code">
      <ol class="passos"><li>Abra o WhatsApp do número que vai postar</li><li>⋮ → <b>Aparelhos conectados</b> → <b>Conectar um aparelho</b></li>
      <li>Aponte a câmera para este QR code</li><li>O QR atualiza sozinho — aguarde conectar</li></ol></div>`;
    return;
  }
  box.innerHTML = `<p class="muted">Conectando ao WhatsApp (${esc(w.estado||"…")})…</p>`;
}

async function ligarPonte(){ try{ await api("/api/ponte/ligar", {}); atualizar(); }catch(e){ toast(e.message,true); } }
async function sairWa(){ if(!confirm("Desconectar este número do bot?")) return; try{ await api("/api/whatsapp/sair", {}); toast("Desconectado"); atualizar(); }catch(e){ toast(e.message,true); } }

async function acao(nome){
  try{
    await api("/api/acao", {nome});
    if(nome==="ml-login") toast("Abrindo o Chrome… faça login e feche o navegador.");
    else if(nome==="instalar-navegador") toast("Baixando (~120 MB), acompanhe a saída.");
  }catch(e){ toast(e.message,true); }
}
async function pararAcao(){ try{ await api("/api/acao/parar",{}); toast("Ação encerrada ✓"); atualizar(); }catch(e){ toast(e.message,true); } }

async function toggleBot(){
  const rota = statusAtual.bot_rodando ? "/api/stop" : "/api/start";
  await fetch(rota,{method:"POST"}); atualizar();
}

async function atualizar(){
  try{ statusAtual = await api("/api/status"); }catch(_){ return; }
  const w = statusAtual.whatsapp || {};
  $("#dotWa").className = "dot" + (w.conectado ? " on" : (w.qr ? " warn" : ""));
  $("#sttWa").textContent = w.conectado ? "WhatsApp conectado" : (w.qr ? "Leia o QR code" : "WhatsApp offline");
  $("#waContador").textContent = `— ${statusAtual.posts_wa_hoje} post(s) hoje` + (statusAtual.teto_wa_dia ? ` de máx. ${statusAtual.teto_wa_dia}` : "");
  if(statusAtual.canal && !$("#canalInfo").textContent) $("#canalInfo").textContent = `✓ ${statusAtual.canal.nome || "destino"}`;

  const on = statusAtual.bot_rodando;
  $("#dot").className = "dot" + (on ? " on" : "");
  $("#stt").textContent = on ? "Bot rodando" : (statusAtual.pronto ? "Pronto para ligar" : "Falta configurar");
  const b = $("#btnBot"); b.textContent = on ? "Desligar bot" : "Ligar bot";
  b.className = on ? "stop" : "pri";
  b.disabled = !on && !statusAtual.pronto;
  $("#a_nav").textContent = statusAtual.navegador ? "✓ Navegador instalado" : "⬇️ Instalar navegador";
  $("#a_ml").textContent = statusAtual.sessao_ml ? "✓ Login ML feito (refazer)" : "🔑 Login Mercado Livre";
  $("#a_fim").classList.toggle("hide", !(statusAtual.servidor && statusAtual.acao_rodando && statusAtual.acao_nome === "ml-login"));
  renderWa();
}

let tokenPrevia = null;
async function gerarPrevia(){
  const url = $("#linkAvulso").value.trim(); if(!url) return;
  const b = $("#btnPrevia"); b.disabled = true; b.textContent = "⏳ Gerando…";
  try{
    const r = await api("/api/converter", {url}); tokenPrevia = r.token;
    $("#pvTxt").innerHTML = fmtWa(r.texto);
    const img = $("#pvImg"); if(r.imagem){img.src=r.imagem;img.classList.remove("hide")}else img.classList.add("hide");
    $("#previa").classList.remove("hide");
  }catch(e){ toast(e.message,true); }
  finally{ b.disabled = false; b.textContent = "👀 Gerar prévia"; }
}
async function publicar(destino){
  try{
    const r = await api("/api/publicar", {token: tokenPrevia, destino});
    toast("Publicado em: " + (r.destinos||[destino]).join(" + ") + " 📢");
    $("#previa").classList.add("hide"); $("#linkAvulso").value = "";
  }catch(e){ toast(e.message,true); }
}

function trocarLog(qual){
  logAtivo = qual;
  $("#tabBot").classList.toggle("on", qual==="bot");
  $("#tabPonte").classList.toggle("on", qual==="ponte");
  $("#logBot").classList.toggle("hide", qual!=="bot");
  $("#logPonte").classList.toggle("hide", qual!=="ponte");
}

async function puxarLogs(){
  for(const [q,id] of [["bot","#logBot"],["acao","#logAcao"],["ponte","#logPonte"]]){
    try{
      const r = await api("/api/logs?"+q);
      if(!r.linhas.length) continue;
      const e = $(id), fim = e.scrollTop + e.clientHeight >= e.scrollHeight - 30;
      e.textContent = r.linhas.join("\n");
      if(fim) e.scrollTop = e.scrollHeight;
    }catch(_){}
  }
}

let NICHOS_SEL = new Set();
async function carregarNichos(){
  const r = await api("/api/nichos");
  NICHOS_SEL = new Set(r.selecionados || []);
  $("#nichosGrid").innerHTML = r.catalogo.map(n =>
    `<div class="nicho${NICHOS_SEL.has(n.chave)?' on':''}" data-k="${n.chave}" onclick="toggleNicho('${n.chave}')">
       <span class="emo">${n.emoji}</span><span class="nm">${n.nome}</span><span class="ck">✓</span>
     </div>`).join("");
  atualizarMsgNichos();
}
function toggleNicho(k){
  if(NICHOS_SEL.has(k)) NICHOS_SEL.delete(k); else NICHOS_SEL.add(k);
  document.querySelector(`.nicho[data-k="${k}"]`).classList.toggle("on");
  atualizarMsgNichos();
}
function atualizarMsgNichos(){
  const n = NICHOS_SEL.size;
  $("#nichosMsg").textContent = n===0 ? "pegando de todas as categorias" : `${n} nicho(s) selecionado(s)`;
}
async function salvarNichos(){
  try{
    await api("/api/nichos", {selecionados: [...NICHOS_SEL]});
    toast(statusAtual.bot_rodando ? "Salvo! Reinicie o bot para aplicar." : "Categorias salvas!");
  }catch(e){ toast(e.message,true); }
}
function limparNichos(){
  NICHOS_SEL.clear();
  document.querySelectorAll(".nicho.on").forEach(e=>e.classList.remove("on"));
  atualizarMsgNichos();
}

let toastT;
function toast(msg,err){
  const t = $("#toast"); t.textContent = msg; t.className = "toast show" + (err?" err":"");
  clearTimeout(toastT); toastT = setTimeout(()=>t.className="toast"+(err?" err":""), 3500);
}

carregarCfg(); carregarNichos(); atualizar(); puxarLogs();
setInterval(atualizar, 2500);
setInterval(puxarLogs, 1500);
</script>
</body>
</html>
"""
