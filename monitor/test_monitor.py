import json
import os
from datetime import datetime as RealTime
from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import GeometryCollection, box
from telethon.tl.types import PeerChannel

# При импорте core выбирает пути к базе и журналу. Сразу направляем их во временную папку.
sandbox = TemporaryDirectory()
os.environ["OW_LAND"] = os.environ["OW_DATA"] = os.environ["OW_EXPORT"] = sandbox.name

import core
import daily
import land
import listen
import locate
import publish
from core import TZ, classify, datetime, db
from ocr import work

locate.HOUSES = Path(sandbox.name) / "houses.json"
locate.HOUSES.write_text(
    json.dumps(
        [
            ["01", "35", ["Yunusobod 13 mavzesi"], 41.371973, 69.299821, 100772773],
            ["08", "7", ["Chilonzor 19 mavzesi"], 41.267808, 69.183639, 110905041],
        ]
    )
)

assert all(
    not classify(x)[0]
    for x in [
        "Дом с парковкой",
        "В рамках проекта посадили деревья во дворе",
        "Открылась стоянка у ТЦ",
        "Оплата парковки в приложении",
    ]
)
assert classify("Шлагбаум снова поставили, скорая не может въехать")[:3] == (
    "шлагбаум",
    "повторная установка?",
    1,
)
assert classify("Шлагбаум не убрали")[1] == "проверить"
assert classify("Shlagbaum olib tashlandi")[1] == "возможный демонтаж"
assert classify("Mahallada yo‘lni zanjir bilan to‘sib qo‘yishdi")[0] == "преграда"
assert classify("Поднятая треугольная рамка на асфальте")[0] == "парковка"
assert classify("Опущена стрела перед домом")[0] == "шлагбаум"
assert core.position("https://maps/?ll=69.12345%2C41.23456") == (41.23456, 69.12345)
assert "OW-01-001" in core.nearby(41.37327, 69.27844)
nextday = core.START + timedelta(hours=8)
assert daily.period(nextday) == (core.START, nextday)
assert daily.period(nextday + timedelta(minutes=8)) == (core.START, nextday)
assert daily.period(nextday - timedelta(seconds=1))[1] < core.START
assert daily.period(nextday + timedelta(days=1)) == (
    nextday,
    nextday + timedelta(days=1),
)
now = datetime.now(TZ)
begin = now - timedelta(minutes=10)
listen.START_TS = int(begin.timestamp())
c = db()
u = "myunusabad"
v = "police_uz"


def push(name, i, text="", album=None, peer=None, change=None):
    m = SimpleNamespace(
        peer_id=PeerChannel(peer or core.TARGETS[name]["peer"]),
        id=i,
        action=None,
        date=now - timedelta(minutes=3),
        edit_date=change,
        message=text,
        media=None,
        geo=None,
        entities=[],
        grouped_id=album,
        video=None,
    )
    listen.remember(c, name, m)


msg = "Во дворе поставили шлагбаум и скорая не может проехать в жилой квартал."
push(u, 1, msg, 8)
push(u, 1, msg, 8)
push(u, 2, "", 8)
push(v, 3, msg)
push(u, 4, "", peer=999)
assert c.execute("select count(*) from posts").fetchone()[0] == 3
s = daily.summary(c, begin, now, True, now)
assert (
    "Кандидатов на проверку — 1." in s
    and "Повторных текстов — 1." in s
    and "альбомов — 2." in s
)
assert "Элементов в альбоме — 2" in s and "https://t.me/myunusabad/1" in s
push(u, 1, "Шлагбаум убрали", 8, change=now)
assert (
    c.execute("select action from posts where name=? and mid=1", (u,)).fetchone()[0]
    == "возможный демонтаж"
)
assert c.execute("select count(*) from review").fetchone()[0] == 2
push(u, 5, "")
if (
    Path("/usr/bin/tesseract").exists()
    and Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists()
):
    buf = BytesIO()
    im = Image.new("RGB", (950, 100), "white")
    font = ImageFont.truetype("DejaVuSans.ttf", 50)
    ImageDraw.Draw(im).text(
        (20, 12), "Шлагбаум закрыл въезд во двор", fill="black", font=font
    )
    im.save(buf, "JPEG", quality=93)
    c.execute("insert into queue values(?,?,?,?)", (u, 5, core.ts(), buf.getvalue()))
    assert work(c) and not work(c)
    assert c.execute("select kind from posts where mid=5").fetchone()[0] == "шлагбаум"
else:
    print("Skipped optional OCR integration test: install Tesseract and DejaVu Sans")
assert c.execute("pragma quick_check").fetchone()[0] == "ok"
print(
    "OK: reporting window, privacy, edits, duplicates, albums, queue, triage, coordinates, language checks"
)


def set_tile(lat, lon, inside=False, age=1):
    a, b = land.project(lon, lat)
    x, y = int(a), int(b)
    px, py = (a - x) * land.EXTENT, (b - y) * land.EXTENT
    poly = box(px - 20, py - 20, px + 20, py + 20) if inside else box(5, 5, 50, 50)
    land.save(land.CACHE, x, y, GeometryCollection([poly]), core.ts() - age)
    return land.CACHE / land.filename(x, y)


assert locate.address("Юнусабад, 13-й квартал, дом 35")[3] == 100772773
assert not locate.address("Юнусабад, 13-й квартал, дома 35 и 47")
assert not locate.address("Чиланзар, дом 7")
assert locate.district(41.37327, 69.27844) == "01"
assert not locate.district(41.00001, 69.20003)
assert (
    locate.eligibility(
        u,
        "Во дворе шлагбаум, координаты 41.31001, 69.24527",
        "",
        None,
        "шлагбаум",
        "проверить",
    )[2]
    == "coordinates"
)
assert (
    locate.eligibility(
        u,
        "Во дворе шлагбаум, координаты 41.31001, 69.24527",
        "",
        None,
        "шлагбаум",
        "проверить",
        True,
    )[2]
    == "manual_source"
)
c.execute("update sources set member=1,health='ok',checked=?", (core.ts(),))
publish.START = now - timedelta(hours=1)
publish.publish(c, core.ts())
assert json.loads((Path(sandbox.name) / "new.geojson").read_text())["features"] == []
for i, caption in [
    (20, "Во дворе поставили шлагбаум, координаты 41.31001, 69.24527"),
    (21, "На въезде шлагбаум, координаты 41.31002, 69.24527"),
    (22, "Во дворе поставили шлагбаум, координаты 41.37327, 69.27844"),
    (23, "Во дворе поставили шлагбаум, Чиланзар, дом 7"),
    (24, "Шлагбаум во дворе убрали. Координаты 41.36752, 69.26241"),
    (25, "Шлагбаум во дворе. Координаты 41.15001, 69.10111"),
]:
    push(u, i, caption)
    c.execute("update posts set media='photo' where mid=?", (i,))
assert not core.nearby(41.31001, 69.24527)
a, b = 41.31001, 69.24527
assert land.check(a, b)[0] == "missing"
assert publish.publish(c, core.ts()) == 0
path = set_tile(a, b, True)
assert land.check(a, b)[0] == "hit"
assert publish.publish(c, core.ts()) == 0
path.write_bytes(b"bad")
assert land.check(a, b)[0] == "error"
assert publish.publish(c, core.ts()) == 0
set_tile(a, b, False, land.LIFETIME + 10)
assert land.check(a, b)[0] == "stale"
assert publish.publish(c, core.ts()) == 0
set_tile(a, b)
assert land.check(a, b)[0] == "clear", land.check(a, b)
assert publish.publish(c, core.ts()) == 1
assert publish.publish(c, core.ts()) == 0
out = json.loads((Path(sandbox.name) / "new.geojson").read_text())
assert len(out["features"]) == 1
f = out["features"][0]
assert (
    f["properties"]["number"] == 37
    and f["properties"]["kind"] == "gate"
    and f["properties"]["status"] == "unresolved"
)
assert f["properties"]["ngis_result"] == "no_contour"
assert f["properties"]["land_status"] == "unverified"
assert "Права на землю не проверены" in f["properties"]["observation"]
assert f["properties"]["source_url"] == "https://t.me/myunusabad/20"
assert "41.31001" not in json.dumps(out) and "поставили" not in json.dumps(
    out, ensure_ascii=False
)
push(u, 20, "Внесены исправления", change=now)
publish.publish(c, core.ts())
assert not json.loads((Path(sandbox.name) / "new.geojson").read_text())["features"]
print(
    "OK: public feed, location, address, no false pins, source edits, private/public separation"
)
# Первая сводка охватывает восемь часов. Следующая уже охватывает полные сутки.


class Morning(RealTime):
    @classmethod
    def now(cls, tz=None):
        return nextday


daily.datetime = Morning
publish.START = core.START
listen.START_TS = int(core.START.timestamp())
c.execute("delete from posts")
c.execute("delete from signals")
c.execute("delete from published")
c.execute("delete from review")
payload = Path(sandbox.name) / "new.geojson"
outlog = Path(sandbox.name) / "reports" / ("2026-12-21.md")
before = payload.stat().st_mtime_ns
daily.main()
assert payload.stat().st_mtime_ns == before and outlog.is_file()
assert "21.12.2026 00:00 до 21.12.2026 08:00" in outlog.read_text()
assert "Новых точек опубликовано — 0" in outlog.read_text()
now = nextday - timedelta(hours=1)
push(u, 55, "В нашем дворе установили шлагбаум. Чиланзар-19, дом 7")
c.execute("update posts set media='video' where mid=55")
assert c.execute("select tag from signals").fetchone()[0] == "building"
daily.main()
assert "Новых точек опубликовано — 0" in outlog.read_text()
assert "Нет данных NGIS" in outlog.read_text()
lat, lon = c.execute("SELECT lat,lon FROM posts WHERE mid=55").fetchone()
set_tile(lat, lon)
daily.main()
assert "Контур в точке поиска не найден" in outlog.read_text()
assert "Новых точек опубликовано — 1" in outlog.read_text()
assert json.loads(payload.read_text())["features"][0]["properties"][
    "location_source"
].endswith("110905041")
assert len(json.loads(payload.read_text())["features"]) == 1
print(
    "OK: first 8h scan, private log, zero updates on empty runs, unique house autolocated and published"
)
