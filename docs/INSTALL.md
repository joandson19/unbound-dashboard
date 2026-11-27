# Experimental installation

The detailed Debian 13 procedure is in [Portuguese](INSTALL.pt-BR.md). The deployment requires Python 3, Waitress, Unbound, Nginx and htpasswd. Run the collector as a dedicated account with access to the local Unbound control interface, and the API as a separate account with read access to the SQLite database only. See the systemd examples and Nginx configuration in deploy/. Configure credentials using htpasswd before enabling the proxy. Nginx binds to loopback and the API uses a Unix socket by default; use an SSH tunnel or authenticated HTTPS for remote access. Never expose the control interface publicly.

Run python3 -m unittest discover -s tests before deploying. The collector uses stats_noreset every ten seconds. Raw history is retained for 24 hours and the current chart displays the last hour. The dashboard does not change Unbound configuration. No Zabbix dependency. Docker/Podman images and automatic installation are not yet validated.

For updates, review git diff HEAD..origin/main after git fetch origin, retain the previous commit and a consistent SQLite backup, then git pull --ff-only, rerun tests and restart only the dashboard processes. Review service/proxy configuration changes separately. For rollback, restore the previous source and compatible database backup.


## 0.2.0

See [upgrade guide](https://github.com/joandson19/unbound-dashboard/blob/main/docs/UPGRADE-0.2.md). Experimental; the existing database is preserved. Hourly history builds over time. Hourly rates are sample means, not exact time-weighted aggregates. No administrative write operations.
