# Upgrade 0.1.0 → 0.2.0 (experimental)

This upgrade does not restart or modify Unbound or Zabbix. The SQLite schema adds an hourly table. Keep the existing database; raw retention remains 24 hours. Hourly averages are sample-weighted; gaps are not interpolated.

On Debian with the existing installation, as root:

```bash
cd /opt/unbound-dashboard
git status --short
git fetch origin
git diff --stat HEAD..origin/main
git rev-parse HEAD
```

Stop if the working tree has local changes. Record the previous commit and back up the installed service and Nginx files, plus SQLite using Python's backup API:

```bash
backup=$(mktemp -d /root/unbound-dashboard-backup.XXXXXX)
git rev-parse HEAD > "$backup/commit"
cp /etc/systemd/system/unbound-dashboard-{collector,api}.service "$backup/"
cp /etc/nginx/conf.d/unbound-dashboard.conf "$backup/"
python3 - "$backup/history.sqlite" <<'PY'
import sqlite3, sys
with sqlite3.connect("/var/lib/unbound-dashboard/history.sqlite") as src, sqlite3.connect(sys.argv[1]) as dst:
    src.backup(dst)
PY
echo "$backup"
```

Review the code and then:

```bash
git pull --ff-only
python3 -m unittest discover -s tests
```

Proceed only if tests pass. Install the revised API unit and proxy configuration. Preserve your authentication file.

```bash
install -m 644 deploy/systemd/*.service /etc/systemd/system/
install -m 644 deploy/nginx/unbound-dashboard.conf /etc/nginx/conf.d/unbound-dashboard.conf
nginx -t
systemctl daemon-reload
systemctl restart unbound-dashboard-collector unbound-dashboard-api
systemctl reload nginx
systemctl status unbound-dashboard-collector unbound-dashboard-api --no-pager
```

Verify with curl (install it if necessary):
```bash
curl --fail --unix-socket /run/unbound-dashboard/api.sock http://localhost/api/latest
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8088/api/latest
ss -lntp
```
The unauthenticated Nginx request must return 401. TCP 8765 must no longer listen. Verify the actual API process cannot create AF_INET sockets (systemd sandbox support varies). If the restriction is unavailable do not expose the panel remotely. Unix control socket permissions must also exclude the API account if used by Unbound.

For rollback, stop the two dashboard services, restore the saved service and Nginx files and check out the saved commit (detached HEAD), then daemon-reload, restart dashboard services and reload Nginx after nginx -t. The added hourly table is compatible with the old collector; restoring the database is unnecessary unless it is damaged. Never overwrite a live SQLite database or delete its WAL files.

The browser URL and credentials do not change. Refresh with Ctrl+F5. No release stability or resource budget has yet been verified.
