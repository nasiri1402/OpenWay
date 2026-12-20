"""Проверка координат по контурам NGIS. Права на участок проверяются отдельно."""

import hashlib
import json
import math
import os
import time
import zlib
from pathlib import Path

from shapely import from_wkb
from shapely.geometry import Point

CACHE = Path(os.getenv("OW_LAND", "/var/lib/openway-land/index"))
ZOOM = 15
SIZE = 2**ZOOM
EXTENT = 8192
LIFETIME = 7 * 86400
REASONS = {
    "hit": "Контур участка найден",
    "near": "У границы участка",
    "clear": "Контур в точке поиска не найден",
    "missing": "Нет данных NGIS",
    "stale": "Данные NGIS устарели",
    "error": "Ошибка чтения слоя NGIS",
}


def project(lon, lat):
    return (
        (lon + 180) / 360 * SIZE,
        (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * SIZE,
    )


def filename(x, y):
    return f"{ZOOM}-{x}-{y}.land"


def save(directory, x, y, collection, stamp):
    # Храним только геометрию. Идентификаторы участков для проверки попадания не нужны.
    body = zlib.compress(collection.wkb)
    info = [ZOOM, x, y, EXTENT, stamp, hashlib.sha256(body).hexdigest()]
    path = directory / filename(x, y)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(json.dumps(info).encode() + b"\n" + body)
    tmp.replace(path)


def read_shapes(x, y, now):
    path = CACHE / filename(x, y)
    head, body = path.read_bytes().split(b"\n", 1)
    z, tx, ty, extent, stamp, digest = json.loads(head)
    if (z, tx, ty, extent) != (ZOOM, x, y, EXTENT) or hashlib.sha256(
        body
    ).hexdigest() != digest:
        return None, "error", 0
    if not isinstance(stamp, int) or not 0 <= now - stamp <= LIFETIME:
        return None, "stale", 0
    shapes = from_wkb(zlib.decompress(body))
    if shapes.is_empty or shapes.geom_type != "GeometryCollection":
        return None, "error", 0
    return shapes, "", stamp


def check(lat, lon, now=None):
    now = time.time() if now is None else now
    try:
        a, b = project(lon, lat)
        # Буфер в шесть метров учитывает округление координат в сообщениях.
        margin = 6 * SIZE * EXTENT / (40075016.686 * math.cos(math.radians(lat)))
        radius = margin / EXTENT

        def axis(v):
            return sorted(
                range(int(v - radius), int(v + radius) + 1), key=lambda x: x != int(v)
            )

        oldest = int(now)
        near = False
        # Граница фрагмента карты не является границей участка.
        for x in axis(a):
            for y in axis(b):
                shapes, reason, stamp = read_shapes(x, y, now)
                if reason:
                    return reason, 0
                oldest = min(oldest, stamp)
                pos = Point((a - x) * EXTENT, (b - y) * EXTENT)
                if shapes.intersects(pos):
                    return "hit", stamp
                if shapes.distance(pos) <= margin:
                    near = True
        return ("near" if near else "clear"), oldest
    except FileNotFoundError:
        return "missing", 0
    except Exception:
        return "error", 0


def freshness():
    try:
        dates = []
        for path in CACHE.glob("*.land"):
            with path.open("rb") as f:
                dates.append(json.loads(f.readline(1024))[4])
        if not dates:
            return "Нет фрагментов NGIS. Публикация приостановлена."
        oldest = min(dates)
        age = time.time() - oldest
        stamp = time.strftime("%d.%m.%Y %H:%M", time.gmtime(oldest + 18000))
        msg = f"Фрагментов карты — {len(dates)}. Самая ранняя загрузка — {stamp} по Ташкенту."
        if age > 86400:
            msg += " Проверьте связь с NGIS. Фрагменты старше семи суток блокируют публикацию."
        return msg
    except Exception:
        return "Не удалось определить свежесть слоя NGIS. Проверьте журнал обновления."


def init(c):
    c.execute("""CREATE TABLE IF NOT EXISTS land_checks(
        cutoff INTEGER, name TEXT, mid INTEGER, result TEXT, layer_date INTEGER,
        checked INTEGER, PRIMARY KEY(cutoff,name,mid))""")


def review(c, end, row):
    result, stamp = check(row["lat"], row["lon"])
    c.execute(
        "INSERT OR REPLACE INTO land_checks VALUES(?,?,?,?,?,?)",
        (end, row["name"], row["mid"], result, stamp, int(time.time())),
    )
    return result, stamp


def report(c, end):
    lines = [
        "",
        "## Сверка с земельными участками NGIS",
        "Проверяется контур по координатам, права на землю не определяются.",
        freshness(),
    ]
    checks = c.execute(
        "SELECT * FROM land_checks WHERE cutoff=? ORDER BY result,name,mid", (end,)
    ).fetchall()
    for r in checks:
        stamp = (
            time.strftime("%Y-%m-%d", time.gmtime(r["layer_date"] + 18000))
            if r["layer_date"]
            else "—"
        )
        lines.append(
            f"- {REASONS[r['result']]} · слой {stamp} · https://t.me/{r['name']}/{r['mid']}"
        )
    if not checks:
        lines.append("Нет новых кандидатов для кадастровой сверки.")
    return "\n".join(lines) + "\n"
