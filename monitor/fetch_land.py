"""Загрузка фрагментов слоя NGIS в пределах районов Ташкента."""

import json
import math
import urllib.error
import urllib.request

from land import SIZE, ZOOM, project
from shapely.geometry import box, shape
from shapely.ops import unary_union

BASE = "https://open.ngis.uz/api/geo/vector/tiles/land"


def cells(path):
    areas = json.loads(path.read_text())
    city = unary_union([shape(d.get("geometry", d)).buffer(0) for d in areas.values()])
    west, south, east, north = city.bounds
    if not (69 < west < east < 70 and 41 < south < north < 42):
        raise ValueError("Expected Tashkent district boundaries")
    x0, y0 = project(west, north)
    x1, y1 = project(east, south)

    def lat(y):
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / SIZE))))

    for x in range(int(x0), int(x1) + 1):
        for y in range(int(y0), int(y1) + 1):
            if city.intersects(
                box(
                    x * 360 / SIZE - 180, lat(y + 1), (x + 1) * 360 / SIZE - 180, lat(y)
                )
            ):
                yield x, y


def fetch(x, y, cache):
    path = cache / f"{x}-{y}.pbf"
    req = urllib.request.Request(
        f"{BASE}/{ZOOM}/{x}/{y}.pbf",
        headers={"User-Agent": "OpenWay/1.0 (Tashkent map)"},
    )
    with urllib.request.urlopen(req, timeout=9) as r:
        if r.status != 200 or r.url != req.full_url:
            raise ValueError("unexpected response")
        raw = r.read(4_000_001)
        if not raw or len(raw) > 4_000_000 or b"arcgis.land_plots" not in raw[:100]:
            raise ValueError("missing land layer")
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)
    return len(raw)
