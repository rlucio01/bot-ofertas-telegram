"""Bot interativo e agendador: posta ciclos automáticos (Telegram e/ou WhatsApp)
e, no privado do Telegram, converte qualquer link colado em post com link de afiliado.
"""
import asyncio
import logging
import secrets
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from . import db, pipeline, whatsapp
from .config import config
from .models import Oferta
from .sources import detectar_fonte
from .telegram_poster import postar_oferta
from .utils import extrair_urls

log = logging.getLogger("ofertas.bot")

_pendentes: dict[str, Oferta] = {}


async def _cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🤖 Bot de ofertas no ar!\n\n"
        "• Cole aqui um link do Mercado Livre, Shopee, Amazon, AliExpress ou Terabyte e eu "
        "preparo o post com o seu link de afiliado (para Telegram e/ou WhatsApp).\n"
        "• /id — mostra o id deste chat (ou do canal, se você encaminhar um post dele)\n"
        "• /ciclo — roda uma busca de ofertas agora\n"
        "• /status — situação do bot (Telegram + WhatsApp)"
    )


async def _cmd_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        f"Este chat: `{update.effective_chat.id}`\n"
        f"Seu user id: `{update.effective_user.id}`\n\n"
        "Para descobrir o id do canal, encaminhe aqui qualquer post dele.",
        parse_mode="Markdown",
    )


async def _cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    fontes = [
        nome
        for nome, f in (
            ("Mercado Livre", config.fonte_ml),
            ("Shopee", config.fonte_shopee),
            ("Amazon", config.fonte_amazon),
            ("AliExpress", config.fonte_ali),
            ("Terabyte", config.fonte_tb),
        )
        if f.get("ativa")
    ]
    st_wa = whatsapp.status()
    if not whatsapp.configurado():
        wa_txt = "não configurado"
    elif st_wa.get("conectado"):
        teto = f"/{config.max_posts_dia_whatsapp}" if config.max_posts_dia_whatsapp else ""
        wa_txt = f"conectado (+{st_wa.get('numero') or '?'}) · {db.postadas_whatsapp_hoje()}{teto} hoje"
    else:
        wa_txt = f"desconectado ({st_wa.get('estado')})"

    await update.message.reply_text(
        f"📊 {db.total_postadas()} ofertas postadas até agora\n"
        f"📲 WhatsApp: {wa_txt}\n"
        f"🔎 Fontes automáticas: {', '.join(fontes) or 'nenhuma'}\n"
        f"⏱ Ciclo a cada {config.intervalo_minutos} min, "
        f"máx. {config.max_posts_por_ciclo} posts por ciclo\n"
        f"🎯 Desconto mínimo: {config.desconto_minimo}%"
    )


def _e_dono(update: Update) -> bool:
    user_id = update.effective_user.id if update.effective_user else 0
    return bool(config.owner_ids) and user_id in config.owner_ids


async def _cmd_ciclo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not _e_dono(update):
        return
    await update.message.reply_text("🔄 Rodando um ciclo de busca...")
    postadas = await pipeline.executar_ciclo(ctx.bot)
    await update.message.reply_text(f"✅ Ciclo terminou: {postadas} oferta(s) postada(s).")


async def _receber_link(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not config.owner_ids:
        await update.message.reply_text(
            "⚠️ Defina TELEGRAM_OWNER_ID no .env para usar o conversor.\n"
            f"Seu user id é `{update.effective_user.id}`.",
            parse_mode="Markdown",
        )
        return
    if not _e_dono(update):
        return

    msg = update.effective_message
    urls = extrair_urls(msg.text or msg.caption or "")
    fonte = url = None
    for u in urls:
        fonte = detectar_fonte(u)
        if fonte:
            url = u
            break
    if not fonte:
        await update.message.reply_text(
            "Não reconheci nenhum link de ML, Shopee, Amazon, AliExpress ou Terabyte aí. 🤔"
        )
        return

    aviso = await update.message.reply_text("🔎 Convertendo, um instante...")
    try:
        oferta = await asyncio.to_thread(fonte.converter, url)
    except Exception as e:
        await aviso.edit_text(f"❌ Não consegui converter: {e}")
        return
    await aviso.delete()

    token = secrets.token_hex(4)
    _pendentes[token] = oferta
    linhas_botoes = [[InlineKeyboardButton("🛒 Pegar oferta", url=oferta.url_afiliado)]]
    if whatsapp.configurado():
        linhas_botoes.append([
            InlineKeyboardButton("✅ Só Telegram", callback_data=f"post_tg:{token}"),
            InlineKeyboardButton("📲 Só WhatsApp", callback_data=f"post_wa:{token}"),
        ])
        linhas_botoes.append([
            InlineKeyboardButton("🚀 Postar nos dois", callback_data=f"post_all:{token}"),
            InlineKeyboardButton("🗑 Descartar", callback_data=f"drop:{token}"),
        ])
    else:
        linhas_botoes.append([
            InlineKeyboardButton("✅ Postar no canal", callback_data=f"post_tg:{token}"),
            InlineKeyboardButton("🗑 Descartar", callback_data=f"drop:{token}"),
        ])

    await postar_oferta(
        ctx.bot,
        oferta,
        update.effective_chat.id,
        teclado=InlineKeyboardMarkup(linhas_botoes),
    )


async def _receber_forward(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    msg = update.effective_message
    texto = msg.text or msg.caption or ""
    if any(detectar_fonte(u) for u in extrair_urls(texto)):
        await _receber_link(update, ctx)
        return
    origem = getattr(msg, "forward_origin", None)
    chat_origem = getattr(origem, "chat", None)
    if chat_origem:
        await msg.reply_text(
            f"📢 Id desse canal/grupo: `{chat_origem.id}`\n"
            "É o valor de TELEGRAM_CHAT_ID no .env.",
            parse_mode="Markdown",
        )
    else:
        await msg.reply_text(
            "Não consegui ver de onde veio — encaminhe direto do canal, sem intermediários."
        )


async def _callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not _e_dono(update):
        await q.answer("⚠️ Você não tem permissão para esta ação.", show_alert=True)
        return
    await q.answer()
    acao, _, token = q.data.partition(":")
    oferta = _pendentes.pop(token, None)

    async def _status(texto: str):
        if q.message.photo:
            await q.edit_message_caption((q.message.caption or "") + f"\n\n{texto}")
        else:
            await q.edit_message_text((q.message.text or "") + f"\n\n{texto}")

    if not oferta:
        await _status("⚠️ Essa prévia expirou — mande o link de novo.")
        return

    if acao in ("post", "post_tg"):
        await postar_oferta(ctx.bot, oferta, config.chat_id)
        db.registrar(oferta)
        await _status("✅ Postada no Telegram!")
    elif acao == "post_wa":
        try:
            await asyncio.to_thread(pipeline.publicar_whatsapp, oferta)
            db.registrar(oferta)
            await _status("📲 Postada no WhatsApp!")
        except Exception as e:
            _pendentes[token] = oferta
            await _status(f"❌ Falha no WhatsApp: {e}")
    elif acao == "post_all":
        resultados = []
        ok_algum = False
        try:
            await postar_oferta(ctx.bot, oferta, config.chat_id)
            resultados.append("✅ Telegram")
            ok_algum = True
        except Exception as e:
            resultados.append(f"❌ Telegram: {e}")
        try:
            await asyncio.to_thread(pipeline.publicar_whatsapp, oferta)
            resultados.append("📲 WhatsApp")
            ok_algum = True
        except Exception as e:
            resultados.append(f"❌ WhatsApp: {e}")
        if ok_algum:
            db.registrar(oferta)
        await _status(" · ".join(resultados))
    else:
        await _status("🗑 Descartada.")


async def _job_ciclo(ctx: ContextTypes.DEFAULT_TYPE):
    try:
        await pipeline.executar_ciclo(ctx.bot)
    except Exception as e:
        log.exception("Ciclo automático falhou")
        await pipeline.avisar_dono(ctx.bot, f"⚠️ O ciclo automático falhou: {type(e).__name__}: {e}")


def _rodar_somente_whatsapp():
    """Loop contínuo quando o usuário configura apenas WhatsApp (sem token do Telegram)."""
    log.info(
        "Bot rodando em modo WhatsApp — ciclo a cada %d min, até %d posts por ciclo e %s/dia no WhatsApp",
        config.intervalo_minutos,
        config.max_posts_por_ciclo,
        config.max_posts_dia_whatsapp or "sem teto",
    )
    proximo = time.time() + 30
    while True:
        if time.time() >= proximo:
            try:
                asyncio.run(pipeline.executar_ciclo(None))
            except Exception:
                log.exception("Ciclo automático falhou")
            proximo = time.time() + config.intervalo_minutos * 60
        time.sleep(5)


def rodar():
    if whatsapp.configurado():
        whatsapp.garantir_ponte()

    if not config.bot_token:
        if whatsapp.configurado():
            _rodar_somente_whatsapp()
            return
        raise SystemExit("Configure TELEGRAM_BOT_TOKEN ou WHATSAPP_CANAL no .env.")

    app = Application.builder().token(config.bot_token).build()
    app.add_handler(CommandHandler("start", _cmd_start))
    app.add_handler(CommandHandler("id", _cmd_id))
    app.add_handler(CommandHandler("status", _cmd_status))
    app.add_handler(CommandHandler("ciclo", _cmd_ciclo))
    app.add_handler(CallbackQueryHandler(_callback))
    app.add_handler(MessageHandler(filters.FORWARDED & filters.ChatType.PRIVATE, _receber_forward))
    app.add_handler(
        MessageHandler(
            (filters.TEXT | filters.CAPTION) & filters.ChatType.PRIVATE & ~filters.COMMAND,
            _receber_link,
        )
    )

    tem_fonte = any(
        f.get("ativa")
        for f in (
            config.fonte_ml,
            config.fonte_shopee,
            config.fonte_amazon,
            config.fonte_ali,
            config.fonte_tb,
        )
    )
    tem_destino = bool(config.chat_id or whatsapp.configurado())
    if tem_fonte and config.intervalo_minutos > 0 and tem_destino:
        app.job_queue.run_repeating(_job_ciclo, interval=config.intervalo_minutos * 60, first=30)
        log.info("Ciclo automático a cada %d min", config.intervalo_minutos)
    else:
        log.info("Ciclo automático desligado (sem fonte ativa ou sem destino configurado)")

    log.info("Bot rodando — fale com ele no privado do Telegram")
    app.run_polling(allowed_updates=Update.ALL_TYPES)
