import os
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Navegador do Playwright fica dentro do projeto: instalações no AppData podem
# não ser visíveis entre sessões diferentes (sandbox). Instale com:
# uv run python -m ofertas instalar-navegador
os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(DATA_DIR / "pw-browsers"))
PW_BROWSERS_DIR = Path(os.environ["PLAYWRIGHT_BROWSERS_PATH"])

ENV_PATH = (BASE_DIR / ".env") if (BASE_DIR / ".env").exists() else (DATA_DIR / ".env")
load_dotenv(BASE_DIR / ".env")
if ENV_PATH != BASE_DIR / ".env" and ENV_PATH.exists():
    load_dotenv(ENV_PATH, override=True)


def _ler_yaml() -> dict:
    caminho = BASE_DIR / "config.yaml"
    if not caminho.exists():
        return {}
    with open(caminho, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


class Config:
    def __init__(self):
        y = _ler_yaml()
        geral = y.get("geral") or {}
        filtros = y.get("filtros") or {}

        # .env (segredos) — Telegram
        self.bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.chat_id: str = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        raw_owner = os.getenv("TELEGRAM_OWNER_ID", "").strip()
        self.owner_ids: list[int] = [
            int(x.strip()) for x in raw_owner.split(",") if x.strip().lstrip("-").isdigit()
        ]
        self.owner_id: int = self.owner_ids[0] if self.owner_ids else 0

        # .env — WhatsApp
        self.whatsapp_canal: str = os.getenv("WHATSAPP_CANAL", "").strip()
        self.ponte_porta: int = int(os.getenv("PONTE_PORTA", "8494").strip() or 8494)

        # .env — Afiliados
        self.amazon_tag: str = os.getenv("AMAZON_TAG", "").strip()
        self.amazon_credential_id: str = os.getenv("AMAZON_CREDENTIAL_ID", "").strip()
        self.amazon_credential_secret: str = os.getenv("AMAZON_CREDENTIAL_SECRET", "").strip()
        self.ml_etiqueta: str = os.getenv("ML_ETIQUETA", "").strip()
        self.ml_proxy_url: str = os.getenv("ML_PROXY_URL", "").strip()
        self.shopee_app_id: str = os.getenv("SHOPEE_APP_ID", "").strip()
        self.shopee_app_secret: str = os.getenv("SHOPEE_APP_SECRET", "").strip()
        self.ali_app_key: str = os.getenv("ALIEXPRESS_APP_KEY", "").strip()
        self.ali_app_secret: str = os.getenv("ALIEXPRESS_APP_SECRET", "").strip()
        self.ali_tracking_id: str = os.getenv("ALIEXPRESS_TRACKING_ID", "").strip()
        self.tb_parceiro: str = os.getenv("TERABYTE_PARCEIRO", "").strip()

        # config.yaml
        self.intervalo_minutos: int = int(geral.get("intervalo_minutos", 45))
        self.max_posts_por_ciclo: int = int(geral.get("max_posts_por_ciclo", 3))
        self.espacamento_segundos: int = int(geral.get("espacamento_segundos", 120))
        self.variacao_espacamento: int = int(geral.get("variacao_espacamento_segundos", 60))
        self.max_posts_dia_whatsapp: int = int(
            geral.get("max_posts_dia_whatsapp", geral.get("max_posts_dia", 30))
        )
        self.nao_repetir_dias: int = int(geral.get("nao_repetir_dias", 7))
        self.horario_ativo: str = str(geral.get("horario_ativo") or "").strip()

        self.desconto_minimo: int = int(filtros.get("desconto_minimo", 0))
        self.preco_minimo: float = float(filtros.get("preco_minimo", 0))
        self.preco_maximo: float = float(filtros.get("preco_maximo", 0))
        self.palavras_bloqueadas: list[str] = [
            str(p).lower() for p in (filtros.get("palavras_bloqueadas") or [])
        ]

        fontes = y.get("fontes") or {}
        self.fonte_ml: dict = fontes.get("mercadolivre") or {"ativa": False}
        self.fonte_shopee: dict = fontes.get("shopee") or {"ativa": False}
        self.fonte_amazon: dict = fontes.get("amazon") or {"ativa": False}
        self.fonte_ali: dict = fontes.get("aliexpress") or {"ativa": False}
        self.fonte_tb: dict = fontes.get("terabyte") or {"ativa": False}

        # Seleção de nichos feita no painel (data/nichos.json). Se houver, ela
        # SUBSTITUI as categorias/departamentos/buscas do config.yaml.
        self.nichos: list[str] = []
        try:
            from .nichos import expandir, ler_selecao
            self.nichos = ler_selecao()
            if self.nichos:
                exp = expandir(self.nichos)
                self.fonte_ml = {**self.fonte_ml, "categorias": exp["ml"]}
                self.fonte_amazon = {
                    **self.fonte_amazon,
                    "departamentos": exp["amazon_dep"],
                    "buscas": exp["amazon_buscas"],
                }
                self.fonte_shopee = {**self.fonte_shopee, "buscas": exp["shopee"]}
                self.fonte_ali = {**self.fonte_ali, "buscas": exp["ali"]}
                if not exp["tech"]:
                    self.fonte_tb = {**self.fonte_tb, "ativa": False}
        except Exception:
            pass


config = Config()


def recarregar() -> None:
    """Relê .env e config.yaml no MESMO objeto (quem importou `config` já vê os valores novos)."""
    load_dotenv(BASE_DIR / ".env", override=True)
    if ENV_PATH != BASE_DIR / ".env" and ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=True)
    config.__init__()


def dentro_do_horario(agora: datetime | None = None) -> bool:
    """True se agora está dentro de geral.horario_ativo (aceita janela virando a noite)."""
    if not config.horario_ativo:
        return True
    try:
        inicio, fim = config.horario_ativo.split("-")
        h1, m1 = (int(x) for x in inicio.strip().split(":"))
        h2, m2 = (int(x) for x in fim.strip().split(":"))
    except ValueError:
        return True
    agora = agora or datetime.now()
    t, a, b = agora.hour * 60 + agora.minute, h1 * 60 + m1, h2 * 60 + m2
    return a <= t < b if a <= b else (t >= a or t < b)


def verificar() -> list[str]:
    """Retorna a lista do que ainda falta configurar."""
    pendencias = []
    tem_telegram = bool(config.bot_token and config.chat_id)
    tem_whatsapp = bool(config.whatsapp_canal)

    if not tem_telegram and not tem_whatsapp:
        pendencias.append("Configure TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID e/ou WHATSAPP_CANAL")
    if config.bot_token and not config.chat_id:
        pendencias.append("TELEGRAM_CHAT_ID (canal/grupo onde o bot vai postar)")
    if config.bot_token and not config.owner_ids:
        pendencias.append("TELEGRAM_OWNER_ID (seu user id — mande /id para o bot)")

    if not config.amazon_tag:
        pendencias.append("AMAZON_TAG (tag/Store ID do Amazon Associates)")
    if config.fonte_amazon.get("ativa") and not (config.amazon_credential_id and config.amazon_credential_secret):
        pendencias.append("AMAZON_CREDENTIAL_ID / AMAZON_CREDENTIAL_SECRET (Creators API — busca automática)")
    if not (config.shopee_app_id and config.shopee_app_secret):
        pendencias.append("SHOPEE_APP_ID / SHOPEE_APP_SECRET (painel de afiliados > Open API)")
    if config.fonte_ali.get("ativa") and not (config.ali_app_key and config.ali_app_secret and config.ali_tracking_id):
        pendencias.append("ALIEXPRESS_APP_KEY / APP_SECRET / TRACKING_ID (portals.aliexpress.com > Tools > API)")
    if config.fonte_tb.get("ativa") and not config.tb_parceiro:
        pendencias.append("TERABYTE_PARCEIRO (código do p= — Central do Cliente > Parceiros > Links)")
    if not config.ml_etiqueta:
        pendencias.append("ML_ETIQUETA (a 'Etiqueta em uso' do Linkbuilder do ML)")

    tem_navegador = (
        (PW_BROWSERS_DIR.exists() and bool(list(PW_BROWSERS_DIR.glob("chromium-*"))))
        or (Path("/ms-playwright").exists() and bool(list(Path("/ms-playwright").glob("chromium-*"))))
    )
    if not tem_navegador:
        pendencias.append("Chromium do Playwright (rode: uv run python -m ofertas instalar-navegador)")
    perfil_ml = DATA_DIR / "ml_profile"
    state_ml = DATA_DIR / "ml_state.json"
    tem_sessao_ml = (
        (state_ml.exists() and state_ml.stat().st_size > 50)
        or (perfil_ml.exists() and any(perfil_ml.iterdir()))
    )
    if not tem_sessao_ml:
        pendencias.append("Sessão do Mercado Livre (rode: uv run python -m ofertas ml-login)")
    return pendencias
