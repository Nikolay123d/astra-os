"""Live diagnostic. Only fixed public probes. Never loads the installed Astra profile."""
from pathlib import Path
import sys, hashlib, json, threading, time, tempfile, argparse
from datetime import datetime, timezone
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parent
BASE=ROOT/"out/win1224/release" if "--stage" in sys.argv else ROOT
sys.path[:0] = [str(BASE), str(BASE / "shared")]
import research113 as r
import editorial120 as ed
assert Path(r.__file__).resolve().parent==BASE and Path(ed.__file__).resolve().parent==BASE

TOPICS = {
    "jupiter":"Полярные сияния на Юпитере",
    "coral":"Coral bleaching ocean heat stress",
    "isolation":"Изоляция агентов (microVM, контейнеры, gVisor, seccomp) и экономика API/квот: тарифы и лимиты",
    "sandbox":"AI agent sandbox pricing",
}

def probe(key):
    subject=TOPICS[key]
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        assert not list(root.iterdir())
        manifest=ed.Manifest(SimpleNamespace())
        refs,events=r.cascade1222(r.document_query(subject),threading.Event(),home=root)
        manifest.trace(events)
        rows=manifest.record(refs)
        manifest.attach(rows)
        if not rows:manifest.search="unavailable"
        meta={"sources":r.citations(rows)}
        manifest.finish(meta)
        result=meta["sourceManifest"]
        assert result["count"]==len(refs)
        assert not result["cache_hit"] and not any(e.get("cache_hit") for e in events)
        for row in result["entries"]:
            assert row["status"]=="fetched" and not row["cache_hit"]
            assert len(row["body_sha256"])==64 and row["sha256"]==hashlib.sha256(row["excerpt"].encode()).hexdigest()
        result.update(topic=subject,started_with_empty_cache=True,duration_ms=round(1000*(time.monotonic()-start)),
                      code_sha256=hashlib.sha256(Path(r.__file__).read_bytes()).hexdigest(),
                      finished_utc=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        return result

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true",required=True)
    parser.add_argument("--stage",action="store_true")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("topics",nargs="+",choices=list(TOPICS))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    failed=False
    for topic in args.topics:
        data=probe(topic)
        with (args.out/(topic+".json")).open("x",encoding="utf-8") as f:
            json.dump(data,f,indent=2,ensure_ascii=False)
        print(topic,data["count"],data["duration_ms"],"ms",flush=True)
        for x in data["providers"]:
            print(x["provider"],x["http_status"],x["reason"],x["raw_count"],x["count"],x["rejected"],flush=True)
        for entry in data["entries"]:print(entry["title"][:90],flush=True)
        failed|=not data["count"]
    return int(failed)

if __name__=="__main__":sys.exit(main())
