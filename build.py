"""Build the jury demo using only the files in this repository."""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
OUT = ROOT / "dist"


def read(name):
    return json.loads((WEB / "data" / name).read_text(encoding="utf-8"))


def build():
    photos, points, districts = (
        read("photos.json"),
        read("points.geojson"),
        read("districts.json"),
    )
    ids = {f["id"] for f in points["features"]}
    assert len(points["features"]) == len(ids) == 36 and len(districts) == 12
    assert photos.keys() <= ids
    assert all(f["properties"]["district"] in districts for f in points["features"])
    shutil.copytree(WEB, OUT, dirs_exist_ok=True)
    script = ""
    for key, value in [
        ("photos", photos),
        ("collection", points),
        ("districts", districts),
    ]:
        script += "const " + key + "=" + json.dumps(value, ensure_ascii=False) + ";\n"
    (OUT / "data.js").write_text(script, encoding="utf-8")
    print("OpenWay · 36 карточек · 12 районов · dist/index.html")


if __name__ == "__main__":
    build()
