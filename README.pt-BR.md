# Unbound Dashboard

Painel web leve e autohospedado para monitoramento do Unbound DNS Resolver. GPL-3.0. Versão experimental 0.5.0.

- Coleta a cada 10 segundos via stats_noreset, sem zerar contadores.
- Histórico SQLite bruto de 24 horas e agregados horários de até 365 dias.
- Cache, SERVFAIL, DNSSEC, RPZ NXDOMAIN, requestlist e parâmetros ativos.
- Interface responsiva, português/inglês (parcial), tema automático, sem CDN.
- API somente leitura, autenticação Nginx, contas separadas.
- Sem Zabbix, NTP ou nftables como dependências.

[Manual de instalação em português](docs/INSTALL.pt-BR.md) | [Roadmap](ROADMAP.md) | [Contribuições](CONTRIBUTING.md) | [Segurança](SECURITY.md)

Ainda não homologado em produção. Não é uma interface administrativa de escrita nesta fase. Nenhuma telemetria externa é enviada pelo painel.


## 0.2.0

See [upgrade guide](https://github.com/joandson19/unbound-dashboard/blob/main/docs/UPGRADE-0.2.md). Experimental; the existing database is preserved. Hourly history builds over time. Hourly rates are sample means, not exact time-weighted aggregates. No administrative write operations.


## Direct HTTPS / HTTPS direto

[Configuration and security guide](docs/HTTPS.md). SSH tunnel is optional after an administrator enables trusted HTTPS and source ACLs. The default remains loopback-only.


## v0.5.0 clean installation

Clone into `/opt/unbound-dashboard` and run `bash install.sh`. See the installation guide above. Legacy HTTPS instructions apply only to older versions.
