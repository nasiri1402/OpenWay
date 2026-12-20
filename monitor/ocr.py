"""Read text on public post images and video covers. Bounded local processing."""

import os, subprocess, time
from core import db, classify, ts


def work(conn):
    row = conn.execute("select * from queue order by created limit 1").fetchone()
    if not row:
        return False
    key = (row["name"], row["mid"])
    status = "done"
    try:
        p = subprocess.run(
            [
                "/usr/bin/tesseract",
                "stdin",
                "stdout",
                "-l",
                "rus+uzb+uzb_cyrl+eng",
                "--psm",
                "11",
            ],
            input=row["content"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=18,
            check=True,
        )
        kind, action, urgent, text, digest = classify(
            p.stdout.decode("utf8", "ignore")[:6000]
        )
        if kind:
            conn.execute(
                """update posts set kind=?,action=?,urgent=?,snippet=?,digest=? where name=? and mid=? and kind=''""",
                (kind, action, urgent, "[Текст на изображении] " + text, digest, *key),
            )
    except Exception as e:
        status = "error"
    conn.execute("update posts set ocr=? where name=? and mid=?", (status, *key))
    conn.execute("delete from queue where name=? and mid=?", key)
    return True


if __name__ == "__main__":
    conn = db()
    while True:
        if not work(conn):
            time.sleep(3)
