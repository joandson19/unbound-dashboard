# Changelog

## 0.5.0 (experimental)
- Clean installation with install.sh, update.sh, uninstall.sh and centralized /etc/unbound-dashboard configuration.
- Plain IP/CIDR ACL, generated HTTPS site and persistent TLS certificate.
- Legacy deployment is not automatically migrated. End-to-end validation pending.

## 0.4.2
- Automatic persistent local TLS certificate with IP SAN; optional custom certificate and hostname.
- Direct access activation requires only the bind IP and existing administrative ACL. No DNS or Certbot required.

## 0.4.1
- Persistent local HTTPS allowlist using Nginx include; empty list denies all, password remains mandatory.
- Public example without real administrative addresses. Existing ACL preserved on reconfiguration.

## 0.4.0 (experimental)
- Opt-in direct HTTPS deployment with explicit bind address, mandatory administrative ACL and password, certificate/key inputs and rollback on Nginx failure.
- Preflight systemd socket-family restriction check. Existing loopback access retained.
- Certificate issuance, firewall configuration and full remote deployment validation remain administrator tasks.
- No changes to telemetry, DNS configuration or database schema.

## 0.3.0 (experimental)
- Module navigation, multi-series QPS chart, time-window zoom and hover values, 24h raw range.
- Human-readable cache sizes and uptime; optional Linux Unbound RSS and CPU telemetry.
- Preserve database and read-only API. No management operations.
- Full translation, installer automation, logs and dedicated RPZ diagnostics remain pending.

## 0.2.1
- Fix TypeError when computing primary rates from a set of metric keys; prevents collector restart loop.
- Add regression test for QPS, cache hit ratio and SERVFAIL percentage.

## 0.2.0 (experimental)
- Read-only navigation, manual theme, cache capacity bars, query types, protocols, threads, cumulative histogram.
- Selectable metric and history periods, hourly retention up to 365 days; existing raw samples preserved.
- API via Unix socket, systemd address-family restriction; validate enforcement on target.
- No administrative operations. Interactive zoom, process telemetry, logs, full localization and automatic installer remain pending.

## 0.1.0
- Read-only telemetry, 10-second sampling, 24-hour SQLite history, one-hour graph, cache and DNSSEC counters, active options and zones.
- Nginx authentication, separate collector/API accounts, Debian systemd examples.
- Initial experimental version; production validation pending.
