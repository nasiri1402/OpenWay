"""Receive approved public channel posts, reconcile history and public discussion."""

import asyncio, re, os, subprocess, random
from telethon import types, events, errors
from accounts import account
from locate import eligibility
from core import START, db, ts, KNOWN, DATA, TARGETS, position, classify, ROOT

START_TS = int(START.timestamp())
LOOKBACK = 3600 * 24 * 7


def log(*args):
    print(*args, flush=True)


def remember(conn, u, m):
    if (
        not m.date
        or m.action
        or not isinstance(m.peer_id, types.PeerChannel)
        or m.peer_id.channel_id != TARGETS[u]["peer"]
    ):
        return
    when = int(m.date.timestamp())
    change = int((m.edit_date or m.date).timestamp())
    if when < max(START_TS, ts() - LOOKBACK):
        return
    old = conn.execute(
        "select changed,ocr,media from posts where name=? and mid=?", (u, m.id)
    ).fetchone()
    revisit = bool(old and change == old["changed"] and old["ocr"] == "recheck")
    if old and change <= old["changed"] and not revisit:
        return
    raw = m.message or ""
    urls = " ".join(str(getattr(x, "url", "")) for x in m.entities or [])
    lat, lon = position(raw + " " + urls, m.geo)
    known = KNOWN.get((u, m.id), "")
    for handle, num in re.findall(r"t\.me/(?:s/)?(\w+)/(\d+)", raw + " " + urls):
        known = known or KNOWN.get((handle.lower(), int(num)), "")
    media = (
        "photo"
        if isinstance(m.media, types.MessageMediaPhoto)
        else "video"
        if m.video
        else ""
    )
    kind, act, urg, txt, digest = classify(raw)
    lat, lon, tag, addr, way = eligibility(
        u,
        raw,
        urls,
        m.geo,
        kind,
        act,
        bool(getattr(m, "fwd_from", None) or getattr(m, "noforwards", False)),
    )
    ocr = "new" if media and u != "peshkom_talks" else ""
    if old and old["media"] == media and old["ocr"] in ("queued", "done") and kind:
        ocr = old["ocr"]
    bundle = "a" + str(m.grouped_id) if m.grouped_id else "p" + str(m.id)
    conn.execute(
        """INSERT INTO posts VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(name,mid) DO UPDATE SET changed=excluded.changed,digest=excluded.digest,
            kind=excluded.kind,action=excluded.action,urgent=excluded.urgent,snippet=excluded.snippet,lat=excluded.lat,
            lon=excluded.lon,known=excluded.known,media=excluded.media,ocr=excluded.ocr
            WHERE excluded.changed>posts.changed OR posts.ocr='recheck'""",
        (
            u,
            m.id,
            bundle,
            when,
            change,
            ts(),
            digest,
            kind,
            act,
            urg,
            txt,
            lat,
            lon,
            known,
            media,
            ocr,
        ),
    )
    if kind:
        conn.execute(
            "INSERT OR REPLACE INTO signals VALUES(?,?,?,?,?)",
            (u, m.id, tag, addr, way),
        )
        log("candidate", u, m.id, kind, tag)
    else:
        conn.execute("delete from signals where name=? and mid=?", (u, m.id))
    if old:
        conn.execute("update published set active=0 where name=? and mid=?", (u, m.id))


async def reconcile(client, conn, u, entity):
    cur = conn.execute("select cursor from sources where name=?", (u,)).fetchone()[0]
    if conn.execute(
        "SELECT 1 FROM posts WHERE name=? and ocr='recheck' LIMIT 1", (u,)
    ).fetchone():
        cur = 0
    high = cur
    latest = 0
    # The cursor is advanced only after the complete batch. Overlap catches edits and short interruptions.
    lower = max(START_TS, ts() - LOOKBACK)
    async for m in client.iter_messages(entity, limit=None, min_id=max(0, cur - 25)):
        high = max(m.id, high)
        if not m.date:
            continue
        dt = int(m.date.timestamp())
        latest = max(latest, dt)
        if dt < lower:
            break
        remember(conn, u, m)
    conn.execute(
        "UPDATE posts SET ocr='unavailable' WHERE name=? AND ocr='recheck'", (u,)
    )
    conn.execute(
        "update sources set cursor=max(cursor,?),checked=?,health='ok',member=?,latest=max(latest,?) where name=?",
        (high, ts(), int(not entity.left), latest, u),
    )


async def media_queue(client, conn, peers):
    # One thumbnail per item. No private attachments, no full videos or bulk gallery storage.
    if not peers or conn.execute("select count(*) from queue").fetchone()[0] >= 120:
        return
    names = tuple(peers)
    rows = conn.execute(
        "select * from posts where ocr='new' and name in ("
        + ",".join("?" * len(names))
        + ") order by urgent desc,kind!='' desc,published desc limit 12",
        names,
    ).fetchall()
    for r in rows:
        u = r["name"]
        mid = r["mid"]
        status = "unavailable"
        try:
            m = await client.get_messages(peers[u], ids=mid)
            if (
                m
                and (m.photo or m.video)
                and not m.noforwards
                and not peers[u].noforwards
            ):
                ix = -1 if r["media"] == "video" else -2
                buf = await client.download_media(m, file=bytes, thumb=ix)
                if buf and len(buf) <= 1800000:
                    conn.execute(
                        "INSERT OR REPLACE INTO queue VALUES(?,?,?,?)",
                        (u, mid, ts(), buf),
                    )
                    status = "queued"
        except errors.FloodWaitError:
            raise
        except Exception as e:
            status = "error"
            log("media", u, mid, type(e).__name__)
        conn.execute(
            "update posts set ocr=? where name=? and mid=? and ocr='new'",
            (status, u, mid),
        )
        await asyncio.sleep(0.5)


async def run_session(n):
    c = account(n, events=True)
    conn = db()
    names = {r["peer"]: u for u, r in TARGETS.items() if r["slot"] == n}
    peers = {}
    refresh = {}
    clock = {}

    async def save(event):
        m = event.message
        if not isinstance(m.peer_id, types.PeerChannel):
            return
        u = names.get(m.peer_id.channel_id)
        if u in peers:
            remember(conn, u, m)

    async def delete(event):
        u = names.get(getattr(event.original_update, "channel_id", None))
        if u not in peers:
            return
        for mid in event.deleted_ids:
            conn.execute(
                "update published set active=0 where name=? and mid=?", (u, mid)
            )
            conn.execute("delete from posts where name=? and mid=?", (u, mid))
            conn.execute("delete from queue where name=? and mid=?", (u, mid))

    c.add_event_handler(save, events.NewMessage(incoming=True))
    c.add_event_handler(save, events.MessageEdited(incoming=True))
    c.add_event_handler(delete, events.MessageDeleted())
    try:
        await c.connect()
        me = await c.get_me()
        if not me or me.bot:
            raise RuntimeError("login unavailable")
        while c.is_connected():
            for pid, u in names.items():
                if clock.get(u, 0) > ts():
                    continue
                try:
                    if refresh.get(u, 0) <= ts():
                        ent = await asyncio.wait_for(c.get_entity("@" + u), 35)
                        if not (
                            isinstance(ent, types.Channel)
                            and ent.id == pid
                            and (ent.username or "").lower() == u
                            and not (ent.scam or ent.fake or ent.restricted)
                            and bool(ent.broadcast) == (TARGETS[u]["kind"] == "channel")
                        ):
                            peers.pop(u, None)
                            raise ValueError("identity change")
                        peers[u] = ent
                        refresh[u] = ts() + 3600 * 6
                    await asyncio.wait_for(reconcile(c, conn, u, peers[u]), 150)
                    clock[u] = (
                        ts()
                        + (125 if u == "peshkom_talks" else 250)
                        + random.randint(0, 16)
                    )
                    await asyncio.sleep(0.75)
                except errors.FloodWaitError:
                    raise
                except Exception as e:
                    conn.execute(
                        "update sources set health=? where name=?",
                        (type(e).__name__, u),
                    )
                    log("sync", u, type(e).__name__)
                    clock[u] = ts() + 240
                    peers.pop(u, None)
                    refresh.pop(u, None)
            await asyncio.wait_for(media_queue(c, conn, peers), 160)
            await asyncio.sleep(8)
    finally:
        await c.disconnect()
        conn.close()


async def supervise(n):
    while True:
        try:
            await run_session(n)
        except errors.FloodWaitError as e:
            log(n, "telegram pause", e.seconds)
            await asyncio.sleep(e.seconds + 5)
        except Exception as e:
            log("slot", n, type(e).__name__)
        await asyncio.sleep(45)


async def main():
    c = db()
    c.close()
    await asyncio.gather(*(supervise(n) for n in range(1, 5)))


if __name__ == "__main__":
    if not (ROOT / "approved.json").is_file():
        raise SystemExit("Review public peer IDs before starting the listener.")
    asyncio.run(main())
