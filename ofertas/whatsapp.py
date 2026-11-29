"""Cliente da ponte do WhatsApp (ponte/ponte.mjs, rodando em 127.0.0.1).

Suporta Canais (@newsletter) e Grupos (@g.us), por link de convite
(https://whatsapp.com/channel/... ou https://chat.whatsapp.com/...) ou JID direto.
"""
import atexit
import json
import logging
import os
import shutil
import subprocess
import time

import requests

from .config import BASE_DIR, DATA_DIR, config

log = logging.getLogger("ofertas.whatsapp")

ARQ_CANAL = DATA_DIR / "canal.json"
_ponte_proc: subprocess.Popen | None = None


class PonteErro(RuntimeError):
    pass


def _url(rota: str) -> str:
    return f"http://127.0.0.1:{config.ponte_porta}{rota}"


def _get(rota: str, timeout: int = 10) -> dict:
    try:
        r = requests.get(_url(rota), timeout=timeout)
    except requests.ConnectionError:
        raise PonteErro("A ponte do WhatsApp não está rodando (abra pelo painel)") from None
    corpo = r.json() if r.content else {}
    if r.status_code != 200:
        raise PonteErro(corpo.get("erro") or f"HTTP {r.status_code}")
    return corpo


def _post(rota: str, dados: dict, timeout: int = 90) -> dict:
    try:
        r = requests.post(_url(rota), json=dados, timeout=timeout)
    except requests.ConnectionError:
        raise PonteErro("A ponte do WhatsApp não está rodando (abra pelo painel)") from None
    corpo = r.json() if r.content else {}
    if r.status_code != 200:
        raise PonteErro(corpo.get("erro") or f"HTTP {r.status_code}")
    return corpo


def status() -> dict:
    try:
        return requests.get(_url("/status"), timeout=5).json()
    except requests.RequestException:
        return {"estado": "ponte_desligada", "conectado": False, "numero": None, "qr": None}


def conectado() -> bool:
    return bool(status().get("conectado"))


def configurado() -> bool:
    return bool(config.whatsapp_canal)


def grupos() -> list[dict]:
    """Lista os grupos em que o número conectado participa."""
    return _get("/grupos", timeout=20).get("grupos") or []


def garantir_ponte(aguardar_segundos: int = 10) -> bool:
    """Inicia ponte/ponte.mjs em background se ainda não estiver respondendo."""
    global _ponte_proc
    if status().get("estado") != "ponte_desligada":
        return True
    node = shutil.which("node")
    pasta = BASE_DIR / "ponte"
    if not node or not (pasta / "node_modules" / "baileys").exists():
        log.warning("Ponte WhatsApp indisponível (Node.js ou ponte/node_modules ausentes)")
        return False
    env = {
        **os.environ,
        "PONTE_PORTA": str(config.ponte_porta),
        "PONTE_AUTH": str(DATA_DIR / "whatsapp-auth"),
    }
    _ponte_proc = subprocess.Popen(
        [node, "ponte.mjs"],
        cwd=str(pasta),
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    atexit.register(_parar_ponte)
    limite = time.time() + aguardar_segundos
    while time.time() < limite:
        if status().get("estado") != "ponte_desligada":
            return True
        time.sleep(0.4)
    return status().get("estado") != "ponte_desligada"


def _parar_ponte() -> None:
    global _ponte_proc
    if _ponte_proc and _ponte_proc.poll() is None:
        _ponte_proc.terminate()
        try:
            _ponte_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _ponte_proc.kill()
    _ponte_proc = None


def _links_destino() -> list[str]:
    bruto = config.whatsapp_canal
    if not bruto:
        return []
    return [x.strip() for x in bruto.split(",") if x.strip()]


def _validar_papel(info: dict) -> None:
    tipo = info.get("tipo") or ("grupo" if str(info.get("jid", "")).endswith("@g.us") else "canal")
    papel = (info.get("papel") or "").upper()
    nome = info.get("nome") or info.get("jid") or ""
    if tipo == "canal":
        if papel and papel not in ("OWNER", "ADMIN"):
            raise PonteErro(
                f"O número conectado só SEGUE o canal “{nome}” — não pode postar. "
                "No canal: ⋮ > Informações do canal > Convidar administradores, e convide este número."
            )
    elif tipo == "grupo":
        if papel == "NON_MEMBER":
            raise PonteErro(f"O número conectado não participa do grupo “{nome}”.")
        if papel == "SUBSCRIBER":
            raise PonteErro(
                f"O grupo “{nome}” só permite mensagens de administradores e este número não é admin."
            )


def destinos(forcar: bool = False) -> list[dict]:
    """Lista [{tipo, jid, nome, link, seguidores, papel}] para os destinos em WHATSAPP_CANAL."""
    links = _links_destino()
    if not links:
        raise PonteErro("Configure o destino do WhatsApp (WHATSAPP_CANAL)")
    chave_cache = ",".join(links)
    if not forcar and ARQ_CANAL.exists():
        try:
            cache = json.loads(ARQ_CANAL.read_text(encoding="utf-8"))
            if cache.get("link") == chave_cache:
                itens = cache.get("destinos") or ([cache] if cache.get("jid") else [])
                if itens and all(i.get("jid") for i in itens):
                    return itens
        except ValueError:
            pass

    resolvidos: list[dict] = []
    for link in links:
        info = _post("/canal/resolver", {"link": link}, timeout=30)
        _validar_papel(info)
        resolvidos.append({
            "tipo": info.get("tipo") or ("grupo" if str(info["jid"]).endswith("@g.us") else "canal"),
            "link": link,
            "jid": info["jid"],
            "nome": info.get("nome") or "",
            "seguidores": info.get("seguidores"),
            "papel": (info.get("papel") or "").upper() or None,
        })

    primeiro = resolvidos[0]
    payload = {
        **primeiro,
        "link": chave_cache,
        "destinos": resolvidos,
    }
    ARQ_CANAL.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return resolvidos


def canal(forcar: bool = False) -> dict:
    """Retorna o resumo do destino principal (ou combinado, se houver múltiplos)."""
    lista = destinos(forcar=forcar)
    if len(lista) == 1:
        return lista[0]
    nomes = ", ".join(d["nome"] or d["jid"] for d in lista)
    return {
        "tipo": "multiplo",
        "link": ",".join(_links_destino()),
        "jid": lista[0]["jid"],
        "nome": f"{len(lista)} destinos ({nomes})",
        "seguidores": None,
        "papel": lista[0].get("papel"),
        "destinos": lista,
    }


def enviar(texto: str, imagem_url: str | None = None) -> dict:
    """Publica nos destinos configurados: foto + legenda (ou só texto, se a foto falhar)."""
    lista = destinos()
    ultimo = {}
    erros = []
    for d in lista:
        try:
            ultimo = _post("/enviar", {"jid": d["jid"], "texto": texto, "imagem_url": imagem_url})
        except Exception as e:
            erros.append(f"{d.get('nome') or d['jid']}: {e}")
    if erros and len(erros) == len(lista):
        raise PonteErro("; ".join(erros))
    if erros:
        log.warning("Alguns destinos do WhatsApp falharam: %s", "; ".join(erros))
    return ultimo


def sair() -> None:
    _post("/sair", {}, timeout=20)
    ARQ_CANAL.unlink(missing_ok=True)
