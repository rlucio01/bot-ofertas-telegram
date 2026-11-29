from . import aliexpress, amazon, mercadolivre, shopee, terabyte


def detectar_fonte(url: str):
    """Retorna o módulo da plataforma dona da URL, ou None."""
    for mod in (amazon, shopee, mercadolivre, aliexpress, terabyte):
        if mod.e_link(url):
            return mod
    return None
