#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]]
read -rp "Remove Dashboard services and web listener? Config and history preserved [y/N]: " answer
[[ "$answer" == y || "$answer" == Y ]] || exit 0
systemctl disable --now unbound-dashboard-api unbound-dashboard-collector
site=/etc/nginx/conf.d/unbound-dashboard.conf
if [[ -f "$site" ]]; then
  mv "$site" "$site.disabled"
  if ! nginx -t || ! systemctl reload nginx; then
    mv "$site.disabled" "$site"
    nginx -t && systemctl reload nginx
    exit 1
  fi
  rm "$site.disabled"
fi
rm -f /etc/systemd/system/unbound-dashboard-api.service /etc/systemd/system/unbound-dashboard-collector.service
systemctl daemon-reload
echo "Dashboard disabled. Configuration, history, packages and Unbound preserved."
