# Instalação experimental em Debian 13

Esta versão é destinada à homologação. Não execute comandos sem revisar o código. O painel não altera a configuração do Unbound e não depende do Zabbix.

## 1. Dependências

No servidor que executa o Unbound (físico, VM ou LXC), como root:

```bash
apt update
apt install git python3 python3-waitress nginx apache2-utils
git clone https://github.com/joandson19/unbound-dashboard.git /opt/unbound-dashboard
cd /opt/unbound-dashboard
python3 -m unittest discover -s tests
unbound-control stats_noreset | head
```

Se já houver Nginx, preserve os sites existentes. Não execute um upgrade geral. Verifique se as porta local 8088 está livre.

## 2. Contas e acesso ao Unbound

```bash
getent group unbound-monitor || groupadd --system unbound-monitor
id unbound-monitor >/dev/null 2>&1 || useradd --system --gid unbound-monitor --no-create-home --shell /usr/sbin/nologin unbound-monitor
id unbound-dashboard >/dev/null 2>&1 || useradd --system --gid unbound-monitor --no-create-home --shell /usr/sbin/nologin unbound-dashboard
install -d -o unbound-monitor -g unbound-monitor -m 0750 /var/lib/unbound-dashboard
runuser -u unbound-monitor -- unbound-control stats_noreset
```

Se o último teste falhar, pare. O acesso ao socket/certificados depende da configuração existente. Conceda acesso apenas à conta coletora, conforme a documentação do Unbound. A interface de controle nativa tem poderes administrativos, mesmo quando o coletor usa apenas comandos de leitura. Não conceda acesso ao usuário da API nem abra a porta de controle na internet. Não adicione a API a grupos administrativos. A conta da API compartilha o grupo de leitura dos dados, não os grupos de controle. Não use chmod 777 nem sudo irrestrito.

## 3. Serviços

```bash
install -m 644 deploy/systemd/*.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now unbound-dashboard-collector
systemctl enable --now unbound-dashboard-api
systemctl status unbound-dashboard-collector unbound-dashboard-api --no-pager
curl --fail --unix-socket /run/unbound-dashboard/api.sock http://localhost/api/latest
```

Se curl não estiver instalado, instale-o ou use wget. O primeiro registro pode demorar alguns segundos. A API usa socket Unix com permissões 0660; o serviço restringe a família de sockets a AF_UNIX. Verifique a aplicação da restrição no ambiente.

## 4. Nginx e autenticação

```bash
htpasswd -c /etc/nginx/unbound-dashboard.htpasswd admin
chown root:www-data /etc/nginx/unbound-dashboard.htpasswd
chmod 640 /etc/nginx/unbound-dashboard.htpasswd
install -m 644 deploy/nginx/unbound-dashboard.conf /etc/nginx/conf.d/unbound-dashboard.conf
nginx -t && systemctl reload nginx
```

Use -c somente na primeira criação do arquivo. Não use senha padrão. O painel escuta em 127.0.0.1:8088, sem exposição externa. Para acessar do computador administrativo, abra um túnel SSH:

```bash
ssh -N -L 8088:127.0.0.1:8088 usuario@servidor-dns
```

Abra http://127.0.0.1:8088 no navegador. Para acesso direto pela rede, configure HTTPS e ACL administrativa no Nginx conforme seu ambiente; não exponha HTTP Basic em texto claro. A configuração padrão não abre portas no firewall.

## 5. Atualização

```bash
cd /opt/unbound-dashboard
git fetch origin
git diff HEAD..origin/main
git rev-parse HEAD
git pull --ff-only
python3 -m unittest discover -s tests
systemctl restart unbound-dashboard-collector unbound-dashboard-api
```

Guarde o commit anterior e faça backup consistente do SQLite com a API de backup antes de atualizar. Revise mudanças nas unidades de serviço e no Nginx separadamente. Para rollback, retorne ao commit conhecido e reinicie apenas os serviços do painel; não apague o histórico. Mudanças de esquema futuras podem exigir restauração do banco.

## 6. Diagnóstico e remoção

```bash
journalctl -u unbound-dashboard-collector -u unbound-dashboard-api -n 50 --no-pager
systemctl show unbound-dashboard-collector unbound-dashboard-api -p MemoryCurrent -p CPUUsageNSec
du -h /var/lib/unbound-dashboard/
```

Para desativar, execute systemctl disable --now unbound-dashboard-collector unbound-dashboard-api, remova somente o arquivo de site do painel, valide nginx -t e recarregue Nginx. Preserve o banco e o código se desejar retornar. Nunca é necessário reiniciar o Unbound para desativar o painel.

## 7. Outros ambientes

O núcleo usa Python, SQLite e um servidor WSGI, sem dependência de systemd ou hipervisor. Execute o coletor e a API em processos separados com contas distintas, monte o diretório do banco persistentemente e configure um proxy autenticado. Docker/Podman ainda não foram homologados; não existe imagem oficial nesta versão. A API não deve receber o socket de controle do Unbound.

## Limitações

Histórico bruto de 24 horas e agregados horários de até 365 dias, parâmetros ativos consultados a cada cinco minutos. Latência acumulada, não latência por intervalo. Reinicializações e amostras faltantes descartam taxas. Sem edição de configuração, testes ativos, gerenciamento RPZ ou integração obrigatória com Zabbix. Limites systemd são tetos, não medições de consumo. O espaço do SQLite deve ser monitorado; retenção não equivale a limite rígido de bytes. A instalação é manual nesta versão inicial.


## 0.2.0

See [upgrade guide](https://github.com/joandson19/unbound-dashboard/blob/main/docs/UPGRADE-0.2.md). Experimental; the existing database is preserved. Hourly history builds over time. Hourly rates are sample means, not exact time-weighted aggregates. No administrative write operations.
