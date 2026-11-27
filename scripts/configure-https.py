#!/usr/bin/env python3
"""Configure an additional authenticated HTTPS listener; no DNS changes."""
import argparse
import ipaddress
import os
from pathlib import Path
import re
import subprocess
import tempfile

TARGET=Path("/etc/nginx/conf.d/unbound-dashboard-https.conf")
BASE=Path("/etc/nginx/conf.d/unbound-dashboard.conf")
API=Path("/run/unbound-dashboard/api.sock")
ACL=Path("/etc/nginx/unbound-dashboard-allowed-ips.conf")

def config(bind, port, name, networks, cert, key):
    listener=f"[{bind}]" if bind.version==6 else str(bind)
    acl=f"    include {ACL};"
    return f"""server {{
    listen {listener}:{port} ssl;
    server_name {name};
    ssl_certificate {cert};
    ssl_certificate_key {key};
    ssl_protocols TLSv1.2 TLSv1.3;
    root /opt/unbound-dashboard/frontend;
    satisfy all;
{acl}
    deny all;
    auth_basic "Unbound Dashboard";
    auth_basic_user_file /etc/nginx/unbound-dashboard.htpasswd;
    add_header X-Content-Type-Options nosniff always;
    add_header Content-Security-Policy "default-src 'self'; object-src 'none'; frame-ancestors 'none'" always;
    add_header Referrer-Policy no-referrer always;
    location / {{ try_files $uri $uri/ =404; }}
    location /api/ {{
        proxy_pass http://unix:/run/unbound-dashboard/api.sock:;
        proxy_set_header Authorization "";
        proxy_read_timeout 5s;
    }}
}}
"""

def run(*args):
    subprocess.run(args,check=True)

def safe_path(value):
    p=Path(value)
    if not p.is_absolute() or not re.fullmatch(r"/[A-Za-z0-9_./-]+",str(p)) or not p.is_file():
        raise ValueError("Certificate/key must be existing absolute paths without spaces")
    return str(p)

def parse_network(value):
    n=ipaddress.ip_network(value,strict=False)
    if n.prefixlen==0 or n.is_unspecified or n.is_multicast:
        raise ValueError("A specific administrative network is required")
    return n

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bind",required=True,type=ipaddress.ip_address)
    p.add_argument("--port",type=int,default=8443)
    p.add_argument("--name",required=True,help="DNS hostname or IP in the TLS certificate")
    p.add_argument("--allow",action="append",default=[],help="Optional initial administrative CIDRs; existing ACL is preserved")
    p.add_argument("--cert",required=True)
    p.add_argument("--key",required=True)
    p.add_argument("--dry-run",action="store_true")
    a=p.parse_args()
    if not 1<=a.port<=65535 or a.bind.is_unspecified or a.bind.is_multicast:
        p.error("Use a specific local address and valid port")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,252}",a.name):
        p.error("Invalid server name (use a DNS name for IPv6)")
    try:
        cert,key=safe_path(a.cert),safe_path(a.key)
        nets=[parse_network(x) for x in a.allow]
    except ValueError as exc: p.error(str(exc))
    body=config(a.bind,a.port,a.name,nets,cert,key)
    if a.dry_run:
        print(body);return
    if os.geteuid()!=0: p.error("Run as root")
    if not BASE.is_file() or not API.is_socket() or not Path("/etc/nginx/unbound-dashboard.htpasswd").is_file():
        p.error("Install and validate the existing dashboard first")
    # Verify that the same systemd sandbox actually prevents TCP sockets.
    # A separate unit with the same restriction is a preflight, not proof
    # of every aspect of the running service's isolation.
    run("systemctl","is-active","--quiet","unbound-dashboard-api")
    restriction=subprocess.check_output(["systemctl","show","unbound-dashboard-api","-p","RestrictAddressFamilies","--value"],text=True)
    if restriction.strip()!="AF_UNIX": p.error("API must restrict socket families to AF_UNIX")
    run("systemd-run","--quiet","--wait","--collect","-p","RestrictAddressFamilies=AF_UNIX","-p","User=unbound-dashboard","/usr/bin/python3","-c",
        "import socket,sys\nfor family in (socket.AF_INET,socket.AF_INET6):\n try:\n  s=socket.socket(family,socket.SOCK_STREAM)\n except OSError:\n  continue\n else:\n  s.close();sys.exit(1)\nsys.exit(0)")
    if not ACL.exists():
        with ACL.open("x") as acl_file:
            acl_file.write("# Administrative IPs and CIDRs; deny all is enforced by the virtual host.\n")
            for net in nets: acl_file.write(f"allow {net};\n")
        ACL.chmod(0o640)
    elif nets:
        p.error("ACL already exists; edit it directly rather than using --allow")
    old=TARGET.read_bytes() if TARGET.exists() else None
    def replace(data):
        with tempfile.NamedTemporaryFile(dir=TARGET.parent,delete=False) as f:
            f.write(data); tmp=Path(f.name)
        tmp.chmod(0o644)
        tmp.replace(TARGET)
    try:
        replace(body.encode())
        run("nginx","-t")
        run("systemctl","reload","nginx")
    except BaseException:
        if old is None: TARGET.unlink(missing_ok=True)
        else: replace(old)
        subprocess.run(["nginx","-t"],check=False)
        subprocess.run(["systemctl","reload","nginx"],check=False)
        raise
    print(f"HTTPS configured: https://{a.name}:{a.port}/")
    print("Verify trusted TLS, allowed client, 401 without credentials, and 403 from a denied client.")
    print("Existing loopback listener retained. Firewall and DNS unchanged.")

if __name__=="__main__":
    main()
