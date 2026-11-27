"""Single configuration source for clean installations."""
import ipaddress, json, os, pathlib, subprocess, sys, tempfile
ROOT=pathlib.Path("/etc/unbound-dashboard")
SITE=pathlib.Path("/etc/nginx/conf.d/unbound-dashboard.conf")
def run(*args):
    subprocess.run(args,check=True)
def networks(raw):
    result=[]
    for line in raw.splitlines():
        line=line.partition("#")[0].strip()
        if not line: continue
        n=ipaddress.ip_network(line,strict=False)
        if n.prefixlen==0 or n.is_multicast: raise ValueError("Invalid administrative network: "+line)
        result.append(str(n))
    if not result: raise ValueError("At least one administrative IP/CIDR required")
    return list(dict.fromkeys(result))
def write(path,data,mode=0o640):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode()); tmp=pathlib.Path(f.name)
    tmp.chmod(mode);tmp.replace(path)
def settings(bind,port):
    ip=ipaddress.ip_address(bind)
    port=int(port)
    if ip.is_unspecified or ip.is_multicast or ip.is_loopback or not 1<=port<=65535: raise ValueError("Use a specific non-loopback IP and valid port")
    return ip,port
def render(ip,port,acl):
    listener=f"[{ip}]" if ip.version==6 else str(ip)
    rules="\n".join("    allow "+n+";" for n in acl)
    return f"""server {{
    listen {listener}:{port} ssl;
    server_name _;
    ssl_certificate {ROOT}/tls/cert.pem;
    ssl_certificate_key {ROOT}/tls/key.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    root /opt/unbound-dashboard/frontend;
    satisfy all;
{rules}
    deny all;
    auth_basic "Unbound Dashboard";
    auth_basic_user_file {ROOT}/htpasswd;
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
def apply():
    conf=json.loads((ROOT/"dashboard.conf").read_text())
    ip,port=settings(conf["bind"],conf["port"])
    acl=networks((ROOT/"allowed-ips.txt").read_text())
    tls=ROOT/"tls";tls.mkdir(mode=0o700,exist_ok=True)
    cert,key=tls/"cert.pem",tls/"key.pem"
    if not cert.exists() and not key.exists():
        with tempfile.TemporaryDirectory(dir=tls) as d:
            c,k=pathlib.Path(d)/"cert.pem",pathlib.Path(d)/"key.pem"
            run("openssl","req","-x509","-newkey","rsa:2048","-noenc","-sha256","-days","365","-subj",f"/CN={ip}","-addext",f"subjectAltName=IP:{ip}","-addext","basicConstraints=critical,CA:FALSE","-addext","extendedKeyUsage=serverAuth","-keyout",str(k),"-out",str(c))
            k.chmod(0o600);c.chmod(0o644);k.replace(key);c.replace(cert)
    if not cert.is_file() or not key.is_file(): raise ValueError("Incomplete TLS pair")
    run("openssl","verify","-CAfile",str(cert),"-verify_ip",str(ip),str(cert))
    old=SITE.read_text() if SITE.exists() else None
    try:
        write(SITE,render(ip,port,acl),0o644)
        run("nginx","-t");run("systemctl","reload","nginx")
    except BaseException:
        if old is None: SITE.unlink(missing_ok=True)
        else: write(SITE,old,0o644)
        if subprocess.run(["nginx","-t"]).returncode==0: subprocess.run(["systemctl","reload","nginx"])
        raise
    host=f"[{ip}]" if ip.version==6 else str(ip)
    print(f"https://{host}:{port}/")
    run("openssl","x509","-in",str(cert),"-noout","-fingerprint","-sha256")
    print("Trust the public certificate on your client before logging in; never export key.pem.")
def main():
    if os.geteuid()!=0: raise ValueError("Run as root")
    cmd=sys.argv[1]
    if cmd=="init":
        ip,port=settings(*sys.argv[2:])
        write(ROOT/"dashboard.conf",json.dumps({"bind":str(ip),"port":port},indent=2)+"\n")
    elif cmd=="acl":
        write(ROOT/"allowed-ips.txt","\n".join(networks("\n".join(sys.argv[2].split())))+"\n")
    elif cmd=="apply": apply()
    else: raise ValueError("Expected init, acl or apply")
if __name__=="__main__":
    try: main()
    except (ValueError,OSError,subprocess.CalledProcessError,KeyError,IndexError) as e: sys.exit(str(e))
