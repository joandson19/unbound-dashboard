# Unbound Dashboard

Lightweight, self-hosted web monitoring for Unbound DNS Resolver. GPL-3.0. **Experimental 0.5.0**, not yet validated in production.

[Português (Brasil)](README.pt-BR.md) · [Installation](docs/INSTALL.md) · [Detailed installation in Portuguese](docs/INSTALL.pt-BR.md)

## Features

- Read-only telemetry using unbound-control stats_noreset.
- 10-second collection, 24-hour raw SQLite history and up to 365 days of hourly history, selectable charts.
- Cache occupancy metrics, DNSSEC, SERVFAIL, RPZ counters, requestlist and active settings.
- Responsive frontend without CDN, automatic light/dark theme, partial Portuguese/English localization.
- Separate collector and WSGI API, authenticated Nginx proxy, loopback-only defaults.
- No Zabbix, NTP, nftables or hypervisor dependency.

## Development

Run `python3 -m unittest discover -s tests`. See [roadmap](ROADMAP.md), [contributing](CONTRIBUTING.md), [security](SECURITY.md) and [changelog](CHANGELOG.md).

The collector needs access to the Unbound control interface, which has administrative privileges. The API must not have that access. No automatic changes to DNS configuration are implemented. Production validation, benchmarks, Docker images and advanced management remain future work.

## References

- https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html
- https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html
- https://docs.pylonsproject.org/projects/waitress/en/latest/


## 0.2.0

See [upgrade guide](https://github.com/joandson19/unbound-dashboard/blob/main/docs/UPGRADE-0.2.md). Experimental; the existing database is preserved. Hourly history builds over time. Hourly rates are sample means, not exact time-weighted aggregates. No administrative write operations.


## Direct HTTPS / HTTPS direto

[Configuration and security guide](docs/HTTPS.md). SSH tunnel is optional after an administrator enables trusted HTTPS and source ACLs. The default remains loopback-only.


## v0.5.0 clean installation

Clone into `/opt/unbound-dashboard` and run `bash install.sh`. See the installation guide above. Legacy HTTPS instructions apply only to older versions.
