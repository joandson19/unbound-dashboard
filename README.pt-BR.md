# Unbound Dashboard

Painel web leve e autohospedado para monitoramento do Unbound DNS Resolver. GPL-3.0. Versão experimental 0.1.0.

- Coleta a cada 10 segundos via stats_noreset, sem zerar contadores.
- Histórico SQLite local de 24 horas, gráfico QPS de uma hora.
- Cache, SERVFAIL, DNSSEC, RPZ NXDOMAIN, requestlist e parâmetros ativos.
- Interface responsiva, português/inglês (parcial), tema automático, sem CDN.
- API somente leitura, autenticação Nginx, contas separadas.
- Sem Zabbix, NTP ou nftables como dependências.

[Manual de instalação em português](docs/INSTALL.pt-BR.md) | [Roadmap](ROADMAP.md) | [Contribuições](CONTRIBUTING.md) | [Segurança](SECURITY.md)

Ainda não homologado em produção. Não é uma interface administrativa de escrita nesta fase. Nenhuma telemetria externa é enviada pelo painel.
