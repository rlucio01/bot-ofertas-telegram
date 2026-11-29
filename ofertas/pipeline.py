import asyncio
import logging
import random
import re

from telegram import Bot

from . import db, whatsapp
from .config import config, dentro_do_horario
from .formatter import montar_texto_whatsapp
from .models import Oferta
from .sources import aliexpress, amazon, mercadolivre, shopee, terabyte
from .telegram_poster import postar_oferta

log = logging.getLogger("ofertas.pipeline")


def coletar() -> list[Oferta]:
    """Busca ofertas nas fontes automáticas ativas (sem link de afiliado ainda, no caso do ML)."""
    todas: list[Oferta] = []

    if config.fonte_shopee.get("ativa"):
        if config.shopee_app_id and config.shopee_app_secret:
            try:
                todas += shopee.buscar_ofertas(int(config.fonte_shopee.get("limite", 30)))
            except Exception as e:
                log.error("Shopee: %s", e)
        else:
            log.warning("Shopee ativa no config.yaml mas sem credenciais no .env — pulando")

    if config.fonte_ali.get("ativa"):
        if aliexpress.tem_api():
            try:
                todas += aliexpress.buscar_ofertas(int(config.fonte_ali.get("limite", 30)))
            except Exception as e:
                log.error("AliExpress: %s", e)
        else:
            log.warning("AliExpress ativa no config.yaml mas sem credenciais no .env — pulando")

    if config.fonte_tb.get("ativa"):
        try:
            todas += terabyte.buscar_ofertas()
        except Exception as e:
            log.error("Terabyte: %s", e)

    if config.fonte_amazon.get("ativa"):
        if config.amazon_tag:
            try:
                todas += amazon.buscar_ofertas()
            except Exception as e:
                log.error("Amazon: %s", e)
        else:
            log.warning("Amazon ativa no config.yaml mas sem AMAZON_TAG no .env — pulando")

    if config.fonte_ml.get("ativa"):
        if mercadolivre.tem_sessao():
            try:
                todas += mercadolivre.buscar_ofertas()
            except Exception as e:
                log.error("Mercado Livre: %s", e)
        else:
            log.warning("Mercado Livre ativo mas sem sessão de afiliado — rode: uv run python -m ofertas ml-login")

    return todas


def filtrar(ofertas: list[Oferta]) -> list[Oferta]:
    aprovadas = []
    for o in ofertas:
        if not o.titulo:
            continue
        if db.ja_postada(o.uid, config.nao_repetir_dias):
            continue
        if config.desconto_minimo and (o.desconto or 0) < config.desconto_minimo:
            continue
        if o.preco is not None:
            if config.preco_minimo and o.preco < config.preco_minimo:
                continue
            if config.preco_maximo and o.preco > config.preco_maximo:
                continue
        titulo = o.titulo.lower()
        if any(p in titulo for p in config.palavras_bloqueadas):
            continue
        aprovadas.append(o)
    return aprovadas


def _chave_similar(titulo: str) -> str:
    """Variações do mesmo produto (cor, tamanho) costumam repetir as primeiras palavras."""
    return " ".join(re.findall(r"\w+", titulo.lower())[:5])


def escolher(ofertas: list[Oferta], n: int) -> list[Oferta]:
    """Top N por desconto, alternando plataformas e pulando variações do mesmo produto."""
    filas: dict[str, list[Oferta]] = {}
    for o in sorted(ofertas, key=lambda o: o.desconto or 0, reverse=True):
        filas.setdefault(o.plataforma, []).append(o)
    ordem = sorted(filas.values(), key=lambda f: f[0].desconto or 0, reverse=True)
    escolhidas: list[Oferta] = []
    vistas: set[str] = set()
    while len(escolhidas) < n and any(ordem):
        for fila in ordem:
            while fila:
                o = fila.pop(0)
                chave = _chave_similar(o.titulo)
                if chave not in vistas:
                    vistas.add(chave)
                    escolhidas.append(o)
                    break
            if len(escolhidas) >= n:
                break
    return escolhidas


def publicar_whatsapp(o: Oferta) -> None:
    """Posta uma oferta no(s) destino(s) configurado(s) do WhatsApp e contabiliza no DB."""
    whatsapp.enviar(montar_texto_whatsapp(o), o.imagem)
    db.registrar_whatsapp(o)


async def avisar_dono(bot: Bot | None, texto: str) -> None:
    """Manda um aviso no privado do(s) dono(s) no Telegram (se configurado)."""
    if not bot or not config.owner_ids:
        return
    for oid in config.owner_ids:
        try:
            await bot.send_message(oid, texto)
        except Exception as e:
            log.warning("Não consegui avisar o dono (%s): %s", oid, e)


async def executar_ciclo(bot: Bot | None = None) -> int:
    """Um ciclo completo: coletar -> filtrar -> escolher -> gerar links -> postar. Retorna nº de ofertas postadas."""
    if not dentro_do_horario():
        log.info("Fora do horário ativo (%s) — ciclo pulado", config.horario_ativo)
        return 0

    usar_tg = bool(bot and config.bot_token and config.chat_id)
    wa_configurado = whatsapp.configurado()
    usar_wa = bool(wa_configurado and whatsapp.conectado())

    if wa_configurado and not usar_wa:
        log.warning("WhatsApp configurado mas desconectado (leia o QR code no painel)")

    restam_wa = 0
    if usar_wa:
        restam_wa = (
            (config.max_posts_dia_whatsapp - db.postadas_whatsapp_hoje())
            if config.max_posts_dia_whatsapp
            else 10**6
        )
        if restam_wa <= 0:
            log.info("Teto de %d posts/dia no WhatsApp atingido — WhatsApp pulado neste ciclo",
                     config.max_posts_dia_whatsapp)
            usar_wa = False

    if not usar_tg and not usar_wa:
        log.info("Nenhum destino ativo (Telegram/WhatsApp) — ciclo pulado")
        return 0

    brutas = await asyncio.to_thread(coletar)
    boas = filtrar(brutas)
    escolhidas = escolher(boas, config.max_posts_por_ciclo)

    # Mercado Livre: gerar link de afiliado só das escolhidas (linkbuilder é caro)
    ml_pendentes = [o for o in escolhidas if o.plataforma == "mercadolivre" and not o.url_afiliado]
    if ml_pendentes:
        try:
            await asyncio.to_thread(mercadolivre.gerar_links_afiliado, ml_pendentes)
        except Exception as e:
            log.error("Linkbuilder ML falhou: %s", e)
            if "Sessão" in str(e):
                await avisar_dono(bot, f"⚠️ Mercado Livre parou de gerar links: {e}")

    postadas = 0
    for o in escolhidas:
        if not o.url_afiliado:
            log.warning("Sem link de afiliado, pulando: %s", o.titulo[:60])
            continue

        postou_algum = False

        if usar_tg:
            try:
                await postar_oferta(bot, o, config.chat_id)
                postou_algum = True
            except Exception as e:
                log.error("Falha ao postar no Telegram '%s': %s", o.titulo[:60], e)

        if usar_wa and restam_wa > 0:
            try:
                await asyncio.to_thread(publicar_whatsapp, o)
                restam_wa -= 1
                postou_algum = True
                log.info("Postado no WhatsApp: %s", o.titulo[:70])
            except Exception as e:
                log.error("Falha ao postar no WhatsApp '%s': %s", o.titulo[:60], e)

        if not postou_algum:
            continue

        db.registrar(o)
        postadas += 1
        if o is not escolhidas[-1]:
            extra_wa = random.randint(0, max(0, config.variacao_espacamento)) if usar_wa else 0
            await asyncio.sleep(config.espacamento_segundos + extra_wa)

    log.info("Ciclo: %d coletadas, %d aprovadas, %d postadas", len(brutas), len(boas), postadas)
    return postadas
