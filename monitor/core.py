import hashlib
import json
import math
import os
import re
import sqlite3
import time
import unicodedata
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("OW_DATA", "/var/lib/openway-monitor"))
TZ = ZoneInfo("Asia/Tashkent")
START = datetime(2026, 12, 21, 0, tzinfo=TZ)
BLOCK = {}
INVENTORY = json.loads(
    (
        ROOT
        / (
            "approved.json"
            if (ROOT / "approved.json").is_file()
            else "peers.example.json"
        )
    ).read_text()
)
TARGETS = {
    r["name"]: r
    for r in INVENTORY
    if r["name"] not in BLOCK
    and r.get("valid")
    and (r["kind"] == "channel" or r["name"] == "peshkom_talks")
}
BASE = json.loads(
    (
        ROOT
        / (
            "baseline.json"
            if (ROOT / "baseline.json").is_file()
            else "baseline.example.json"
        )
    ).read_text()
)
KNOWN = {(u, i): r["id"] for r in BASE for u, i in r["links"]}
assert len(TARGETS) == len({x["peer"] for x in TARGETS.values()}) == 34 and BASE


def db():
    c = sqlite3.connect(DATA / "monitor.sqlite", timeout=20, isolation_level=None)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA busy_timeout=20000")
    c.execute("PRAGMA secure_delete=ON")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS sources(name TEXT PRIMARY KEY,cursor INT DEFAULT 0,checked INT DEFAULT 0,health TEXT DEFAULT 'pending',member INTEGER DEFAULT 0,latest INT DEFAULT 0);
    CREATE TABLE IF NOT EXISTS posts(name TEXT,mid INT,bundle TEXT,published INT,changed INT,seen INT,digest TEXT,kind TEXT,action TEXT,urgent INT,snippet TEXT,lat REAL,lon REAL,known TEXT,media TEXT,ocr TEXT,PRIMARY KEY(name,mid));
    CREATE INDEX IF NOT EXISTS dates ON posts(published,seen);
    CREATE INDEX IF NOT EXISTS grouped ON posts(name,bundle);
    CREATE TABLE IF NOT EXISTS review(name TEXT,bundle TEXT,state TEXT NOT NULL DEFAULT 'pending',added INT,PRIMARY KEY(name,bundle));
    CREATE TABLE IF NOT EXISTS signals(name TEXT,mid INT,tag TEXT,addr TEXT,way INT,PRIMARY KEY(name,mid));
    CREATE TABLE IF NOT EXISTS published(num INTEGER PRIMARY KEY,name TEXT,mid INT,bundle TEXT,stamp INT,feature TEXT,active INT DEFAULT 1, UNIQUE(name,bundle));
    CREATE TABLE IF NOT EXISTS queue(name TEXT,mid INTEGER,created INT,content BLOB,PRIMARY KEY(name,mid));
    """)
    c.executemany(
        "INSERT OR IGNORE INTO sources(name) VALUES(?)", [(u,) for u in TARGETS]
    )
    c.executescript("""
    CREATE TRIGGER IF NOT EXISTS review_insert AFTER INSERT ON posts WHEN new.kind!='' AND NOT EXISTS (SELECT 1 FROM review WHERE name=new.name AND bundle=new.bundle)
    BEGIN INSERT OR IGNORE INTO review(name,bundle,added) values(new.name,new.bundle,new.seen); END;
    CREATE TRIGGER IF NOT EXISTS review_update AFTER UPDATE OF kind ON posts WHEN new.kind!='' AND NOT EXISTS (SELECT 1 FROM review WHERE name=new.name AND bundle=new.bundle)
    BEGIN INSERT OR IGNORE INTO review(name,bundle,added) values(new.name,new.bundle,new.seen); END;
    """)
    c.execute(
        "INSERT OR IGNORE INTO review(name,bundle,added) SELECT name,bundle,min(seen) FROM posts WHERE kind!='' GROUP BY name,bundle"
    )
    return c


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower().replace("ё", "е")
    s = re.sub(r"[ʻʼ’‘´'\x60ʹʽ]", "", s).translate(str.maketrans("şçğı", "scgi"))
    return " ".join(re.sub(r"https?://\S+|@\w+", " ", s).split())


def safe(s):
    s = re.sub(r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]", " ", s)
    s = re.sub(r"https?://\S+|@\w+|(?:\+?998[- ()]*)?\b(?:\d[- ()]*){9,12}\b", " ", s)
    s = re.sub(r"\b\d\d\s?[A-Za-zА-Яа-я]\s?\d{3}\s?[A-Za-zА-Яа-я]{2}\b", "[номер]", s)
    return " ".join(s.split())


def position(s, geo=None):
    coords = []
    if geo and hasattr(geo, "lat"):
        coords.append((geo.lat, geo.long))
    for x, y in re.findall(
        r"(?<!\d)(41[.]\d{4,}|69[.]\d{4,})(?:%2[Cc]|[,; ]+)\s*(41[.]\d{4,}|69[.]\d{4,})",
        s,
    ):
        coords.append(sorted([float(x), float(y)]))
    for a, b in coords:
        if 41.12 < a < 41.49 and 69.05 < b < 69.51:
            return a, b
    return None, None


def nearby(lat, lon):
    # У одного дома могут стоять разные преграды. Близость лишь повод проверить адрес.
    if not lat:
        return []
    return [
        r["id"]
        for r in BASE
        if r["map_lat"]
        and math.hypot(
            (float(r["map_lat"]) - lat) * 111160, (float(r["map_lon"]) - lon) * 83750
        )
        < 60
    ][:5]


def ts():
    return int(time.time())


def stamp(t):
    return datetime.fromtimestamp(t, TZ).strftime("%d.%m %H:%M") if t else "—"


def atomic(p, content, mode=0o600):
    # Пока пишется новый слой, карта продолжает читать предыдущий файл.
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.chmod(mode)
    tmp.replace(p)


gate = re.compile(
    r"шлагба|шлагбом|(?:sh|s)la[gk]ba[ou]m|шлаг[бп]о?м|автоматическ\w* ворот|автоматик дарвоза|avtomatik darvoza"
)
parking = re.compile(
    r"парков|паркин|автостоян|машино.?мест|мошина жой|машина жой|автотурар|avto.?turar|parkovka|parking|mashina joy|машин[ауы]? (?:став|куй|қўй)|mashina qoy|стоянк"
)
access = re.compile(
    r"двор|подъезд|проезд|въезд|выезд|тротуар|проход к|пешеход|многоэтаж|придомов|махалл|ҳовли|ховли|кириш|чиқиш|йўл|hovli|kirish|chiqish|mahalla|piyoda|yolak|yolni|turar joy|kop qavatli|тез ёрдам|скора[яю]|пожарн"
)
barrier = re.compile(
    r"перекр[ыо]|загород|преград|огра[дж]|забор\b|установил\w* (?:столб|труб|бетон)|заблокир|блокир[оа]|цеп[ьи]|цепочк|колыш|столбик|барьер|боллард|навес|захва[тч]|закрыл|не пропуст|не пуска|нет проезда|не проех|закрепил|самовол|присво|занял|заброни|йўлни ёп|ноқонуний|тўси[қг]|тўсиб|занжир|ёпиб|беркит|панжара|tosi[qg]|tosib|yopib|noqonuniy|egallab|zanjir|panjara|ustuncha|berkit"
)
locks = re.compile(
    r"блокиратор|парковочн\w* (?:зам[ок]|дуг|рамк|огранич|столбик)|захват\w* (?:мест|территор)|самозахват|антипарков|складн\w* (?:рамк|дуг)|avtoqulf|parkovka qulfi|parkovka blok|темир тўсиқ"
)
emergency = re.compile(
    r"\bскор(?:ая|ой|ую|ые)\b|медмашин|пожарн|экстренн|спецтранспорт|\b(?:103|101)\b|тез ёрдам|ёнғин|tez yordam|yongin|maxsus transport"
)
remove = re.compile(
    r"демонтирова(?:ли|но|н[аы]?\b)|убра(?:ли|на?\b|но\b)|сняли|ликвидирова|снесли|устранен|бартараф этилди|олиб ташланди|демонтаж қилинди|olib tashlandi|bartaraf etildi|buzib tashlandi|olib tashlashdi"
)
repeat = re.compile(
    r"(?:снова|заново|опять|повторно|вновь|қайта|яна|qayta|yana).{0,65}(?:установ|постав|перекр|закры|ўрнат|ornat|qoy|тўс|tos)|после демонтажа.{0,55}(?:снова|опять)"
)
arm = re.compile(
    r"\b(?:опущен|поднят|закрыт|снят|сломан|перегороди)\w*(?: [а-я-]+){0,2} стрел(?:а|ы|ой|у)\b|\bстрел(?:а|ы|ой|у)\b.{0,32}(?:проезд|въезд|выезд|стоянк|опущен|поднят|поперек)|шл[ао]г[- ]?баум|shlag[- ]?baum|slag[- ]?baum"
)
frame = re.compile(
    r"\b(?:поднят|сложен|опущен|треугольн|откидн|п-образн|желто-черн|черно-желт)\w*(?: [а-я-]+){0,2} (?:рамк[ауи]|рам[ау]|дуг[аиу]|ограничител\w*)\b|\b(?:рамк[ауи]|дуг[аиу]|ограничител\w*)\b.{0,22}(?:сложен|поднят|опущен)|(?:рамк[ауи]|дуг[аиу])[ .,].{0,25}(?:асфальт|бетон|машин)|(?:подъезд|асфальт|парков|бетон).{0,49}рамк[аиу]\b|навес.{0,24}ограничител|цепь между столб"
)
garage = re.compile(
    r"(металлическ\w+ бокс|крытый бокс|под навесом.{0,45}оград|решетчат\w+ (?:ворот|створк)|гараж\w* во дворе|темир гараж|temir garaj)"
)
vehicle = re.compile(
    r"машин|автомобил|замком|парков|стоянк|двор|жилого дома|авто\b|mashina|avtomobil"
)
reserved = re.compile(
    r"сво[ие] мест[оа]|мо[ие] мест[оа]|застолби|закрепил|пронумеровали|под свой автомобиль|ставить запрещено|забронирова|захватил|фишки|конус[аы]|резервир|мест[оа] (?:только )?для своих|band qilib|egallab|joyni band|ўзлаштир|эгаллаб"
)
denied = re.compile(
    r"(?:не|не смогли|когда|просят|требуют|хотят|якобы не) (?:убра|сня|снес|демонтирова)|сняли (?:на |ролик|видео)|не (?:подтвержд|демонтирован)|олиб ташланмади|olib tashlanmadi"
)


def classify(s):
    t = norm(s)
    g = gate.search(t) or arm.search(t)
    p = parking.search(t)
    b = barrier.search(t)
    a = access.search(t)
    l = locks.search(t)
    em = emergency.search(t)
    if frame.search(t):
        l = frame.search(t)
    if garage.search(t) and vehicle.search(t):
        l = garage.search(t)
    if p and reserved.search(t):
        l = reserved.search(t)
    anchor = g or l or (b if (a or p or em) else None)
    if not anchor:
        return ("", "", 0, "", "")
    cat = "шлагбаум" if g else "парковка" if p or l else "преграда"
    action = (
        "повторная установка?"
        if repeat.search(t)
        else "возможный демонтаж"
        if remove.search(t) and not denied.search(t)
        else "проверить"
    )
    signature = re.sub(r"\W+", " ", t).strip()
    digest = (
        hashlib.sha256(signature.encode()).hexdigest() if len(signature) >= 55 else ""
    )
    sample = safe(s)
    pos = min(anchor.start(), len(sample))
    return cat, action, int(bool(em)), sample[max(0, pos - 95) : pos + 220], digest
