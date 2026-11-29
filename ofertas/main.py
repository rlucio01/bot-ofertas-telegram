import argparse
import asyncio
import logging
import sys


def _log():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def cmd_check(_):
    from . import whatsapp
    from .config import config, verificar
    from .sources import aliexpress, mercadolivre

    pendencias = verificar()
    print("── Checagem da configuração ──")
    if config.bot_token:
        print("✅ Token do bot (Telegram)")
    if config.chat_id:
        print(f"✅ Canal/grupo Telegram: {config.chat_id}")
    if config.owner_ids:
        print(f"✅ Owner id(s) Telegram: {', '.join(str(i) for i in config.owner_ids)}")
    st_wa = whatsapp.status()
    print(
        f"{'✅' if st_wa.get('conectado') else '⚠️ '} WhatsApp: {st_wa.get('estado')}"
        + (f" (+{st_wa.get('numero')})" if st_wa.get("numero") else "")
    )
    if config.whatsapp_canal:
        print(f"✅ Destino WhatsApp: {config.whatsapp_canal}")
    if config.amazon_tag:
        print(f"✅ Amazon tag: {config.amazon_tag}")
    if config.shopee_app_id and config.shopee_app_secret:
        print("✅ Credenciais Shopee")
    if aliexpress.tem_api():
        print("✅ Credenciais AliExpress")
    if config.tb_parceiro:
        print(f"✅ Terabyte parceiro: p={config.tb_parceiro}")
    if mercadolivre.tem_sessao():
        print("✅ Sessão do Mercado Livre")
    for p in pendencias:
        print(f"⚠️  Falta: {p}")
    if not pendencias:
        print("\n🎉 Tudo pronto! Rode: uv run python -m ofertas run")


def cmd_run(_):
    from .bot_interativo import rodar
    rodar()


def cmd_ciclo(_):
    from telegram import Bot
    from . import pipeline, whatsapp
    from .config import config

    if whatsapp.configurado():
        whatsapp.garantir_ponte()

    tem_tg = bool(config.bot_token and config.chat_id)
    tem_wa = whatsapp.configurado()
    if not tem_tg and not tem_wa:
        raise SystemExit("Configure TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID e/ou WHATSAPP_CANAL antes.")

    async def go():
        if tem_tg:
            bot = Bot(config.bot_token)
            async with bot:
                await pipeline.executar_ciclo(bot)
        else:
            await pipeline.executar_ciclo(None)

    asyncio.run(go())


def _converter(url: str):
    from .sources import detectar_fonte
    fonte = detectar_fonte(url)
    if not fonte:
        raise SystemExit(
            "Link não reconhecido (esperado: Mercado Livre, Shopee, Amazon, AliExpress ou Terabyte)."
        )
    return fonte.converter(url)


def cmd_converter(args):
    from .formatter import montar_texto_whatsapp
    o = _converter(args.url)
    print(f"Plataforma:    {o.plataforma}")
    print(f"Título:        {o.titulo}")
    print(f"Preço:         {o.preco}  (de {o.preco_original})  -{o.desconto or 0}%")
    print(f"Imagem:        {o.imagem}")
    print(f"Link afiliado: {o.url_afiliado}")
    print("\n── Prévia WhatsApp ──")
    print(montar_texto_whatsapp(o))


def cmd_postar(args):
    from telegram import Bot
    from . import db, pipeline, whatsapp
    from .config import config
    from .telegram_poster import postar_oferta

    destino = args.destino
    quer_tg = destino in ("ambos", "telegram") and bool(config.bot_token and config.chat_id)
    quer_wa = destino in ("ambos", "whatsapp") and whatsapp.configurado()

    if destino == "telegram" and not (config.bot_token and config.chat_id):
        raise SystemExit("Configure TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID antes.")
    if destino == "whatsapp" and not whatsapp.configurado():
        raise SystemExit("Configure WHATSAPP_CANAL antes.")
    if not quer_tg and not quer_wa:
        raise SystemExit("Nenhum destino configurado (Telegram ou WhatsApp).")

    if quer_wa:
        whatsapp.garantir_ponte()

    o = _converter(args.url)

    async def go():
        postou = []
        if quer_tg:
            bot = Bot(config.bot_token)
            async with bot:
                await postar_oferta(bot, o, config.chat_id)
            postou.append("Telegram")
        if quer_wa:
            pipeline.publicar_whatsapp(o)
            postou.append("WhatsApp")
        db.registrar(o)
        print(f"✅ Postada ({' + '.join(postou)}): {o.titulo[:60]}")

    asyncio.run(go())


def cmd_painel(_):
    from .painel import painel
    painel()


def cmd_instalar_navegador(_):
    import subprocess
    from . import config  # noqa: F401 — define PLAYWRIGHT_BROWSERS_PATH (data/pw-browsers)
    r = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"])
    if r.returncode == 0:
        print("✅ Chromium instalado em data\\pw-browsers")
    raise SystemExit(r.returncode)


def cmd_ml_login(_):
    from .sources import mercadolivre
    mercadolivre.ml_login()


def cmd_ml_export(_):
    from .sources import mercadolivre
    if mercadolivre.salvar_sessao_json():
        print("✅ Sessão do Mercado Livre exportada para data/ml_state.json com sucesso!")
    else:
        print("❌ Falha ao exportar sessão.")


def cmd_testar(args):
    from .config import config

    if args.fonte == "ml":
        from .sources import mercadolivre
        ofertas = mercadolivre.buscar_ofertas()
    elif args.fonte == "shopee":
        from .sources import shopee
        ofertas = shopee.buscar_ofertas(10)
    elif args.fonte == "amazon":
        from .sources import amazon
        if not config.amazon_tag:
            raise SystemExit("Preencha AMAZON_TAG no .env")
        ofertas = amazon.buscar_ofertas()
    elif args.fonte == "aliexpress":
        from .sources import aliexpress
        if not aliexpress.tem_api():
            raise SystemExit("Preencha as credenciais do AliExpress no .env")
        ofertas = aliexpress.buscar_ofertas(10)
    elif args.fonte == "terabyte":
        from .sources import terabyte
        print(f"(orçamento Terabyte: restam {terabyte.chamadas_restantes()} chamadas — este teste gasta 1)")
        ofertas = terabyte.buscar_ofertas()
    else:
        raise SystemExit("Fontes testáveis: ml, shopee, amazon, aliexpress, terabyte")

    ofertas.sort(key=lambda o: o.desconto or 0, reverse=True)
    for o in ofertas[:10]:
        print(f"[-{o.desconto or 0:>2}%] R$ {o.preco} (de {o.preco_original}) — {o.titulo[:60]}")
        if o.extra:
            print(f"       {o.extra}")
    print(f"\nTotal: {len(ofertas)} ofertas")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    _log()

    p = argparse.ArgumentParser(
        prog="ofertas",
        description="Bot de ofertas para Telegram e WhatsApp com links de afiliado",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("painel", help="abre o painel de controle gráfico no navegador").set_defaults(fn=cmd_painel)
    sub.add_parser("check", help="mostra o que falta configurar").set_defaults(fn=cmd_check)
    sub.add_parser("run", help="roda o bot (conversor no privado + ciclos automáticos)").set_defaults(fn=cmd_run)
    sub.add_parser("ciclo", help="roda um único ciclo de busca e postagem").set_defaults(fn=cmd_ciclo)

    pc = sub.add_parser("converter", help="converte um link e mostra o resultado (não posta)")
    pc.add_argument("url")
    pc.set_defaults(fn=cmd_converter)

    pp = sub.add_parser("postar", help="converte um link e posta no(s) canal(is)")
    pp.add_argument("url")
    pp.add_argument("--destino", choices=["ambos", "telegram", "whatsapp"], default="ambos")
    pp.set_defaults(fn=cmd_postar)

    sub.add_parser("instalar-navegador", help="baixa o Chromium usado pelo Linkbuilder (fica em data/)").set_defaults(fn=cmd_instalar_navegador)
    sub.add_parser("ml-login", help="login único no Mercado Livre (salva a sessão)").set_defaults(fn=cmd_ml_login)
    sub.add_parser("ml-export", help="exporta a sessão ativa do ML para data/ml_state.json").set_defaults(fn=cmd_ml_export)

    pt = sub.add_parser("testar", help="testa uma fonte sem postar nada")
    pt.add_argument("fonte", choices=["ml", "shopee", "amazon", "aliexpress", "terabyte"])
    pt.set_defaults(fn=cmd_testar)

    args = p.parse_args()
    args.fn(args)
