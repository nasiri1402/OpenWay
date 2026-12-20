import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

import build


class MapTests(unittest.TestCase):
    def test_snapshot(self):
        features = build.read("points.geojson")["features"]
        points = {f["properties"]["number"]: f for f in features}
        self.assertEqual(sorted(points), list(range(1, 37)))
        self.assertEqual(len(features), len(points))
        self.assertEqual(len(build.read("districts.json")), 12)
        kinds = Counter(f["properties"]["kind"] for f in features)
        self.assertEqual(kinds, {"parking": 19, "gate": 17})
        # У одного двора могут быть и шлагбаум, и рамки у отдельных мест.
        self.assertEqual(points[8]["geometry"], points[22]["geometry"])
        self.assertNotEqual(points[8]["id"], points[22]["id"])
        photos = build.read("photos.json")
        self.assertEqual(len(photos[points[9]["id"]]["more"]), 2)
        images = [img for album in photos.values() for img in [album, *album["more"]]]
        self.assertEqual(len(images), 92)
        self.assertTrue(all(img["src"].startswith("https://") for img in images))

    def test_standalone(self):
        data = {
            k: build.read(k)
            for k in ("points.geojson", "photos.json", "districts.json")
        }
        data["points.geojson"]["features"][0]["properties"]["address"] = "</script><p>"
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            with patch.object(build, "read", side_effect=data.__getitem__):
                build.build(out)
            build.standalone(out)
            self.assertIn(
                "openway-monitor.js", (out / "index.html").read_text(encoding="utf-8")
            )
            html = (out / "OpenWay.html").read_text(encoding="utf-8")
            for link in (
                "<script src=",
                "assets/",
                "openway-live.geojson",
                "</script><p>",
                'rel="stylesheet"',
            ):
                self.assertNotIn(link, html, msg=f"Unexpected reference {link}")
            self.assertIn(r"\u003c/script>\u003cp>", html)
            self.assertIn("data:font/woff2;base64,", html)
