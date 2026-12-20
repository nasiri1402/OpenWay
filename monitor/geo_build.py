"""Offline apartment index from an OSM extract. Do not index individual houses."""

from pathlib import Path
import json, sys, osmium, collections
from shapely.geometry import shape, Point
from shapely import prepare

areas = {k: shape(v) for k, v in json.load(open("districts.json")).items()}
for g in areas.values():
    prepare(g)


class Houses(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.out = []
        self.stats = collections.Counter()

    def way(self, w):
        if w.tags.get("building") != "apartments" or not w.is_closed():
            return
        if not w.nodes or not w.nodes[0].location.valid():
            return
        loc = w.nodes[0].location
        if not 69.05 < loc.lon < 69.51 or not 41.12 < loc.lat < 41.49:
            return
        num = w.tags.get("addr:housenumber", "")
        fields = list(
            dict.fromkeys(
                w.tags.get(k)
                for k in (
                    "addr:street",
                    "addr:street:ru",
                    "addr:street:uz",
                    "addr:place",
                    "addr:quarter",
                )
                if w.tags.get(k)
            )
        )
        self.stats["flats"] += 1
        if not num:
            return
        self.stats["number"] += 1
        pts = [(x.lon, x.lat) for x in w.nodes if x.location.valid()][:-1]
        if not pts:
            return
        lon, lat = [round(sum(ll) / len(ll), 6) for ll in zip(*pts)]
        ds = [k for k, g in areas.items() if g.covers(Point(lon, lat))]
        if len(ds) != 1:
            return
        self.out.append([ds[0], num, fields, lat, lon, w.id])


h = Houses()
h.apply_file(sys.argv[1], locations=True, idx="flex_mem")
print(h.stats, len(h.out), sum(bool(x[2]) for x in h.out))
Path("houses.json").write_text(
    json.dumps(h.out, ensure_ascii=False, separators=(",", ":"))
)
