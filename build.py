import argparse
import base64
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
OUT = ROOT / "dist"
MEDIA_TYPES = {".woff2": "font/woff2", ".svg": "image/svg+xml", ".png": "image/png"}


def read(name):
    return json.loads((WEB / "data" / name).read_text(encoding="utf-8"))


def build(out=OUT):
    photos = read("photos.json")
    points = read("points.geojson")
    districts = read("districts.json")
    features = points["features"]
    ids = {f["id"] for f in features}
    if len(ids) != len(features):
        raise ValueError("Повторяется идентификатор точки")
    if photos.keys() - ids:
        raise ValueError("Есть фотографии без карточки")
    if any(f["properties"]["district"] not in districts for f in features):
        raise ValueError("Указан неизвестный район")

    shutil.copytree(WEB, out, dirs_exist_ok=True)
    data = {"photos": photos, "collection": points, "districts": districts}
    with (out / "data.js").open("w", encoding="utf-8") as script:
        for key, value in data.items():
            # Текст из карточки не должен закрыть тег script в скачанной карте.
            payload = json.dumps(value, ensure_ascii=False).replace("<", r"\u003c")
            script.write(f"const {key} = {payload};\n")
    print(f"OpenWay · {len(features)} карточек · {len(districts)} районов")


def standalone(out=OUT):
    def style(match):
        css = (out / match[1]).read_text(encoding="utf-8")
        return f"<style>\n{css}\n</style>"

    def script(match):
        # В файле с диска нет сервера, который отдаёт ежедневные обновления.
        if match[1] == "openway-monitor.js":
            return ""
        js = (out / match[1]).read_text(encoding="utf-8")
        js = re.sub(r"</script", lambda m: r"<\/" + m[0][2:], js, flags=re.I)
        return f"<script>\n{js}\n</script>"

    html = (out / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'<link rel="stylesheet" href="([^"]+)"\s*/?>', style, html)
    html = re.sub(r'<script src="([^"]+)"[^>]*>\s*</script>', script, html)
    for asset in sorted((out / "assets").iterdir()):
        path = f"assets/{asset.name}"
        if path in html:
            encoded = base64.b64encode(asset.read_bytes()).decode("ascii")
            html = html.replace(
                path, f"data:{MEDIA_TYPES[asset.suffix]};base64,{encoded}"
            )
    (out / "OpenWay.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Сборка карты OpenWay")
    parser.add_argument(
        "--standalone", action="store_true", help="Собрать также dist/OpenWay.html"
    )
    args = parser.parse_args()
    build()
    if args.standalone:
        standalone()
