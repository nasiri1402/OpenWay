"""Обновление геометрии участков без доступа к базе сообщений."""

import argparse
import tempfile
import time
from pathlib import Path

import mapbox_vector_tile
from fetch_land import cells, fetch
from land import CACHE, EXTENT, filename, save
from shapely import make_valid
from shapely.geometry import GeometryCollection, shape


def convert(path, x, y, stamp):
    data = mapbox_vector_tile.decode(
        path.read_bytes(), default_options={"y_coord_down": True}
    )
    layer = data["arcgis.land_plots"]
    if layer["extent"] != EXTENT or not layer["features"]:
        raise ValueError("empty or unexpected tile")
    geometries = []
    for item in layer["features"]:
        geom = shape(item["geometry"])
        if geom.is_empty or geom.geom_type not in ("Polygon", "MultiPolygon"):
            raise ValueError("unexpected shape")
        geom = geom if geom.is_valid else make_valid(geom)
        if geom.is_empty or not geom.is_valid or geom.area <= 0:
            raise ValueError("invalid polygon")
        geometries.append(geom)
    save(CACHE, x, y, GeometryCollection(geometries), stamp)


def run(seed, districts):
    total = done = skipped = failed = offline = 0
    CACHE.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        for x, y in cells(districts):
            total += 1
            dest = CACHE / filename(x, y)
            if (
                not seed
                and dest.is_file()
                and time.time() - dest.stat().st_mtime < 12 * 3600
            ):
                skipped += 1
                continue
            try:
                if seed:
                    path = seed / f"{x}-{y}.pbf"
                else:
                    time.sleep(0.38)
                    fetch(x, y, Path(td))
                    path = Path(td) / f"{x}-{y}.pbf"
                offline = 0
                convert(path, x, y, int(path.stat().st_mtime))
                done += 1
            except Exception as exc:
                failed += 1
                print("NGIS", x, y, type(exc).__name__, str(exc)[:90], flush=True)
                if not seed and isinstance(exc, OSError):
                    offline += 1
                    if offline >= 3 or getattr(exc, "code", 0) in (401, 403, 429):
                        break
    print(
        f"NGIS considered={total} updated={done} fresh={skipped} failed={failed}",
        flush=True,
    )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=Path)
    p.add_argument(
        "--districts", type=Path, default=Path(__file__).with_name("districts.json")
    )
    args = p.parse_args()
    run(args.seed, args.districts)
