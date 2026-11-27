"""Read-only WSGI API; run behind authenticated Nginx."""
import json, os, sqlite3, time
from pathlib import Path
DB=os.environ.get("UNBOUND_DASHBOARD_DB","/var/lib/unbound-dashboard/history.sqlite")
def application(environ,start_response):
    def respond(status,data):
        body=json.dumps(data,allow_nan=False).encode()
        start_response(status,[("Content-Type","application/json"),("Cache-Control","no-store"),("Content-Length",str(len(body))),("X-Content-Type-Options","nosniff")])
        return [body]
    if environ["REQUEST_METHOD"]!="GET": return respond("405 Method Not Allowed",{"error":"read only"})
    path=environ.get("PATH_INFO","")
    if path not in ("/api/latest","/api/history"): return respond("404 Not Found",{"error":"not found"})
    try:
        db=sqlite3.connect(Path(DB).resolve().as_uri()+"?mode=ro",uri=True,timeout=2)
        try:
            if path=="/api/latest":
                row=db.execute("SELECT ts,data FROM samples ORDER BY ts DESC LIMIT 1").fetchone()
                meta=db.execute("SELECT data FROM metadata WHERE id=1").fetchone()
                if not row: return respond("503 Service Unavailable",{"error":"no samples"})
                return respond("200 OK",{"ts":row[0],"stale":time.time()-row[0]>45,**json.loads(row[1]),"metadata":json.loads(meta[0]) if meta else {}})
            rows=db.execute("SELECT ts,data FROM samples WHERE ts>=? ORDER BY ts LIMIT 370",(int(time.time())-3600,)).fetchall()
            return respond("200 OK",[{"ts":ts,**json.loads(data)["rates"]} for ts,data in rows])
        finally: db.close()
    except (sqlite3.Error,OSError,ValueError): return respond("503 Service Unavailable",{"error":"telemetry unavailable"})
