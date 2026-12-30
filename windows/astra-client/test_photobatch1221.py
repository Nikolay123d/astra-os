"""Windows photo regression, real public network only on explicit request.

python -B -X utf8 test_photobatch1221.py --live
python -B -X utf8 test_photobatch1221.py --stage --live

Outputs: out/win1221/photo-qa/index.html and checks.json. No cloud or
local model is started. Relevance is left for visual review of the gallery.
"""
import argparse
import base64
import hashlib
import importlib
import io
import json
import os
import re
import socket
import sys
import tempfile
import time
from datetime import datetime, timezone
from html import escape
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "win1221"
DEST = OUT / "photo-qa"
CASES = (
    ("ru", "Покажи 10 фотографий подсолнуха", 10),
    ("uk", "Надішли 5 фото червоної панди", 5),
    ("en", "Show me 5 photos of hot air balloons", 5),
)
HOSTS = {
    "commons.wikimedia.org", "thumb.wikimedia.org", "upload.wikimedia.org",
    "en.wikipedia.org", "uk.wikipedia.org", "ru.wikipedia.org", "api.openverse.org",
}
CONTACT = re.compile(r"@|://|[<>]|\bwww\.|\bmailto:|\d[\d ()-]{6,}\d|[\x00-\x1f]", re.I)


class CheckError(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise CheckError(reason)


def write(name, data):
    file = DEST / name
    require(file.parent == DEST and not file.is_symlink(), "unsafe_output")
    # Replace the directory entry, never follow previous links or hard links.
    with tempfile.NamedTemporaryFile(dir=DEST, delete=False) as tmp:
        tmp.write(data if isinstance(data, bytes) else data.encode("utf-8"))
    os.replace(tmp.name, file)


def attribution(record):
    src = record["url"]
    parts = urlsplit(src)
    require(parts.scheme == "https" and not parts.fragment and not parts.query
            and not re.search(r'[\s<>"\\@]', src) and len(src) <= 800
            and ((parts.netloc == "commons.wikimedia.org" and parts.path.startswith("/wiki/File:"))
                 or (parts.netloc == "openverse.org" and re.fullmatch(r"/image/[0-9a-f-]{36}", parts.path))),
            "unexpected_source")
    by = record["by"].strip()
    require(by and len(by) <= 180 and not CONTACT.search(by), "author_missing_or_contact")
    license_name = record["license"].strip()
    match = re.fullmatch(r"CC (BY(?:-SA)?) ([1-4]\.0)", license_name, re.I)
    if match:
        license_url = f"https://creativecommons.org/licenses/{match[1].lower()}/{match[2]}/"
    elif re.fullmatch(r"CC\s?0(?: 1\.0)?", license_name, re.I):
        license_url = "https://creativecommons.org/publicdomain/zero/1.0/"
    elif license_name.lower() == "public domain":
        license_url = "https://creativecommons.org/publicdomain/mark/1.0/"
    else:
        raise CheckError("unknown_license")
    return parts.netloc, license_name, license_url, by


def thumbnail(client, record, index, language, seen, fingerprints):
    from PIL import Image
    key = record["id"]
    require(re.fullmatch(r"[a-f0-9]{64}", key), "bad_id")
    site, license_name, license_url, by = attribution(record)
    require(key not in seen and record["url"] not in seen, "duplicate_id_or_source")
    answer = client.dispatch118(dict(i=3000 + index, op="thumb117", key=key))
    data = base64.b64decode(answer["jpg"], validate=True)
    require(0 < len(data) <= 500000 and hashlib.sha256(data).hexdigest() == key, "wrong_hash")
    with Image.open(io.BytesIO(data), formats=["JPEG"]) as pic:
        width, height = pic.size
        require(0 < width <= 480 and 0 < height <= 340 and not pic.getexif(), "dimensions_or_metadata")
        pic.load()
        gray = pic.convert("L").resize((10, 9)).tobytes()
    fp = sum((gray[i] > gray[i+1]) << i for i in range(90) if i % 10 < 9)
    require(all((fp ^ old).bit_count() > 6 for old in fingerprints), "near_duplicate")
    fingerprints.append(fp)
    seen.update([key, record["url"]])
    name = f"{language}-{index:02}.jpg"
    write(name, data)
    require(hashlib.sha256((DEST / name).read_bytes()).hexdigest() == key, "saved_hash")
    facts = dict(file=name, sha256=key, bytes=len(data), width=width, height=height,
                 source_host=site, license=license_name)
    title = record.get("title", "").strip()
    if not title or CONTACT.search(title):
        title = f"Снимок {index}"
    link = escape(record["url"])
    card = f"""<figure><a href="{link}" rel="noreferrer"><img src="{name}" alt="{escape(title)}"></a>
    <figcaption><h3>{escape(title)}</h3><p>{escape(by)}</p>
    <a href="{escape(license_url)}" rel="noreferrer">{escape(license_name)}</a> ·
    <a href="{link}" rel="noreferrer">Источник ↗</a></figcaption></figure>"""
    return facts, card


def save(report, sections):
    write("checks.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    page = """<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; base-uri 'none'">
<title>Astra OS · Поиск фотографий</title>
<style>*{box-sizing:border-box}body{margin:auto;max-width:1280px;padding:4vw;color:#e8f4fc;
background:#07131d;font:16px/1.5 system-ui}h1{font-size:clamp(34px,6vw,65px);margin:.35em 0;line-height:1.04}
h2{font-size:clamp(22px,3vw,34px);line-height:1.2;margin:1.4em 0 .4em}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:18px}
figure{margin:0;overflow:hidden;border:1px solid #264950;background:#122632;border-radius:20px}
figcaption{padding:18px;overflow-wrap:anywhere}h3{margin:0;font-size:17px}
img{display:block;width:100%;height:238px;object-fit:contain;background:#040d14}
a,small{color:#74eee0}p{color:#bfd1de;max-width:78ch}small{letter-spacing:.1em}</style>
<body><small>ASTRA OS · WINDOWS · QA</small><h1>Фотографии из чата</h1>
<p>Запросы из отдельного тестового профиля. Откройте снимок, чтобы увидеть исходный файл и условия использования.
Миниатюры уменьшены и пересохранены в JPEG. Соответствие теме проверьте визуально.</p>"""
    page += f'<p>{report["mode"]} · {report["status"]} · <a href="checks.json">Контрольные суммы</a></p>'
    write("index.html", page + "".join(sections) + "</body></html>")


def run(stage):
    sys.dont_write_bytecode = True
    require(DEST.resolve() == DEST, "unexpected_output_dir")
    DEST.mkdir(parents=True, exist_ok=True)
    paths = [OUT / "release"] if stage else [ROOT, ROOT / "shared"]
    sys.path[:0] = [str(d) for d in paths]
    report = dict(utc=datetime.now(timezone.utc).isoformat(), mode="stage" if stage else "source",
                  status="INCOMPLETE", model_attempts=0, denied_hosts=0, cases=[], modules={},
                  visual_review="manual", ops=["chat", "thumb117"])
    sections = []
    save(report, sections)
    resolve = socket.getaddrinfo

    def public_only(host, *a, **kw):
        if host not in HOSTS:
            report["denied_hosts"] += 1
            raise OSError("Unapproved network destination")
        return resolve(host, *a, **kw)

    def forbid(*a, **kw):
        report["model_attempts"] += 1
        raise CheckError("model_forbidden")

    seen = set()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp, patch.dict(os.environ, {"LOCALAPPDATA":tmp, "APPDATA":tmp}), patch.object(socket, "getaddrinfo", public_only):
        for module in ("client", "works117", "images117", "knowledge", "expert_api", "local_engine"):
            imported = importlib.import_module(module)
            path = Path(imported.__file__).resolve()
            require(path in [base / (module + ".py") for base in paths], "wrong_import_" + module)
            report["modules"][module] = hashlib.sha256(path.read_bytes()).hexdigest()
        client = sys.modules["client"].Client(Path(tmp) / "AstraOS" / "Profile")
        try:
            require(not client.settings["sessions"] and not client.valid and not client.local.name, "not_clean")
            client.s.invoke = client.s.answer = client.local.chat = client.local.start = client.local.reply = forbid
            client.stream = lambda *_: None
            state = client.dispatch118(dict(op="access118", action="accept", confirmed=True))
            require(state["access118"]["accepted"] and state["access118"]["internet"], "gate_failed")
            client.dispatch118(dict(op="commands"))
            require(client.mode == "commands" and client.unlocked, "commands_mode_failed")
            for i, (lang, text, count) in enumerate(CASES):
                row = dict(language=lang, query=text, wanted=count, got=0, ok=False, images=[])
                report["cases"].append(row)
                start = time.monotonic()
                cards = []
                fingerprints = []
                try:
                    reply = client.dispatch118(dict(i=2000+i, op="chat", text=text, sid="", online=True))
                    row["chat_ms"] = round((time.monotonic()-start)*1000)
                    require("session" in reply, "no_session")
                    messages = reply["session"]["messages"]
                    require(len(messages) == 2 and messages[0]["text"] == text and messages[-1]["role"] == "assistant", "wrong_chat")
                    msg = messages[-1]
                    pics = msg.get("pictures", [])
                    row["got"] = len(pics)
                    require(msg.get("photoSearch") and "file" not in msg, "not_photo_result")
                    for j, picture in enumerate(pics, 1):
                        facts, card = thumbnail(client, picture, i*10+j, lang, seen, fingerprints)
                        row["images"].append(facts)
                        cards.append(card)
                    require(msg.get("toolStatus", {}).get("search") == "verified", "search_not_verified")
                    require(len(pics) == count, "count_mismatch")
                    row["ok"] = True
                except CheckError as error:
                    row["error"] = str(error)
                except Exception as error:
                    row["error"] = type(error).__name__
                row["elapsed_ms"] = round((time.monotonic()-start)*1000)
                sections.append(f'<h2 lang="{lang}">{escape(text)}</h2><p>{len(cards)} / {count} · {row["elapsed_ms"]} мс · {escape(row.get("error","OK"))}</p><section>'+"".join(cards)+"</section>")
                print(lang, row["got"], "/", count, row["elapsed_ms"], "ms", row.get("error","OK"), flush=True)
                save(report, sections)
        finally:
            try:client.local.close()
            finally:client.asr.close()
    success = len(report["cases"]) == 3 and all(r["ok"] for r in report["cases"]) and not report["model_attempts"] and not report["denied_hosts"]
    report["status"] = "PASS" if success else "FAIL"
    save(report, sections)
    print(report["status"], "out/win1221/photo-qa/checks.json · index.html", flush=True)
    return 0 if success else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", action="store_true")
    parser.add_argument("--live", action="store_true", required=True, help="Query approved public photo services")
    opts = parser.parse_args()
    try:
        sys.exit(run(opts.stage))
    except Exception as error:
        print("INCOMPLETE", str(error) if isinstance(error, CheckError) else type(error).__name__)
        sys.exit(1)
