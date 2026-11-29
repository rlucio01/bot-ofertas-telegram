"""Painel de controle gráfico (interface web local/VPS) para o bot de ofertas.

Sobe um servidor HTTP e abre no navegador. Dali dá para:
- conectar o WhatsApp via QR code e validar canal ou grupo;
- preencher credenciais (.env) do Telegram e das lojas de afiliado;
- detectar IDs do Telegram automaticamente ou listar grupos do WhatsApp;
- escolher nichos, testar lojas, converter/publicar links avulsos (Telegram/WhatsApp);
- ligar/desligar o bot e acompanhar logs ao vivo.
"""
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import webbrowser
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import requests

from .config import BASE_DIR, DATA_DIR, PW_BROWSERS_DIR, config, recarregar
from .painel_html import PAGINA

HOST = os.getenv("PAINEL_HOST", "127.0.0.1")
PORT = int(os.getenv("PAINEL_PORT", "8481"))
ENV_PATH = BASE_DIR / ".env"

# (chave, rótulo, grupo, é_segredo, ajuda)
CAMPOS = [
    ("TELEGRAM_BOT_TOKEN", "Token do bot", "Telegram", True,
     "Crie no @BotFather com /newbot e cole o token aqui."),
    ("TELEGRAM_OWNER_ID", "Seu user ID", "Telegram", False,
     "Use o botão 'Detectar IDs' depois de colocar o token."),
    ("TELEGRAM_CHAT_ID", "ID do canal", "Telegram", False,
     "O canal onde o bot posta. Use 'Detectar IDs'."),
    ("ML_ETIQUETA", "Etiqueta do afiliado", "Mercado Livre", False,
     "A 'Etiqueta em uso' que aparece no Linkbuilder do painel de afiliados."),
    ("AMAZON_TAG", "Tag de associado", "Amazon", False,
     "Sua tag do Amazon Associados (ex: seunome-20)."),
    ("AMAZON_CREDENTIAL_ID", "Creators API — ID", "Amazon", False,
     "Opcional. Associates Central > Creators API > Aplicativos."),
    ("AMAZON_CREDENTIAL_SECRET", "Creators API — Secret", "Amazon", True,
     "Opcional. Aparece só uma vez, na criação da credencial."),
    ("SHOPEE_APP_ID", "App ID", "Shopee", False,
     "Painel de afiliados Shopee > menu 'Abrir API'."),
    ("SHOPEE_APP_SECRET", "App Secret", "Shopee", True,
     "Painel de afiliados Shopee > menu 'Abrir API'."),
    ("ALIEXPRESS_APP_KEY", "App Key", "AliExpress", False,
     "portals.aliexpress.com > Tools > API."),
    ("ALIEXPRESS_APP_SECRET", "App Secret", "AliExpress", True,
     "portals.aliexpress.com > Tools > API."),
    ("ALIEXPRESS_TRACKING_ID", "Tracking ID", "AliExpress", False,
     "No Portals, aba Account."),
    ("TERABYTE_PARCEIRO", "Código de parceiro (p=)", "Terabyte", False,
     "Central do Cliente > Parceiros > Links: o valor depois de p=."),
]
CHAVES = ["WHATSAPP_CANAL"] + [c[0] for c in CAMPOS]
SEGREDOS = {c[0] for c in CAMPOS if c[3]}


# ── .env ──────────────────────────────────────────────────────────────

def ler_env() -> dict[str, str]:
    valores = {k: os.getenv(k, "").strip() for k in CHAVES}
    extras: dict[str, str] = {}
    if ENV_PATH.exists():
        for linha in ENV_PATH.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                k, _, v = linha.partition("=")
                k, v = k.strip(), v.strip()
                if k in valores:
                    valores[k] = v
                else:
                    extras[k] = v
    valores["__extras"] = extras
    return valores


def salvar_env(novos: dict[str, str]) -> None:
    atuais = ler_env()
    extras = atuais.pop("__extras")
    for k, v in novos.items():
        if k in atuais:
            atuais[k] = str(v).strip()
            os.environ[k] = atuais[k]
    linhas = [
        "# Configuração do bot de ofertas (gerado pelo painel).",
        "# Não compartilhe este arquivo — ele guarda seus segredos.",
        "",
        "# ── WhatsApp ──",
        f"WHATSAPP_CANAL={atuais.get('WHATSAPP_CANAL', '')}",
    ]
    grupo_atual = None
    for chave, _, grupo, *_ in CAMPOS:
        if grupo != grupo_atual:
            linhas.append(f"# ── {grupo} ──")
            grupo_atual = grupo
        linhas.append(f"{chave}={atuais.get(chave, '')}")
    if extras:
        linhas.append("# ── Outros ──")
        for k, v in extras.items():
            linhas.append(f"{k}={v}")
    ENV_PATH.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    recarregar()


# ── Processos (ponte, bot, ações) ─────────────────────────────────────

class Processo:
    """Encapsula um subprocesso (ponte, bot, ou ação) e guarda o log recente."""

    def __init__(self, nome: str):
        self.nome = nome
        self.proc: subprocess.Popen | None = None
        self.linhas: deque[str] = deque(maxlen=500)
        self.rotulo = ""

    def rodando(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def iniciar(self, cmd: list[str], cwd=None, env=None, rotulo: str = "") -> bool:
        if self.rodando():
            return False
        self.rotulo = rotulo or self.nome
        self.linhas.append(f"▶ {self.rotulo}...")
        self.proc = subprocess.Popen(
            cmd,
            cwd=str(cwd or BASE_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        threading.Thread(target=self._ler, args=(self.rotulo,), daemon=True).start()
        return True

    def _ler(self, rotulo: str):
        for linha in self.proc.stdout:
            self.linhas.append(linha.rstrip())
        cod = self.proc.wait()
        fim = "concluído ✓" if cod == 0 else f"terminou (código {cod})"
        self.linhas.append(f"■ {rotulo}: {fim}")

    def parar(self):
        if self.rodando():
            self.proc.terminate()
            try:
                self.proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self.linhas.append(f"■ {self.nome} parado.")


ponte = Processo("Ponte do WhatsApp")
bot = Processo("Bot")
acao = Processo("Ação")
_pendentes: dict = {}
_acao_nome: list[str | None] = [None]


def _python_ofertas(*args) -> list[str]:
    return [sys.executable, "-m", "ofertas", *args]


def ligar_ponte() -> str | None:
    from . import whatsapp
    if ponte.rodando() or whatsapp.status().get("estado") != "ponte_desligada":
        return None
    node = shutil.which("node")
    pasta = BASE_DIR / "ponte"
    if not node:
        return "Node.js não encontrado — instale o Node.js (LTS) e reabra o painel."
    if not (pasta / "node_modules" / "baileys").exists():
        return "Dependências da ponte não instaladas — rode: npm install --prefix ponte"
    env = {
        **os.environ,
        "PONTE_PORTA": str(config.ponte_porta),
        "PONTE_AUTH": str(DATA_DIR / "whatsapp-auth"),
    }
    ponte.iniciar([node, "ponte.mjs"], cwd=pasta, env=env, rotulo="Ponte WhatsApp")
    return None


# ── Ações auxiliares ──────────────────────────────────────────────────

def detectar_ids() -> dict:
    """Consulta o Telegram (getUpdates) e sugere owner id e chat id do canal."""
    token = ler_env().get("TELEGRAM_BOT_TOKEN", "")
    if not token:
        return {"erro": "Preencha e salve o token do bot primeiro."}
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=20)
        dados = r.json()
    except Exception as e:
        return {"erro": f"Não consegui falar com o Telegram: {e}"}
    if not dados.get("ok"):
        return {"erro": f"Telegram recusou o token: {dados.get('description', '?')}"}

    pessoas, canais = {}, {}
    for upd in dados.get("result", []):
        msg = upd.get("message") or upd.get("channel_post") or {}
        chat = msg.get("chat") or {}
        if chat.get("type") == "private" and chat.get("id"):
            nome = " ".join(filter(None, [chat.get("first_name"), chat.get("last_name")]))
            pessoas[chat["id"]] = nome or chat.get("username") or str(chat["id"])
        elif chat.get("type") in ("channel", "supergroup", "group") and chat.get("id"):
            canais[chat["id"]] = chat.get("title") or str(chat["id"])
        fwd = msg.get("forward_from_chat") or {}
        if fwd.get("type") == "channel" and fwd.get("id"):
            canais[fwd["id"]] = fwd.get("title") or str(fwd["id"])
    return {
        "pessoas": [{"id": i, "nome": n} for i, n in pessoas.items()],
        "canais": [{"id": i, "nome": n} for i, n in canais.items()],
        "vazio": not pessoas and not canais,
    }


def status() -> dict:
    from . import db, whatsapp
    env = ler_env()
    tem_navegador = (
        (PW_BROWSERS_DIR.exists() and bool(list(PW_BROWSERS_DIR.glob("chromium-*"))))
        or (Path("/ms-playwright").exists() and bool(list(Path("/ms-playwright").glob("chromium-*"))))
    )
    perfil = DATA_DIR / "ml_profile"
    state_ml = DATA_DIR / "ml_state.json"
    tem_sessao_ml = (
        (state_ml.exists() and state_ml.stat().st_size > 50)
        or (perfil.exists() and any(perfil.iterdir()))
    )
    st_wa = whatsapp.status()
    ponte_rodando = ponte.rodando() or st_wa.get("estado") != "ponte_desligada"
    canal = None
    try:
        arq = DATA_DIR / "canal.json"
        if arq.exists():
            canal = json.loads(arq.read_text(encoding="utf-8"))
            if canal.get("link") != env.get("WHATSAPP_CANAL"):
                canal = None
    except ValueError:
        canal = None

    tg_pronto = bool(env.get("TELEGRAM_BOT_TOKEN") and env.get("TELEGRAM_CHAT_ID") and env.get("TELEGRAM_OWNER_ID"))
    wa_pronto = bool(st_wa.get("conectado") and env.get("WHATSAPP_CANAL"))

    return {
        "whatsapp": st_wa,
        "ponte_rodando": ponte_rodando,
        "canal": canal,
        "bot_rodando": bot.rodando(),
        "acao_rodando": acao.rodando(),
        "acao_nome": _acao_nome[0] if acao.rodando() else None,
        "servidor": bool(os.environ.get("OFERTAS_SERVIDOR") or os.environ.get("NO_BROWSER")),
        "preenchidos": {k: bool(env.get(k)) for k in CHAVES},
        "navegador": tem_navegador,
        "sessao_ml": tem_sessao_ml,
        "tg_pronto": tg_pronto,
        "wa_pronto": wa_pronto,
        "pronto": tg_pronto or wa_pronto,
        "posts_total": db.total_postadas(),
        "posts_wa_hoje": db.postadas_whatsapp_hoje(),
        "teto_wa_dia": config.max_posts_dia_whatsapp,
    }


# ── Servidor HTTP ─────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _json(self, obj, code=200):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _corpo_json(self) -> dict:
        n = int(self.headers.get("Content-Length", 0))
        if not n:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError:
            return {}

    def do_GET(self):
        from . import whatsapp
        rota = urlparse(self.path).path
        try:
            if rota == "/":
                corpo = PAGINA.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(corpo)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(corpo)
            elif rota == "/api/status":
                self._json(status())
            elif rota == "/api/config":
                env = ler_env()
                saida = {}
                for k in CHAVES:
                    saida[k] = "" if (k in SEGREDOS and env.get(k)) else env.get(k, "")
                    saida[k + "__set"] = bool(env.get(k))
                self._json(saida)
            elif rota == "/api/logs":
                q = urlparse(self.path).query
                alvo = acao if "acao" in q else ponte if "ponte" in q else bot
                self._json({"linhas": list(alvo.linhas)})
            elif rota == "/api/nichos":
                from .nichos import catalogo, ler_selecao
                self._json({"catalogo": catalogo(), "selecionados": ler_selecao()})
            elif rota == "/api/whatsapp/grupos":
                self._json({"grupos": whatsapp.grupos()})
            else:
                self._json({"erro": "rota desconhecida"}, 404)
        except Exception as e:
            self._json({"erro": str(e)}, 500)

    def do_POST(self):
        from telegram import Bot
        import asyncio
        from . import db, pipeline, whatsapp
        from .formatter import montar_texto_whatsapp
        from .sources import detectar_fonte
        from .telegram_poster import postar_oferta

        rota = urlparse(self.path).path
        dados = self._corpo_json()
        try:
            if rota == "/api/config":
                atuais = ler_env()
                filtrados = {}
                for k in CHAVES:
                    if k not in dados:
                        continue
                    v = dados.get(k, "")
                    if k in SEGREDOS and not v and atuais.get(k):
                        continue
                    filtrados[k] = v
                salvar_env(filtrados)
                return self._json({"ok": True})

            if rota in ("/api/start", "/api/bot/ligar"):
                ok = bot.iniciar(_python_ofertas("run"), rotulo="Bot")
                return self._json({"ok": ok, "rodando": bot.rodando()})

            if rota in ("/api/stop", "/api/bot/desligar"):
                bot.parar()
                return self._json({"ok": True, "rodando": bot.rodando()})

            if rota == "/api/ponte/ligar":
                erro = ligar_ponte()
                return self._json({"ok": not erro, "erro": erro})

            if rota == "/api/whatsapp/sair":
                whatsapp.sair()
                return self._json({"ok": True})

            if rota == "/api/canal/verificar":
                info = whatsapp.canal(forcar=True)
                return self._json({"ok": True, **info})

            if rota == "/api/canal/teste":
                whatsapp.enviar("✅ Bot de ofertas conectado! As promoções vão aparecer aqui. 🔥")
                return self._json({"ok": True})

            if rota == "/api/acao":
                nome = dados.get("nome", "")
                mapa = {
                    "instalar-navegador": (["instalar-navegador"], "Instalando navegador"),
                    "ml-login": (["ml-login"], "Login no Mercado Livre"),
                    "testar-ml": (["testar", "ml"], "Testando Mercado Livre"),
                    "testar-shopee": (["testar", "shopee"], "Testando Shopee"),
                    "testar-amazon": (["testar", "amazon"], "Testando Amazon"),
                    "testar-aliexpress": (["testar", "aliexpress"], "Testando AliExpress"),
                    "testar-terabyte": (["testar", "terabyte"], "Testando Terabyte (gasta 1 chamada)"),
                }
                if nome not in mapa:
                    return self._json({"erro": "ação desconhecida"}, 400)
                if acao.rodando():
                    return self._json({"erro": f"Já rodando: {acao.rotulo}"}, 409)
                args, rotulo = mapa[nome]
                acao.linhas.clear()
                _acao_nome[0] = nome
                acao.iniciar(_python_ofertas(*args), rotulo=rotulo)
                return self._json({"ok": True})

            if rota == "/api/acao/parar":
                acao.parar()
                return self._json({"ok": True})

            if rota == "/api/detectar-ids":
                return self._json(detectar_ids())

            if rota == "/api/converter":
                fonte = detectar_fonte(dados.get("url", ""))
                if not fonte:
                    return self._json(
                        {"erro": "Link não reconhecido (ML, Shopee, Amazon, AliExpress ou Terabyte)"},
                        400,
                    )
                o = fonte.converter(dados["url"].strip())
                token = secrets.token_hex(6)
                _pendentes[token] = o
                return self._json({
                    "ok": True,
                    "token": token,
                    "texto": montar_texto_whatsapp(o),
                    "imagem": o.imagem,
                })

            if rota == "/api/publicar":
                o = _pendentes.pop(dados.get("token", ""), None)
                if not o:
                    return self._json({"erro": "Prévia expirada — gere de novo"}, 400)
                destino = dados.get("destino", "ambos")
                recarregar()
                postou = []
                if destino in ("ambos", "telegram") and config.bot_token and config.chat_id:
                    async def _tg():
                        b = Bot(config.bot_token)
                        async with b:
                            await postar_oferta(b, o, config.chat_id)
                    asyncio.run(_tg())
                    postou.append("Telegram")
                elif destino == "telegram":
                    return self._json({"erro": "Configure TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID"}, 400)

                if destino in ("ambos", "whatsapp") and whatsapp.configurado():
                    pipeline.publicar_whatsapp(o)
                    postou.append("WhatsApp")
                elif destino == "whatsapp":
                    return self._json({"erro": "Configure o destino do WhatsApp (WHATSAPP_CANAL)"}, 400)

                if not postou:
                    return self._json({"erro": "Nenhum destino configurado"}, 400)
                db.registrar(o)
                return self._json({"ok": True, "destinos": postou})

            if rota == "/api/nichos":
                from .nichos import salvar_selecao
                salvar_selecao(dados.get("selecionados") or [])
                return self._json({"ok": True})

            return self._json({"erro": "rota desconhecida"}, 404)
        except Exception as e:
            return self._json({"erro": str(e)}, 500)


def painel():
    url = f"http://{HOST}:{PORT}/"
    servidor = ThreadingHTTPServer((HOST, PORT), Handler)
    erro = ligar_ponte()
    print(f"\n  Painel de controle aberto em {url}")
    if erro:
        print(f"  ⚠️  {erro}")
    print("  (deixe esta janela aberta; feche-a para desligar painel, ponte e bot)\n")
    if os.getenv("AUTO_START_BOT", "").lower() in ("1", "true", "yes", "s", "sim"):
        print("  [AUTO_START_BOT] Iniciando bot automaticamente em segundo plano...")
        bot.iniciar(_python_ofertas("run"), rotulo="Bot")
    if os.getenv("NO_BROWSER", "").lower() not in ("1", "true", "yes"):
        try:
            webbrowser.open(url)
        except Exception:
            pass
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        bot.parar()
        ponte.parar()
        servidor.shutdown()
