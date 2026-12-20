"""Decide if the original public post can support an approximate pin."""

import re, json, csv
from functools import lru_cache
from collections import defaultdict
from core import ROOT, TARGETS, norm, position, gate, locks, barrier, parking
from shapely.geometry import shape, Point
from shapely import prepare

AREAS = {k: shape(v) for k, v in json.load(open(ROOT / "districts.json")).items()}
for g in AREAS.values():
    prepare(g)
NAMES = {
    r["district"]: r["name"]
    for r in csv.DictReader(open(ROOT / "districts.csv", encoding="utf-8-sig"))
}
HOUSES = ROOT / "houses.json"


def district(lat, lon):
    if not lat or not lon:
        return ""
    ids = [d for d, g in AREAS.items() if g.covers(Point(lon, lat))]
    return ids[0] if len(ids) == 1 else ""


def tokens(s):
    s = norm(s)
    aliases = {
        "yunusobod": r"юнус(?:а|о)бад(?:а|е|ский)?|юнусобод(?:да)?|yunusabad",
        "chilonzor": r"чиланзар(?:а|е|ский)?|чилонзор(?:да)?|chilanzar",
        "sirgali": r"сергели|сирғали|sergeli",
        "qoyliq": r"куйлюк(?:а|е)?|қўйлиқ|kuylyuk",
        "qoraqamish": r"каракамыш(?:а|е)?|қорақамиш|qorakamish",
        "qoratosh": r"карата[шс]|қоратош",
        "shota rustaveli": r"(?:шота )?руставели",
        "xadra": r"хадра|хадре|хадры",
        "aviasozlar": r"авиасозлар",
        "afrosiyob": r"афросиаб|афросиёб",
        "yalangoch": r"ялангач|яланғоч",
        "gulobod": r"гулобод|гулабад",
        "bobur": r"бабура|бабур|бобур",
    }
    for to, pat in aliases.items():
        s = re.sub(r"\b(?:" + pat + r")\b", to, s)
    s = re.sub(r"\b(\d+)\s*[- ]?(?:й|ый|го|ом|chi)\b", r"\1", s)
    s = re.sub(
        r"\b(\d+)\s+(?:квартал[ае]?|кв[.])\s+(yunusobod|chilonzor|sirgali)\b",
        r"\2 \1",
        s,
    )
    s = re.sub(
        r"\b(?:квартал[ае]?|массив[ае]?|мавзе(?:си)?|mavze(?:si)?|daxasi|dahasi|kvartal)\b",
        " ",
        s,
    )
    s = re.sub(
        r"\b(?:ко[чч]аси|kochasi|улица|проспект|ул|street|улице|улицы|shoh|shox|пр-т)\b",
        " ",
        s,
    )
    return " ".join(re.findall(r"[a-zа-яёғқўҳ0-9]+", s))


@lru_cache(maxsize=1)
def buildings():
    bynumber = defaultdict(list)
    for d, num, fields, lat, lon, way in json.loads((HOUSES).read_text()):
        for street in fields:
            key = tokens(street)
            if len(key) >= 5 and len(re.findall("[a-zа-я]", key)) >= 4:
                bynumber[norm(num)].append((key, d, num, street, lat, lon, way))
    return bynumber


def address(s):
    h = norm(s)
    if not (HOUSES).is_file():
        return
    nums = set(
        x or y
        for x, y in re.findall(
            r"(?:\bдом(?:а|у|ом)?\s*№?|\bд\.|№)\s*(\d{1,4}[a-zа-я]?(?:/\d+)?)\b|\b(\d{1,4}[a-zа-я]?)[ -]*uy\b",
            h,
        )
    )
    if len(nums) != 1 or re.search(r"(?:дом[а]?|№)\s*\d+\s*(?:и|[-–,])\s*\d+", h):
        return
    num = next(iter(nums))
    matches = {}
    for key, d, n, st, a, b, w in buildings().get(num, []):
        seq = " " + tokens(s) + " "
        if " " + key + " " not in seq:
            continue
        if not re.search(
            r"\b"
            + re.escape(key)
            + r"\b(?: [a-zа-яғқўҳ]+){0,4} "
            + re.escape(tokens(n))
            + r"\b",
            seq,
        ):
            continue
        matches[w] = (a, b, f"{st}, {n}", w)
    if len(matches) == 1:
        return next(iter(matches.values()))


deny = re.compile(
    r"купл[юя]|прода[жмю]|продается|сдам|сдается|реклам|скидк|нарх[и]|sotiladi|ijara|апартаменты|прайс|ваканси|розыгрыш|планиру|будет установлен|хотят установить|ремонт дорог|временно перекры|железнодорож|железной дорог|переезд|предлага[юе]|сняли шлагбаум|уже нет|не установлен|убрали|демонт|ликвидирован|снесен|олиб ташла|olib tashla|bartaraf|бартараф|границ[ае] област|ташкентск\w* област|toshkent viloyat|тошкент вилояти|архив|старое фото|год назад|повторно|снова|вновь|в прошлом году|вчера сняли"
)
local = re.compile(
    r"дом[аеу]?\b|двор|квартал|подъезд|въезд|проезд|стоянк|парков|массив|махалл|жк\b|ҳовли|ҳудуд|hovli|mahalla|uy\b|kirish|chiqish|turargoh|parkovka|kocha"
)
strong = re.compile(
    r"шлагбаум|shlagbaum|shlagbom|slagbaum|блокиратор|парковочн\w* (?:зам[ок]|дуг|рамк|огранич|столбик)|складн\w* (?:рамк|дуг)|parkovka qulfi"
)


def eligibility(u, raw, urls, geo, kind, action, forwarded=False):
    lat, lon = position(raw + " " + urls, geo)

    def decision(tag, addr="", way=None):
        return lat, lon, tag, addr, way

    if TARGETS[u]["kind"] != "channel" or forwarded:
        return decision("manual_source")
    if not kind or kind == "преграда" or action != "проверить":
        return decision("manual_context")
    txt = norm(raw)
    if deny.search(txt) or not local.search(txt) or not strong.search(txt):
        return decision("manual_context")
    if len(re.findall(r"(?:41\.\d{4,}|69\.\d{4,})", raw + " " + urls)) > 2:
        return decision("ambiguous")
    if geo and lat:
        return decision("geotag" if district(lat, lon) else "outside")
    if lat:
        if district(lat, lon) and (
            re.search(
                r"координат|геометк|локаци|геолокац|lokatsiya|manzil|joylashuv|koordinata",
                txt,
            )
            or re.search(
                r"(?:[?&](?:pt|q|query)=|/maps/(?:place/)?@?)\s*(?:41|69)\.\d{4,}",
                raw + " " + urls,
            )
        ):
            return decision("coordinates")
        return decision("manual_coordinates")
    located = address(raw)
    if located:
        lat, lon, addr, way = located
        return decision("building", addr, way)
    return decision("no_address")
