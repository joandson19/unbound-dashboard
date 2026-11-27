#!/usr/bin/env python3
"""Read-only Unbound telemetry collector."""
import json, math, os, sqlite3, subprocess, time
from pathlib import Path

DB = os.environ.get("UNBOUND_DASHBOARD_DB", "/var/lib/unbound-dashboard/history.sqlite")
INTERVAL = 10
OPTIONS = ("num-threads", "msg-cache-size", "rrset-cache-size", "infra-cache-numhosts", "key-cache-size", "neg-cache-size", "cache-min-ttl", "cache-max-ttl", "edns-buffer-size", "serve-expired", "prefetch")
def control(*args):
    return subprocess.check_output(["unbound-control", *args], text=True, timeout=3, stderr=subprocess.PIPE)
def parse(raw):
    out = {}
    for line in raw.splitlines():
        k, sep, v = line.partition("=")
        if not sep: continue
        try:
            n = int(v) if v.isdigit() else float(v)
            if math.isfinite(n): out[k] = n
        except ValueError: pass
    if not all(k in out for k in ("time.up", "total.num.queries", "total.num.cachehits")):
        raise ValueError("Incomplete statistics")
    return out
def rates(old, new, dt):
    keys = ("total.num.queries", "total.num.cachehits", "total.num.cachemiss", "num.answer.rcode.SERVFAIL", "total.requestlist.exceeded", "total.requestlist.overwritten")
    if not old or dt <= 0 or dt > 30 or new["time.up"] < old["time.up"] or abs((new["time.up"]-old["time.up"])-dt)>5:
        return {}
    out = {}
    for k in keys:
        if k in old and k in new and new[k]>=old[k]:
            out[k]=(new[k]-old[k])/dt
    q=out.get(keys[0],0)
    if q>0:
        if keys[1] in out: out["hit_ratio"]=100*out[keys[1]]/q
        if keys[3] in out: out["servfail_pct"]=100*out[keys[3]]/q
    return out
def connect():
    db=sqlite3.connect(DB,timeout=3)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS samples(ts INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS metadata(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)")
    return db
def main():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    db=connect()
    old=None; prev=0; meta={}; last_meta=0
    while True:
        started=time.monotonic()
        try:
            s=parse(control("stats_noreset"))
            now=time.time()
            payload={"stats":s,"rates":rates(old,s,now-prev)}
            with db:
                db.execute("INSERT OR REPLACE INTO samples VALUES(?,?)",(int(now),json.dumps(payload,allow_nan=False)))
                db.execute("DELETE FROM samples WHERE ts < ?",(int(now)-86400,))
            old,prev=s,now
            if now-last_meta>=300:
                meta={"options":{}}
                for opt in OPTIONS:
                    try: meta["options"][opt]=control("get_option",opt).strip()
                    except (OSError,subprocess.SubprocessError): pass
                for cmd in ("status","list_auth_zones"):
                    try: meta[cmd]=control(cmd).strip()
                    except (OSError,subprocess.SubprocessError): pass
                with db: db.execute("INSERT OR REPLACE INTO metadata VALUES(1,?)",(json.dumps(meta),))
                last_meta=now
        except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as exc:
            print("Collection error:",exc,flush=True)
            old=None
        time.sleep(max(1,INTERVAL-(time.monotonic()-started)))
if __name__=="__main__": main()
