"""Terabyte Shop: ofertas da vitrine + link de parceiro (parâmetro p=).

O programa de parceiros da Terabyte PROÍBE coleta automática sem autorização
(regras, condutas proibidas nº 7) — o site cai com robôs fazendo acesso demais.
Esta fonte só deve ficar ativa com autorização da Terabyte, e respeita um
ORÇAMENTO DE CHAMADAS: cada página carregada conta, a contagem fica salva em
data/terabyte_chamadas.json e o limite nunca é ultrapassado (padrão: 10 por 24h).

O conversor (colar link no privado) só acrescenta o p= — se o orçamento acabou,
o post sai sem consultar o site.
Link de parceiro: Central do Cliente > Parceiros > Links (código = valor do p=).
"""
import json
import logging
import os
import re
import sys
import time
from urllib.parse import urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from ..config import DATA_DIR, config
from ..models import Oferta
from ..utils import parse_preco_br

log = logging.getLogger("ofertas.terabyte")

URL_VITRINE = "https://www.terabyteshop.com.br/"
PERFIL_DIR = DATA_DIR / "tb_profile"
ARQ_CHAMADAS = DATA_DIR / "terabyte_chamadas.json"
_RE_ID = re.compile(r"/produto/(\d+)")


def e_link(url: str) -> bool:
    return "terabyteshop.com.br" in url


# ── Orçamento de chamadas ─────────────────────────────────────────────

def _limite() -> tuple[int, float]:
    f = config.fonte_tb
    return int(f.get("limite_chamadas", 10)), float(f.get("janela_horas", 24))


def _registro() -> list[float]:
    try:
        return [float(t) for t in json.loads(ARQ_CHAMADAS.read_text(encoding="utf-8"))]
    except (OSError, ValueError, TypeError):
        return []


def chamadas_restantes() -> int:
    limite, janela = _limite()
    corte = time.time() - janela * 3600
    return max(0, limite - sum(1 for t in _registro() if t >= corte))


def _gastar_chamada() -> bool:
    """Reserva 1 chamada. Retorna False (e não acessa o site) se o orçamento acabou."""
    limite, janela = _limite()
    agora = time.time()
    usadas = [t for t in _registro() if t >= agora - janela * 3600]
    if len(usadas) >= limite:
        return False
    usadas.append(agora)
    ARQ_CHAMADAS.write_text(json.dumps(usadas), encoding="utf-8")
    return True


# ── Link de parceiro ──────────────────────────────────────────────────

def link_parceiro(url: str) -> str:
    """URL do produto com p=<código> (substitui qualquer p= anterior, tira rastreios)."""
    partes = urlsplit(url.split("#")[0])
    return urlunsplit((partes.scheme or "https", partes.netloc, partes.path,
                       urlencode({"p": config.tb_parceiro}), ""))


# ── Navegador ─────────────────────────────────────────────────────────

def _carregar(url: str, esperar: str, timeout: int = 30000) -> str | None:
    """Carrega UMA página num Chromium/Chrome, bloqueando imagens/fontes. Gasta 1 chamada."""
    from playwright.sync_api import sync_playwright

    if not _gastar_chamada():
        log.info("Terabyte: orçamento de chamadas esgotado (%s por %sh) — pulando", *_limite())
        return None
    PERFIL_DIR.mkdir(parents=True, exist_ok=True)
    sem_tela = sys.platform != "win32" and not os.environ.get("DISPLAY")
    args = [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-setuid-sandbox",
        "--disable-dev-shm-usage",
    ]
    if not sem_tela:
        args += ["--window-position=-32000,-32000", "--window-size=1280,900"]

    with sync_playwright() as pw:
        kwargs = dict(
            channel="chrome",
            headless=sem_tela,
            locale="pt-BR",
            no_viewport=True,
            args=args,
            ignore_default_args=["--enable-automation"],
        )
        try:
            ctx = pw.chromium.launch_persistent_context(str(PERFIL_DIR), **kwargs)
        except Exception:
            kwargs.pop("channel", None)
            ctx = pw.chromium.launch_persistent_context(str(PERFIL_DIR), **kwargs)
        try:
            ctx.route(
                "**/*",
                lambda r: r.abort() if r.request.resource_type in ("image", "media", "font") else r.continue_(),
            )
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            try:
                page.wait_for_selector(esperar, timeout=timeout)
            except Exception:
                log.warning("Terabyte: página não carregou (Cloudflare?) — %s", page.url[:80])
                return None
            return page.content()
        finally:
            ctx.close()


# ── Ofertas da vitrine ────────────────────────────────────────────────

def _card_para_oferta(box) -> Oferta | None:
    a = box.select_one("a.product-item__name") or box.select_one("a.product-item__image")
    if not (a and a.get("href")):
        return None
    m = _RE_ID.search(a["href"])
    if not m:
        return None
    titulo = (a.get("title") or a.get_text(" ", strip=True)).strip()
    el = box.select_one(".product-item__new-price span")
    preco = parse_preco_br(el.get_text()) if el else None
    if preco is None:
        return None
    el = box.select_one(".product-item__old-price span")
    preco_original = parse_preco_br(el.get_text()) if el else None
    if preco_original is not None and preco_original <= preco:
        preco_original = None

    desconto = None
    partes = []
    for chip in box.select(".product-item__chip"):
        txt = chip.get_text(" ", strip=True)
        md = re.fullmatch(r"-?(\d+)\s*%", txt)
        if md:
            desconto = int(md.group(1))
        elif txt:
            partes.append(f"🔥 {txt}")
    rating = box.select_one(".ratings img")
    if rating and rating.get("alt"):
        nota = rating["alt"].replace("_", ",")
        qtd = box.select_one(".ratings span:nth-of-type(2)")
        partes.append(f"⭐ {nota}" + (f" {qtd.get_text(strip=True)}" if qtd else ""))
    if box.select_one(".freteG"):
        partes.append("🚚 Frete grátis")
    pix = box.select_one(".product-item__new-price small")
    if pix and "pix" in pix.get_text().lower():
        partes.append("💠 preço no Pix")

    img = box.select_one("img.image-thumbnail")
    url = a["href"].split("?")[0]
    return Oferta(
        plataforma="terabyte",
        id_produto=m.group(1),
        titulo=titulo,
        url_afiliado=link_parceiro(url),
        url_produto=url,
        preco=preco,
        preco_original=preco_original,
        desconto_pct=desconto,
        imagem=img.get("src") if img else None,
        extra=" · ".join(partes) or None,
    )


def _parse_vitrine(html: str) -> list[Oferta]:
    soup = BeautifulSoup(html, "lxml")
    boxes = soup.select(".product-item__box")
    ofertas = {o.id_produto: o for o in (_card_para_oferta(b) for b in boxes) if o}
    if boxes and not ofertas:
        log.warning("Terabyte: vitrine mudou de layout? %d cards, 0 lidos", len(boxes))
    return list(ofertas.values())


def buscar_ofertas() -> list[Oferta]:
    """Vitrine da página inicial: ~100 ofertas por 1 chamada."""
    if not config.tb_parceiro:
        log.warning("Terabyte ativa mas sem TERABYTE_PARCEIRO no .env — pulando")
        return []
    html = _carregar(URL_VITRINE, ".product-item__box")
    if not html:
        return []
    ofertas = _parse_vitrine(html)
    log.info("Terabyte: %d ofertas (restam %d chamadas na janela)", len(ofertas), chamadas_restantes())
    return ofertas


# ── Conversor ─────────────────────────────────────────────────────────

def _titulo_da_url(url: str) -> str | None:
    m = re.search(r"/produto/\d+/([^/?#]+)", url)
    if not m:
        return None
    slug = m.group(1).replace("-", " ").strip()
    return slug[:1].upper() + slug[1:] if slug else None


def converter(url: str) -> Oferta:
    """Link de produto -> Oferta com p= de parceiro. Lê a página só se houver orçamento."""
    if not config.tb_parceiro:
        raise RuntimeError("Configure TERABYTE_PARCEIRO no .env (código do p= do seu link de parceiro)")
    url = url.split("#")[0].split("?")[0]
    m = _RE_ID.search(url)
    if not m:
        raise ValueError("Não achei o código do produto nesse link da Terabyte (/produto/<número>/...)")
    titulo = preco = preco_original = imagem = None

    if config.fonte_tb.get("ler_produto_no_conversor", True) and chamadas_restantes() > 0:
        html = _carregar(url, "h1", timeout=20000)
        if html:
            soup = BeautifulSoup(html, "lxml")
            el = soup.select_one('meta[property="og:image"]')
            imagem = el.get("content") if el else None
            for s in soup.select('script[type="application/ld+json"]'):
                try:
                    dados = json.loads(s.string or "")
                except ValueError:
                    continue
                for d in dados if isinstance(dados, list) else [dados]:
                    if isinstance(d, dict) and d.get("@type") == "Product":
                        titulo = d.get("name") or titulo
                        ofs = d.get("offers") or {}
                        ofs = ofs[0] if isinstance(ofs, list) and ofs else ofs
                        try:
                            preco = float(ofs.get("price") or ofs.get("lowPrice"))
                        except (TypeError, ValueError, AttributeError):
                            pass
                        img = d.get("image")
                        imagem = imagem or (img[0] if isinstance(img, list) and img else img)
            if not titulo:
                el = soup.select_one("h1")
                titulo = el.get_text(" ", strip=True) if el else None
            el = soup.select_one("#valVista, .val-prod, .product-price")
            if preco is None and el:
                preco = parse_preco_br(el.get_text())
            el = soup.select_one("#valParc, .old-price del, del")
            if el:
                po = parse_preco_br(el.get_text())
                preco_original = po if po and preco and po > preco else None

    return Oferta(
        plataforma="terabyte",
        id_produto=m.group(1),
        titulo=titulo or _titulo_da_url(url) or "Oferta Terabyte",
        url_afiliado=link_parceiro(url),
        url_produto=url,
        preco=preco,
        preco_original=preco_original,
        imagem=imagem,
    )
