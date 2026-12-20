import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from core import BASE, DATA, START, TARGETS, TZ, atomic, db, nearby, stamp, ts


def period(now, preview=False):
    end = now.replace(hour=8, minute=0, second=0, microsecond=0)
    if end > now:
        end -= timedelta(days=1)
    if preview:
        return max(START, end), now
    return max(START, end - timedelta(days=1)), end


def summary(c, start, end, trial, now):
    lo, hi = map(lambda d: int(d.timestamp()), (start, end))
    current = int(now.timestamp())
    sources = list(c.execute("select * from sources order by name"))
    ok = [r for r in sources if r["health"] == "ok" and r["checked"] >= current - 660]
    problems = [r for r in sources if r not in ok]
    rows = list(
        c.execute(
            "select * from posts where published>=? and published<? order by published,mid",
            (lo, hi),
        )
    )
    # У каждого кадра Telegram свой номер, хотя на карте альбом даёт одну точку.
    groups = defaultdict(list)
    for r in rows:
        groups[r["name"], r["bundle"]].append(r)
    previous = {
        r["digest"]: (r["name"], r["mid"])
        for r in c.execute(
            "select * from posts where published<? and published>=? and digest!='' order by published",
            (lo, lo - 7 * 86400),
        )
    }
    ndup = 0
    matches = []
    copies = defaultdict(list)

    def url(u, i):
        return f"https://t.me/{u}/{i}"

    for (u, key), batch in groups.items():
        items = sorted(
            (x for x in batch if x["kind"]),
            key=lambda x: (-x["urgent"], x["snippet"].startswith("[Текст"), x["mid"]),
        )
        if not items:
            continue
        r = items[0]
        mid = batch[0]["mid"]
        ref = next((x["known"] for x in batch if x["known"]), "")
        loc = next((x for x in batch if x["lat"]), None)
        similar = nearby(loc["lat"], loc["lon"]) if loc else []
        h = r["digest"]
        if h and h in previous:
            ndup += 1
            copies[previous[h]].append(url(u, mid))
            continue
        if h:
            previous[h] = (u, mid)
        matches.append((r, mid, ref, loc, similar, len(batch)))
    oldcopies = [
        (src, links)
        for src, links in copies.items()
        if not any((r["name"], i) == src for r, i, *_ in matches)
    ]
    linked = sum(bool(m[2]) for m in matches)
    cnt = Counter(r["ocr"] for r in rows)
    scanned = sum(r["media"] != "" for r in rows)
    out = [
        "# OpenWay · "
        + ("Пробная сводка" if trial else "Утренняя сводка")
        + " · "
        + end.strftime("%d.%m.%Y"),
        f"Период с {start:%d.%m.%Y %H:%M} до {end:%d.%m.%Y %H:%M} по Ташкенту. Сформировано {now:%d.%m.%Y %H:%M}.",
        "",
        f"Проверено источников за последние 11 минут — {len(ok)} из {len(TARGETS)}. Подтверждено подписок — {sum(r['member'] for r in sources)}. Публичных обсуждений без подписки — {sum(not r['member'] and r['name'] == 'peshkom_talks' for r in ok)}.",
        f"Публикаций и сообщений с объединением альбомов — {len(groups)}. Отдельных элементов — {len(rows)}. Источников с публикациями — {len({x['name'] for x in rows})}.",
        f"Проверено текстов на фото и обложках видео — {cnt['done']} из {scanned}. В очереди — {cnt['new'] + cnt['queued']}. Недоступно или пропущено — {scanned - cnt['done'] - cnt['new'] - cnt['queued']}.",
        f"Кандидатов на проверку — {len(matches)}. Из них со ссылкой на прежнюю карточку — {linked}. Повторных текстов — {ndup}.",
        f"С упоминанием экстренных служб — {sum(bool(r['urgent']) for r, *_ in matches)}. Возможный демонтаж — {sum('демонтаж' in r['action'] for r, *_ in matches)}. Повторная установка — {sum('повторная' in r['action'] for r, *_ in matches)}.",
        "По типу — "
        + ", ".join(
            f"{k} {sum(r['kind'] == k for r, *_ in matches)}"
            for k in ["шлагбаум", "парковка", "преграда"]
        )
        + ".",
    ]
    if problems:
        out += ["", "## Пробелы в сборе"] + [
            f"- @{r['name']} · {r['health']} · последняя успешная сверка {stamp(r['checked'])}"
            for r in problems
        ]
    out += ["", "## На проверку"]
    if not matches:
        out.append(
            "По доступным текстам и обработанным изображениям совпадений пока нет. Это не исключает новых препятствий."
        )
    for r, mid, ref, loc, similar, n in sorted(matches, key=lambda m: -m[0]["urgent"]):
        u = r["name"]
        extras = []
        if ref:
            extras.append("Есть ссылка на " + ref)
        if loc:
            extras.append(
                f"Координаты из публикации {loc['lat']:.6f}, {loc['lon']:.6f}"
            )
        if similar:
            extras.append("В радиусе 60 м " + ", ".join(similar))
        if n > 1:
            extras.append(f"Элементов в альбоме — {n}")
        out += [
            "",
            f"- {'Срочно · ' if r['urgent'] else ''}{r['kind']} · {r['action']} · {stamp(r['published'])} · {url(u, mid)}",
            "  Цитата для проверки — " + re.sub(r"[*_<>~\[\]#\x60]", "", r["snippet"]),
        ]
        if extras:
            out.append("  " + " · ".join(extras))
        if copies.get((u, mid)):
            out.append("  Повторы — " + " ".join(copies[u, mid]))
    if oldcopies:
        out += ["", "## Повторные тексты прошлых дней"] + [
            url(*src) + " ← " + " ".join(links) for src, links in oldcopies
        ]
    out += [
        "",
        "## Контроль полноты",
        "Реестр сравнения содержит "
        + str(len(BASE))
        + " записей. Похожий адрес и близкие метки требуют ручной сверки. Перед публикацией проверяется пересечение с контуром участка NGIS.",
        "Автоматическая проверка панорам в этой версии не выполняется.",
        "Вложения из обсуждения и материалы с запретом сохранения пропускаются. Анализ изображений ограничен распознаванием текста, у видео используется обложка.",
        "",
        "## Источники",
    ]
    for r in sources:
        out.append(
            f"- @{r['name']} · {r['health']} · проверка {stamp(r['checked'])} · публикаций {sum(u == r['name'] for u, k in groups)}"
        )
    return "\n".join(out) + "\n"


def main():
    now = datetime.now(TZ)
    preview = "--preview" in sys.argv
    start, end = period(now, preview)
    if not preview and end <= START:
        return
    c = db()
    folder = DATA / "reports"
    folder.mkdir(mode=0o700, exist_ok=True)
    # После перерыва восстанавливаем пропущенные отчёты за последнюю неделю.
    if not preview:
        latest = sorted(folder.glob("20??-??-??.md"))
        last = (
            datetime.strptime(latest[-1].stem, "%Y-%m-%d").replace(hour=8, tzinfo=TZ)
            if latest
            else START
        )
        cursor = max(last, end - timedelta(days=7)) if latest else start
        while cursor < start:
            following = cursor + timedelta(days=1)
            atomic(
                folder / (following.strftime("%Y-%m-%d") + ".md"),
                summary(c, cursor, following, False, now),
            )
            cursor = following
    if preview:
        added = 0
    else:
        from publish import publish

        added = publish(c, int(end.timestamp()))
    content = summary(c, start, end, preview, now)
    if not preview:
        import land

        content += land.report(c, int(end.timestamp()))
        c.execute("DELETE FROM land_checks WHERE cutoff<?", (ts() - 90 * 86400,))
    content += f"\nНовых точек опубликовано — {added}.\n"
    target = "preview.md" if preview else "daily.md"
    atomic(
        folder / ("preview.md" if preview else end.strftime("%Y-%m-%d") + ".md"),
        content,
    )
    if not preview:
        c.execute(
            "delete from signals where not exists (select 1 from posts p where p.name=signals.name and p.mid=signals.mid)"
        )
        c.execute("delete from queue where created<?", (ts() - 86400,))
        c.execute(
            "delete from posts where published<? and kind=''", (ts() - 30 * 86400,)
        )
        c.execute("delete from posts where published<?", (ts() - 90 * 86400,))
        c.execute(
            "delete from review where not exists (select 1 from posts where posts.name=review.name and posts.bundle=review.bundle and posts.kind!='')"
        )
    print(target, end.isoformat(), len(content), "characters")


if __name__ == "__main__":
    main()
