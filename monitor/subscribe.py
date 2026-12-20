"""One-shot subscription. Use only after manually verifying the inventory."""

import csv, asyncio, json, os, time
from pathlib import Path
from accounts import account
from telethon import types, errors, functions

data = Path("/var/lib/openway-monitor")
if os.getenv("OW_ENABLE_SUBSCRIPTIONS") != "yes":
    raise SystemExit("Subscriptions require explicit opt-in.")
rows = json.loads((Path(__file__).parent / "approved.json").read_text())
excluded = {}
assert len(rows) == len({x["name"] for x in rows}) == 34
assert {x["name"] for x in rows} == {
    x["username"] for x in csv.DictReader(open("telegram.csv", encoding="utf-8-sig"))
}
assert sum(r["kind"] == "channel" and r["name"] not in excluded for r in rows) == 33
results = {}


def save(r, state):
    name = r["name"]
    print(time.strftime("%H:%M:%S"), name, state, flush=True)
    results[name] = state
    temp = data / "joins.tmp"
    temp.write_text(json.dumps(results, indent=2))
    temp.replace(data / "joins.json")


async def main():
    clients = {}
    try:
        for n in range(1, 5):
            c = account(n)
            await c.connect()
            assert await c.is_user_authorized()
            clients[n] = c
        for r in sorted(rows, key=lambda r: (r["origin"] != "sources.md", r["name"])):
            name = r["name"]
            if name in excluded:
                save(r, excluded[name])
                continue
            if r["kind"] == "group" and name == "peshkom_talks":
                save(r, "public_read")
                continue
            c = clients[r["slot"]]
            try:
                ent = await c.get_entity("@" + name)
                if not (
                    r.get("valid")
                    and r["kind"] == "channel"
                    and isinstance(ent, types.Channel)
                    and ent.broadcast
                    and not (ent.fake or ent.scam or ent.restricted)
                    and ent.id == r["peer"]
                    and (ent.username or "").lower() == name
                ):
                    save(r, "identity_check")
                    continue
                if ent.left:
                    await c(functions.channels.JoinChannelRequest(ent))
                after = await c.get_entity(ent)
                save(r, "joined" if not after.left else "pending")
            except errors.FloodWaitError as ex:
                save(r, "wait_" + str(ex.seconds))
                await asyncio.sleep(ex.seconds + 2)
            except Exception as ex:
                save(r, type(ex).__name__)
            await asyncio.sleep(6)
    finally:
        for c in clients.values():
            await c.disconnect()


asyncio.run(main())
