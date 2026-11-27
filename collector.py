#!/usr/bin/env python3
"""Read-only Unbound telemetry collector."""
import json, math, os, re, sqlite3, subprocess, time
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
    if new["total.num.queries"] < old["total.num.queries"]: return {}
    keys = set(keys) | {k for k in new if k.startswith(("num.query.type.", "num.answer.rcode.", "num.rpz.action.", "histogram.")) or k in ("num.query.ipv6", "num.query.tcp", "num.query.tls", "num.query.https", "num.answer.secure", "num.answer.bogus", "total.num.prefetch", "total.num.queries_timed_out", "total.num.queries_discard_timeout") or (k.startswith("thread") and k.endswith((".num.queries", ".num.cachehits", ".num.cachemiss")))}
    for k in keys:
        if k in old and k in new and new[k]>=old[k]:
            out[k]=(new[k]-old[k])/dt
    q=out.get("total.num.queries",0)
    if q>0:
        if "total.num.cachehits" in out: out["hit_ratio"]=100*out["total.num.cachehits"]/q
        if "num.answer.rcode.SERVFAIL" in out: out["servfail_pct"]=100*out["num.answer.rcode.SERVFAIL"]/q
    return out
def connect():
    db=sqlite3.connect(DB,timeout=3)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("CREATE TABLE IF NOT EXISTS samples(ts INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS hourly(ts INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS metadata(id INTEGER PRIMARY KEY CHECK(id=1), data TEXT NOT NULL)")
    return db
def aggregate(db, now):
    # Finalize complete hours before expiring raw rows. Preserve existing history.
    boundary=(now//3600)*3600
    last=db.execute("SELECT max(ts) FROM hourly").fetchone()[0]
    start=last+3600 if last is not None else 0
    first=db.execute("SELECT min(ts) FROM samples WHERE ts>=? AND ts<?",(start,boundary)).fetchone()[0]
    if first is not None:
        for hour in range(first//3600*3600,boundary,3600):
            rows=db.execute("SELECT data FROM samples WHERE ts>=? AND ts<?",(hour,hour+3600)).fetchall()
            if not rows: continue
            sums={}; counts={}
            for (raw,) in rows:
                data=json.loads(raw)
                metrics={**data.get("rates",{}), **{k:v for k,v in data.get("stats",{}).items() if k.startswith("mem.cache.") or k in ("infra.cache.count","key.cache.count","total.recursion.time.avg","total.recursion.time.median")}}
                for k,v in metrics.items():
                    if k in ("hit_ratio","servfail_pct"): continue
                    sums[k]=sums.get(k,0)+v
                    counts[k]=counts.get(k,0)+1
            result={k:v/counts[k] for k,v in sums.items()}
            q=sums.get("total.num.queries",0)
            for dest,src in (("hit_ratio","total.num.cachehits"),("servfail_pct","num.answer.rcode.SERVFAIL")):
                if q>0 and src in sums and counts[src]==counts.get("total.num.queries"): result[dest]=100*sums[src]/q
            db.execute("INSERT OR IGNORE INTO hourly VALUES(?,?)",(hour,json.dumps(result,allow_nan=False)))
    db.execute("DELETE FROM hourly WHERE ts<?",(now-365*86400,))
def process_sample(pid, previous, now):
    """Linux process telemetry; unavailable permissions produce missing values."""
    try:
        raw=Path(f"/proc/{pid}/stat").read_text()
        end=raw.rfind(")")
        if raw[raw.index("(")+1:end]!="unbound": return {},None
        fields=raw[end+2:].split()
        ticks=int(fields[11])+int(fields[12])
        identity=(pid,int(fields[19]))
        rss=int(fields[21])*os.sysconf("SC_PAGE_SIZE")
        result={"rss_bytes":rss}
        if previous and previous[0]==identity and now>previous[2] and ticks>=previous[1]:
            result["cpu_pct"]=100*(ticks-previous[1])/os.sysconf("SC_CLK_TCK")/(now-previous[2])
        return result,(identity,ticks,now)
    except (OSError,ValueError,IndexError): return {},None
def main():
    Path(DB).parent.mkdir(parents=True,exist_ok=True)
    db=connect()
    old=None; prev=0; meta={}; last_meta=0; last_hour=None; process_prev=None; pid=None
    while True:
        started=time.monotonic()
        try:
            s=parse(control("stats_noreset"))
            now=time.time()
            proc,process_prev=process_sample(pid,process_prev,now) if pid else ({},None)
            payload={"stats":s,"rates":rates(old,s,now-prev),"process":proc}
            with db:
                hour=int(now)//3600
                if hour!=last_hour:
                    aggregate(db,int(now))
                    last_hour=hour
                db.execute("INSERT OR REPLACE INTO samples VALUES(?,?)",(int(now),json.dumps(payload,allow_nan=False)))
                db.execute("DELETE FROM samples WHERE ts < ?",(int(now)-86400,))
            old,prev=s,now
            if now-last_meta>=300:
                meta={"options":{},"ts":int(now)}
                for opt in OPTIONS:
                    try: meta["options"][opt]=control("get_option",opt).strip()
                    except (OSError,subprocess.SubprocessError): pass
                for cmd in ("status","list_auth_zones"):
                    try: meta[cmd]=control(cmd).strip()
                    except (OSError,subprocess.SubprocessError): pass
                match=re.search(r"unbound \(pid (\d+)\)",meta.get("status",""))
                pid=int(match.group(1)) if match else None
                with db: db.execute("INSERT OR REPLACE INTO metadata VALUES(1,?)",(json.dumps(meta),))
                last_meta=now
        except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as exc:
            print("Collection error:",exc,flush=True)
            old=None
        time.sleep(max(1,INTERVAL-(time.monotonic()-started)))
if __name__=="__main__": main()
