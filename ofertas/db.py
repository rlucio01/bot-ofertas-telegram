import datetime as dt
import sqlite3

from .config import DATA_DIR
from .models import Oferta

_DB = DATA_DIR / "ofertas.db"


def _conn() -> sqlite3.Connection:
    c = sqlite3.connect(_DB)
    c.execute(
        "CREATE TABLE IF NOT EXISTS postadas ("
        " uid TEXT PRIMARY KEY,"
        " plataforma TEXT,"
        " titulo TEXT,"
        " preco REAL,"
        " postada_em TEXT)"
    )
    c.execute(
        "CREATE TABLE IF NOT EXISTS postadas_whatsapp ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " uid TEXT,"
        " postada_em TEXT)"
    )
    return c


def ja_postada(uid: str, dentro_de_dias: int) -> bool:
    with _conn() as c:
        row = c.execute("SELECT postada_em FROM postadas WHERE uid = ?", (uid,)).fetchone()
    if not row:
        return False
    postada = dt.datetime.fromisoformat(row[0])
    return (dt.datetime.now() - postada) < dt.timedelta(days=dentro_de_dias)


def registrar(oferta: Oferta) -> None:
    with _conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO postadas (uid, plataforma, titulo, preco, postada_em)"
            " VALUES (?, ?, ?, ?, ?)",
            (oferta.uid, oferta.plataforma, oferta.titulo, oferta.preco,
             dt.datetime.now().isoformat(timespec="seconds")),
        )


def registrar_whatsapp(oferta: Oferta) -> None:
    with _conn() as c:
        c.execute(
            "INSERT INTO postadas_whatsapp (uid, postada_em) VALUES (?, ?)",
            (oferta.uid, dt.datetime.now().isoformat(timespec="seconds")),
        )


def total_postadas() -> int:
    with _conn() as c:
        return c.execute("SELECT COUNT(*) FROM postadas").fetchone()[0]


def postadas_whatsapp_hoje() -> int:
    """Posts feitos hoje no WhatsApp (para o teto diário anti-ban)."""
    hoje = dt.date.today().isoformat()
    with _conn() as c:
        return c.execute(
            "SELECT COUNT(*) FROM postadas_whatsapp WHERE substr(postada_em, 1, 10) = ?",
            (hoje,),
        ).fetchone()[0]


def ultimas(n: int = 10) -> list[tuple]:
    with _conn() as c:
        return c.execute(
            "SELECT plataforma, titulo, preco, postada_em FROM postadas "
            "ORDER BY postada_em DESC LIMIT ?",
            (n,),
        ).fetchall()
