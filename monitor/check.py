import asyncio
import csv
import json
from pathlib import Path

from accounts import account
from telethon import errors, types

data = Path("/var/lib/openway-monitor")


async def run():
    rows = list(csv.DictReader(open("telegram.csv", encoding="utf-8-sig")))
    own = {}
    for n in range(1, 5):
        c = account(n)
        try:
            await c.connect()
            async for d in c.iter_dialogs():
                e = d.entity
                if (
                    isinstance(e, types.Channel)
                    and e.username
                    and any(r["username"] == e.username.lower() for r in rows)
                ):
                    own.setdefault(e.username.lower(), n)
        except Exception as e:
            print("inventory", n, type(e).__name__)
        finally:
            await c.disconnect()
    print("already joined", len(own))
    out = []
    for n in range(1, 5):
        c = account(n)
        try:
            await c.connect()
            for i, r in enumerate(rows):
                u = r["username"]
                if own.get(u, 1 + i % 4) != n:
                    continue
                rec = dict(name=u, slot=n, origin=r["origin"])
                try:
                    ent = await c.get_entity("@" + u)
                    if isinstance(ent, types.Channel):
                        rec.update(
                            peer=ent.id,
                            title=ent.title,
                            kind="channel" if ent.broadcast else "group",
                            joined=not ent.left,
                            valid=not (ent.scam or ent.fake or ent.restricted)
                            and (ent.username or "").lower() == u,
                        )
                    else:
                        rec["kind"] = "other"
                except errors.FloodWaitError as e:
                    rec["kind"] = "wait"
                    print("wait", n, e.seconds)
                    await asyncio.sleep(e.seconds + 1)
                except Exception as e:
                    rec["kind"] = type(e).__name__
                out.append(rec)
                print(
                    n,
                    u,
                    rec["kind"],
                    rec.get("title", "")[:65],
                    rec.get("joined", ""),
                    rec.get("valid", ""),
                    flush=True,
                )
                (data / "inventory.json").write_text(
                    json.dumps(out, ensure_ascii=False, indent=1)
                )
                await asyncio.sleep(1.4)
        finally:
            await c.disconnect()


asyncio.run(run())
