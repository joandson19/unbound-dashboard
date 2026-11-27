# Acesso HTTPS direto / Direct HTTPS access

## Início rápido / Quick start (0.4.2)

Existing installation: configure the local ACL first, then run:

```sh
cd /opt/unbound-dashboard
test -e /etc/nginx/unbound-dashboard-allowed-ips.conf || install -m 640 config/allowed-ips.conf.example /etc/nginx/unbound-dashboard-allowed-ips.conf
nano /etc/nginx/unbound-dashboard-allowed-ips.conf
python3 scripts/configure-https.py --bind 192.0.2.10
```

Substitua o IP de exemplo pelo IP local do servidor. O script gera certificado local com SAN IP, válido por 365 dias, usando OpenSSL existente; porta padrão 8443. Não exige DNS ou Certbot. A lista vazia bloqueia todos os clientes. Certificado e chave são preservados entre execuções. Antes de autenticar, importe apenas o certificado público em um cliente que suporte confiança explícita nesse certificado, verificando o SHA-256 por canal confiável. Se a política do cliente não aceitar certificados locais, use certificado de CA interna ou pública. Não ignore avisos de TLS. A chave privada nunca deve sair do servidor. Certificados locais exigem renovação manual antes do vencimento; certificados existentes não são substituídos automaticamente. --cert e --key continuam opcionais em conjunto para certificado próprio. Firewall não é alterado. 

Replace the example IP with the server's local IP. OpenSSL generates a persistent 365-day local certificate by default. No DNS or Certbot required. Trust the public certificate explicitly after checking its SHA-256 fingerprint via a trusted channel; never bypass TLS warnings or export the private key. If client policy rejects local leaf trust, use a trusted internal or public CA. Renew manually before expiration. Existing certificates are not silently replaced. Optional --cert and --key override local generation.


## Português

### ACL local (v0.4.1)

Copie `config/allowed-ips.conf.example` para `/etc/nginx/unbound-dashboard-allowed-ips.conf` somente se o destino ainda não existir. Edite o arquivo como root: uma diretiva `allow IP;` ou `allow CIDR;` por linha. Não use `allow all` nem prefixos /0. A configuração HTTPS inclui esse arquivo antes de `deny all;`; a senha continua obrigatória. Uma lista vazia bloqueia todo acesso HTTPS. O arquivo real fica fora do Git. Após editar, execute `nginx -t && systemctl reload nginx`. O parâmetro `--allow` é opcional e serve apenas para criar a lista inicial quando não existir. Se já existir, omita `--allow`. O modo dry-run não cria arquivos.


A partir da v0.4.0, o túnel SSH é opcional. O acesso remoto é explicitamente habilitado pelo administrador. O listener local existente permanece disponível. O backend usa exclusivamente socket Unix. Não há alteração no Unbound, Zabbix, DNS ou firewall.

**Pré-requisitos:** painel funcionando, certificado TLS confiável cujo SAN corresponde ao nome ou IP utilizado, chave privada acessível apenas a root/Nginx, IP local do servidor, CIDR da rede administrativa (origem real do navegador). Não use o prefixo dos clientes do resolvedor como ACL administrativa. O certificado pode vir de uma CA interna confiável ou pública; a renovação é responsabilidade do administrador. Não aceite avisos TLS no navegador.

Exemplo ilustrativo (substitua todos os valores pelos reais):

```sh
cd /opt/unbound-dashboard
python3 scripts/configure-https.py --bind 192.0.2.10 --port 8443 \
  --name dns.example.org \
  --cert /etc/ssl/dns/fullchain.pem --key /etc/ssl/dns/privkey.pem --dry-run
```

Revise a configuração e repita sem --dry-run. O script testa o isolamento AF_UNIX em unidade temporária, valida Nginx e restaura o arquivo anterior se a aplicação falhar. Se a verificação de isolamento falhar, não publique o painel. O teste não substitui auditoria do serviço real nem das permissões do socket de controle Unbound.

Acesse https://dns.example.org:8443 com as credenciais já cadastradas. Autorize a porta no firewall existente somente para a origem administrativa, se necessário. Não habilite acesso público irrestrito. A configuração exige senha E ACL. Não disponibilize HTTP Basic por HTTP remoto sem TLS.

Validação: de uma origem permitida, curl com CA confiável deve receber 401 sem credenciais, e 200 em /api/latest com credenciais (use curl -u admin para solicitar senha). De uma origem não permitida, deve receber 403 ou bloqueio de rede. Verifique que a API não escuta TCP, que o certificado é válido e que o Unbound continua ativo.

Rollback: remova somente /etc/nginx/conf.d/unbound-dashboard-https.conf, execute nginx -t e systemctl reload nginx. O acesso local anterior permanece. Não remova certificados compartilhados.

Proxy reverso externo: use TLS e autenticação no ponto de entrada, mantenha o listener de origem restrito e protegido por TLS em trânsito não local. Não confie em X-Forwarded-For de origens arbitrárias. O script não configura proxies externos nem emissão/renovação de certificados.

## English

Since 0.4.1, edit `/etc/nginx/unbound-dashboard-allowed-ips.conf` with one `allow IP;` or `allow CIDR;` per line. Copy the example from `config/allowed-ips.conf.example` only if the local file does not exist. Empty ACL denies all. Never use `allow all` or /0. Run `nginx -t && systemctl reload nginx` after changes. `--allow` is optional for initial creation only; omit it if the file exists. Keep actual addresses out of Git.


Direct HTTPS is opt-in. Provide a specific local bind IP, port, certificate hostname, trusted certificate/key and one or more administrative CIDRs using scripts/configure-https.py (see example above). The existing loopback listener is retained; Unix-socket backend, mandatory password AND source ACL, TLS 1.2/1.3. The script checks a temporary AF_UNIX sandbox and validates Nginx before reload, rolling back on failure. No DNS/firewall changes, no certificate issuance or renewal. Verify TLS, 401 without credentials, 200 with credentials, 403 or network denial from disallowed sources, and no API TCP listener. Do not expose an unrestricted public listener. Remove only the generated HTTPS configuration and reload Nginx to revert.

References:
- https://nginx.org/en/docs/http/ngx_http_access_module.html
- https://nginx.org/en/docs/http/configuring_https_servers.html
- https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html
- https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
