#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $EUID == 0 && $(pwd -P) == /opt/unbound-dashboard ]] || { echo "Run as root from /opt/unbound-dashboard"; exit 1; }
command -v unbound-control >/dev/null || { echo "Install and configure Unbound first"; exit 1; }
systemctl is-active --quiet unbound
unbound-control stats_noreset >/dev/null
for f in /etc/nginx/conf.d/unbound-dashboard-https.conf /etc/nginx/unbound-dashboard.htpasswd; do
  [[ ! -e "$f" ]] || { echo "Legacy installation detected; use a clean host or migrate explicitly."; exit 1; }
done
apt-get update
apt-get install -y python3 python3-waitress nginx apache2-utils openssl curl git
python3 -m unittest discover -s tests
getent group unbound-monitor >/dev/null || groupadd --system unbound-monitor
id unbound-monitor >/dev/null 2>&1 || useradd --system --gid unbound-monitor --no-create-home --shell /usr/sbin/nologin unbound-monitor
id unbound-dashboard >/dev/null 2>&1 || useradd --system --gid unbound-monitor --no-create-home --shell /usr/sbin/nologin unbound-dashboard
runuser -u unbound-monitor -- unbound-control stats_noreset >/dev/null || { echo "Collector cannot access Unbound control. Configure local control permissions first; no DNS changes made."; exit 1; }
install -d -m 0750 -o root -g www-data /etc/unbound-dashboard
install -d -m 0750 -o unbound-monitor -g unbound-monitor /var/lib/unbound-dashboard
if [[ ! -e /etc/unbound-dashboard/dashboard.conf ]]; then
  read -rp "Local server IP: " bind
  read -rp "HTTPS port [8443]: " port
  python3 scripts/setup.py init "$bind" "${port:-8443}"
fi
if [[ ! -e /etc/unbound-dashboard/allowed-ips.txt ]]; then
  read -rp "Administrative IPs/CIDRs (space separated): " sources
  python3 scripts/setup.py acl "$sources"
fi
if [[ ! -e /etc/unbound-dashboard/htpasswd ]]; then
  htpasswd -cB /etc/unbound-dashboard/htpasswd admin
  chown root:www-data /etc/unbound-dashboard/htpasswd
  chmod 640 /etc/unbound-dashboard/htpasswd
fi
systemd-run --quiet --wait --collect -p RestrictAddressFamilies=AF_UNIX -p User=unbound-dashboard /usr/bin/python3 -c $'import socket,sys\nfor family in (socket.AF_INET,socket.AF_INET6):\n try: s=socket.socket(family,socket.SOCK_STREAM)\n except OSError: continue\n else: s.close();sys.exit(1)\nsys.exit(0)'
install -m 644 deploy/systemd/unbound-dashboard-collector.service deploy/systemd/unbound-dashboard-api.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable unbound-dashboard-collector unbound-dashboard-api
systemctl restart unbound-dashboard-collector unbound-dashboard-api
for i in $(seq 1 15); do
  if curl -fsS --unix-socket /run/unbound-dashboard/api.sock http://localhost/api/latest >/dev/null 2>&1; then break; fi
  sleep 1
done
curl -fsS --unix-socket /run/unbound-dashboard/api.sock http://localhost/api/latest >/dev/null
python3 scripts/setup.py apply
