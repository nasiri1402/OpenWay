import json
import math
import os
import re
from datetime import datetime
from pathlib import Path

import land
from core import BASE, START, TARGETS, TZ, atomic, nearby, ts
from locate import NAMES, district

DIRECTORY = Path(os.getenv("OW_EXPORT", "/var/lib/openway-delivery"))


def sync(c, end):
    land.init(c)
    rows = c.execute(
        """SELECT p.*,s.tag,s.addr,s.way,src.health,src.checked,src.member
        FROM posts p LEFT JOIN signals s USING(name,mid)
        JOIN sources src USING(name)
        JOIN review v ON p.name=v.name AND p.bundle=v.bundle
        WHERE p.kind!='' AND p.published>=? AND p.published<? AND v.state='pending'
        ORDER BY p.published,p.mid""",
        (max(int(START.timestamp()), end - 86400 * 7), end),
    ).fetchall()
    added = 0
    # После снятия точки её номер не должен перейти к другому адресу.
    number = max(
        [int(b["map_number"] or 0) for b in BASE]
        + [c.execute("select coalesce(max(num),0) from published").fetchone()[0]]
    )
    for r in rows:
        u = r["name"]
        bundle = r["bundle"]
        mid = r["mid"]
        if (
            c.execute(
                "select state from review where name=? and bundle=?", (u, bundle)
            ).fetchone()[0]
            != "pending"
        ):
            continue
        if u not in TARGETS or TARGETS[u]["kind"] != "channel":
            continue
        if r["health"] != "ok" or not r["member"] or ts() - r["checked"] > 660:
            continue
        if r["tag"] not in ("building", "coordinates", "geotag") or r["kind"] not in (
            "шлагбаум",
            "парковка",
        ):
            continue
        if (
            r["known"]
            or r["action"] != "проверить"
            or r["snippet"].startswith("[Текст на изображении]")
        ):
            continue
        if not any(
            x["media"] in ("photo", "video")
            for x in c.execute(
                "select media from posts where name=? and bundle=?", (u, bundle)
            )
        ):
            continue
        if not re.fullmatch("[a-z0-9_]{4,32}", u) or int(mid) <= 0:
            continue
        if c.execute(
            "select 1 from posts where name=? and bundle=? and (known!='' or (kind!='' and (kind!=? or action!='проверить')))",
            (u, bundle, r["kind"]),
        ).fetchone():
            continue
        lat, lon = r["lat"], r["lon"]
        code = district(lat, lon)
        if not code or nearby(lat, lon):
            continue
        if (
            r["digest"]
            and c.execute(
                "select 1 from posts where digest=? and published<? and (bundle!=? or name!=?)",
                (r["digest"], r["published"], bundle, u),
            ).fetchone()
        ):
            continue
        prior = [json.loads(x[0]) for x in c.execute("select feature from published")]
        if any(
            math.hypot(
                (f["geometry"]["coordinates"][0] - lon) * 83750,
                (f["geometry"]["coordinates"][1] - lat) * 111160,
            )
            < 60
            for f in prior
        ):
            continue
        gate = r["kind"] == "шлагбаум"
        building = r["tag"] == "building"
        if building and (not r["way"] or not r["addr"]):
            continue
        verdict, layer_date = land.review(c, end, r)
        if verdict != "clear":
            continue
        snapshot = datetime.fromtimestamp(layer_date, TZ).strftime("%d.%m.%Y")
        number += 1
        key = f"OW-L-{number:04}"
        props = dict(
            id=key,
            number=number,
            district=code,
            district_name=NAMES[code],
            address=r["addr"]
            if building
            else ("Шлагбаум" if gate else "Парковочное ограждение")
            + " · "
            + NAMES[code]
            + " район",
            category="P3" if gate else "P1",
            kind="gate" if gate else "parking",
            status="unresolved",
            device_type="Шлагбаум" if gate else "Парковочное ограждение",
            source_url=f"https://t.me/{u}/{mid}",
            source_date=datetime.fromtimestamp(r["published"], TZ).date().isoformat(),
            observation="В открытом канале сообщили "
            + (
                "о шлагбауме на проезде."
                if gate
                else "об ограничителе парковочного места."
            )
            + f" По данным NGIS на {snapshot} контур участка в точке поиска не найден. Права на землю не проверены.",
            alternative="Метка относится к "
            + ("дому из сообщения." if building else "ориентиру из сообщения.")
            + " Наличие конструкции и разрешение на установку требуют проверки.",
            location_note=(
                "Центр дома по OpenStreetMap. Точное место конструкции неизвестно."
                if building
                else "Округлённые координаты из публикации. Положение конструкции требует проверки."
            ),
            location_source=(
                "https://www.openstreetmap.org/way/" + str(int(r["way"]))
                if building
                else ""
            ),
            precision="address" if building else "approximate",
            decision="needs_review",
            priority=False,
            land_status="unverified",
            ngis_result="no_contour",
            ngis_layer_date=datetime.fromtimestamp(layer_date, TZ).date().isoformat(),
            pano_url="",
            pano_year="",
            checked_at=datetime.fromtimestamp(end, TZ).date().isoformat(),
        )
        f = dict(
            id=key,
            type="Feature",
            geometry=dict(type="Point", coordinates=[round(lon, 4), round(lat, 4)]),
            properties=props,
        )
        c.execute(
            "insert into published(num,name,mid,bundle,stamp,feature) values(?,?,?,?,?,?)",
            (number, u, mid, bundle, end, json.dumps(f, ensure_ascii=False)),
        )
        c.execute(
            "update review set state='published' where name=? and bundle=?", (u, bundle)
        )
        added += 1
    return added


def export(c):
    features = [
        json.loads(r[0])
        for r in c.execute("select feature from published where active=1 order by num")
    ]
    output = (
        json.dumps(
            dict(type="FeatureCollection", features=features),
            ensure_ascii=False,
            separators=(",", ":"),
        )
        + "\n"
    )
    dest = DIRECTORY / "new.geojson"
    if not dest.exists() or dest.read_text() != output:
        atomic(dest, output, 0o640)


def publish(c, end):
    c.execute("BEGIN IMMEDIATE")
    try:
        added = sync(c, end)
        c.commit()
    except Exception:
        c.rollback()
        raise
    export(c)
    return added
