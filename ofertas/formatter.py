import re
from html import escape

from .models import Oferta

_PLATAFORMA = {
    "mercadolivre": "💛 Mercado Livre",
    "shopee": "🧡 Shopee",
    "amazon": "📦 Amazon",
    "aliexpress": "🛒 AliExpress",
    "terabyte": "🖥️ Terabyte",
}


def preco_br(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "\u00a0").replace(".", ",").replace("\u00a0", ".")


def montar_caption(o: Oferta) -> str:
    """Monta a legenda HTML para o Telegram (link vai no botão inline)."""
    linhas = [f"🔥 <b>{escape(o.titulo[:180])}</b>", ""]

    if o.preco and o.preco_original and o.preco_original > o.preco:
        linhas.append(f"❌ De: <s>{preco_br(o.preco_original)}</s>")
        selo = f"  🔻 <b>-{o.desconto}%</b>" if o.desconto else ""
        linhas.append(f"✅ Por: <b>{preco_br(o.preco)}</b>{selo}")
    elif o.preco:
        selo = f"  🔻 <b>-{o.desconto}%</b>" if o.desconto else ""
        linhas.append(f"✅ <b>{preco_br(o.preco)}</b>{selo}")

    if o.extra:
        linhas.append(escape(o.extra))

    linhas += ["", _PLATAFORMA.get(o.plataforma, o.plataforma)]
    return "\n".join(linhas)


def _limpo_wa(texto: str) -> str:
    """Remove caracteres de formatação do WhatsApp de dentro do título."""
    return re.sub(r"[*_~`]", "", texto or "").strip()


def montar_texto_whatsapp(o: Oferta) -> str:
    """Monta o post no formato do WhatsApp (*negrito*, ~riscado~, _itálico_; link no corpo)."""
    linhas = [f"🔥 *{_limpo_wa(o.titulo)[:180]}*", ""]

    selo = f"  🔻 *-{o.desconto}%*" if o.desconto else ""
    if o.preco and o.preco_original and o.preco_original > o.preco:
        linhas.append(f"❌ De: ~{preco_br(o.preco_original)}~")
        linhas.append(f"✅ Por: *{preco_br(o.preco)}*{selo}")
    elif o.preco:
        linhas.append(f"✅ *{preco_br(o.preco)}*{selo}")

    if o.extra:
        linhas.append(_limpo_wa(o.extra))

    linhas += [
        "",
        f"🛒 *Pegar oferta:* {o.url_afiliado}",
        "",
        f"_{_PLATAFORMA.get(o.plataforma, o.plataforma)}_",
    ]
    return "\n".join(linhas)
