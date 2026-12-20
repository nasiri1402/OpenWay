import asyncio
import logging
import os
import re
import sqlite3
from pathlib import Path

from telethon import TelegramClient
from telethon.crypto import AuthKey
from telethon.sessions import MemorySession

logging.getLogger("telethon").setLevel(logging.CRITICAL)
root = Path(os.environ.get("OW_CREDENTIAL_DIR", "/etc/openway"))


def account(n, events=False):
    stem = f"account-{n}"
    conf = dict(
        re.findall(
            r"^(TELEGRAM_API_ID|TELEGRAM_API_HASH)=(.+)$",
            (root / ".env").read_text(),
            re.M,
        )
    )

    def param(k):
        return conf["TELEGRAM_API_" + k].strip().strip('"').strip("'")

    db = root / "data" / (stem + ".session")
    with sqlite3.connect("file:" + str(db) + "?mode=ro", uri=True) as conn:
        dc, addr, port, key = conn.execute(
            "SELECT dc_id,server_address,port,auth_key FROM sessions LIMIT 1"
        ).fetchone()
    # В рабочую сессию Telegram ничего не записываем.
    sess = MemorySession()
    sess.set_dc(dc, addr, port)
    sess.auth_key = AuthKey(key)
    return TelegramClient(
        sess,
        int(param("ID")),
        param("HASH"),
        receive_updates=events,
        connection_retries=2,
        request_retries=1,
        flood_sleep_threshold=0,
        timeout=10,
    )


async def probe(n):
    c = account(n)
    try:
        await c.connect()
        me = await c.get_me()
        print(
            "slot",
            n,
            "authorized",
            bool(me),
            "user",
            bool(me and not me.bot),
            "restricted",
            bool(me and me.restricted),
            flush=True,
        )
        return me.id if me else None
    except Exception as e:
        print(n, type(e).__name__, flush=True)
    finally:
        await c.disconnect()


async def check():
    ids = []
    for n in range(1, 5):
        ids.append(await probe(n))
    print("distinct", len(set(filter(None, ids))))


if __name__ == "__main__":
    asyncio.run(check())
