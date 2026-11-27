# Acesso HTTPS direto / Direct HTTPS access

## Português

A partir da v0.4.0, o túnel SSH é opcional. O acesso remoto é explicitamente habilitado pelo administrador. O listener local existente permanece disponível. O backend usa exclusivamente socket Unix. Não há alteração no Unbound, Zabbix, DNS ou firewall.

**Pré-requisitos:** painel funcionando, certificado TLS confiável cujo SAN corresponde ao nome ou IP utilizado, chave privada acessível apenas a root/Nginx, IP local do servidor, CIDR da rede administrativa (origem real do navegador). Não use o prefixo dos clientes do resolvedor como ACL administrativa. O certificado pode vir de uma CA interna confiável ou pública; a renovação é responsabilidade do administrador. Não aceite avisos TLS no navegador.

Exemplo ilustrativo (substitua todos os valores pelos reais):

```sh
cd /opt/unbound-dashboard
python3 scripts/configure-https.py --bind 192.0.2.10 --port 8443 \
  --name dns.example.org --allow 198.51.100.25/32 \
  --cert /etc/ssl/dns/fullchain.pem --key /etc/ssl/dns/privkey.pem --dry-run
```

Revise a configuração e repita sem --dry-run. O script testa o isolamento AF_UNIX em unidade temporária, valida Nginx e restaura o arquivo anterior se a aplicação falhar. Se a verificação de isolamento falhar, não publique o painel. O teste não substitui auditoria do serviço real nem das permissões do socket de controle Unbound.

Acesse https://dns.example.org:8443 com as credenciais já cadastradas. Autorize a porta no firewall existente somente para a origem administrativa, se necessário. Não habilite acesso público irrestrito. A configuração exige senha E ACL. Não disponibilize HTTP Basic por HTTP remoto sem TLS.

Validação: de uma origem permitida, curl com CA confiável deve receber 401 sem credenciais, e 200 em /api/latest com credenciais (use curl -u admin para solicitar senha). De uma origem não permitida, deve receber 403 ou bloqueio de rede. Verifique que a API não escuta TCP, que o certificado é válido e que o Unbound continua ativo.

Rollback: remova somente /etc/nginx/conf.d/unbound-dashboard-https.conf, execute nginx -t e systemctl reload nginx. O acesso local anterior permanece. Não remova certificados compartilhados.

Proxy reverso externo: use TLS e autenticação no ponto de entrada, mantenha o listener de origem restrito e protegido por TLS em trânsito não local. Não confie em X-Forwarded-For de origens arbitrárias. O script não configura proxies externos nem emissão/renovação de certificados.

## English

Direct HTTPS is opt-in. Provide a specific local bind IP, port, certificate hostname, trusted certificate/key and one or more administrative CIDRs using scripts/configure-https.py (see example above). The existing loopback listener is retained; Unix-socket backend, mandatory password AND source ACL, TLS 1.2/1.3. The script checks a temporary AF_UNIX sandbox and validates Nginx before reload, rolling back on failure. No DNS/firewall changes, no certificate issuance or renewal. Verify TLS, 401 without credentials, 200 with credentials, 403 or network denial from disallowed sources, and no API TCP listener. Do not expose an unrestricted public listener. Remove only the generated HTTPS configuration and reload Nginx to revert.

References:
- https://nginx.org/en/docs/http/ngx_http_access_module.html
- https://nginx.org/en/docs/http/configuring_https_servers.html
- https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html
- https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
