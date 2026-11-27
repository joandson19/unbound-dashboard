# Instalação — Debian 13 (v0.5.0 experimental)

Em um servidor com Unbound já configurado e ativo:

```bash
apt update
apt install -y git
git clone https://github.com/joandson19/unbound-dashboard.git /opt/unbound-dashboard
cd /opt/unbound-dashboard
bash install.sh
```

Informe IP local, porta (8443), IPs/prefixos administrativos separados por espaço e senha do usuário admin. O instalador verifica acesso do coletor ao unbound-control, instala dependências, configura serviços separados, gera certificado local e um único virtual host HTTPS. Não altera Unbound, firewall ou outros sites. A instalação antiga não é migrada automaticamente.

Acesse o endereço exibido, após confiar no certificado público /etc/unbound-dashboard/tls/cert.pem no cliente e verificar sua impressão digital por canal confiável. Não copie key.pem. Certificado local válido por 365 dias; renovação manual. Não exige DNS, Certbot ou túnel.

## Gestão

- /etc/unbound-dashboard/dashboard.conf: IP e porta.
- /etc/unbound-dashboard/allowed-ips.txt: um IP ou CIDR por linha, comentários com #; sem sintaxe Nginx.
- /etc/unbound-dashboard/htpasswd: autenticação.
- /etc/unbound-dashboard/tls/: certificado e chave.
- /var/lib/unbound-dashboard/history.sqlite: histórico.

Para aplicar alterações na ACL: `python3 /opt/unbound-dashboard/scripts/setup.py apply`. Lista vazia ou inválida é rejeitada, mantendo o listener anterior. Para trocar senha: `htpasswd -B /etc/unbound-dashboard/htpasswd admin`.

Atualizar: `cd /opt/unbound-dashboard && bash update.sh`. Backup SQLite antes do pull; rollback automático do código somente se testes falharem. Remover serviços: `bash uninstall.sh` (preserva dados e configurações).

## Pré-requisitos e limites

O controle local Unbound deve permitir stats_noreset à conta coletora, sem conceder acesso à API. O instalador não altera permissões de controle nem configuração DNS automaticamente; se a verificação falhar, interrompe. O controle Unbound possui poderes administrativos, apesar de o coletor usar comandos de leitura. O teste de isolamento systemd é preliminar, não auditoria completa. Firewall existente deve permitir 8443 apenas da rede administrativa. O site padrão do pacote Nginx pode escutar porta 80; revise a configuração existente. Instalação de ponta a ponta ainda não homologada.

Referências: https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html e https://nginx.org/en/docs/http/ngx_http_access_module.html.
