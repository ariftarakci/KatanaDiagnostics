"""Katana kontrol kartı bulucu. Salt okunur.

Her adreste yalnızca TCP bağlantısı dener (5566 ve 80). 5566'ya veri GÖNDERMEZ,
bağlanıp hemen kapatır. 80 açıksa tek bir GET /general_log.txt yapar.
Motor, reset, kalibrasyon veya hareket komutu içermez.

Kullanım (proje kökünde):
  python ag_tara.py                      # bilgisayarın kendi /24 ağlarını tarar
  python ag_tara.py 192.168.1.0/24       # belirli ağ
  python ag_tara.py 10.0.0.0/24 172.16.0.0/24
"""
import ipaddress
import socket
import sys
from concurrent.futures import ThreadPoolExecutor

KNI_PORT = 5566
HTTP_PORT = 80
TIMEOUT = 0.6
MAX_HOSTS = 1024  # yanlışlıkla çok büyük ağ taramayı önler


def local_networks():
    found = set()
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if ip.startswith(('127.', '169.254.')):
                continue
            found.add(ipaddress.ip_network(f'{ip}/24', strict=False))
    except OSError:
        pass
    return sorted(found, key=str)


def is_open(host, port):
    try:
        with socket.create_connection((host, port), timeout=TIMEOUT):
            return True
    except OSError:
        return False


def read_log_head(host):
    # Tek GET isteği, ilk satırlar. Robotun günlüğünü değiştirmez.
    try:
        with socket.create_connection((host, HTTP_PORT), timeout=2) as conn:
            conn.sendall(f'GET /general_log.txt HTTP/1.0\r\nHost: {host}\r\n\r\n'.encode())
            data = b''
            while len(data) < 4096:
                part = conn.recv(1024)
                if not part:
                    break
                data += part
        text = data.decode('latin-1', 'replace')
        if 'controlbox' not in text.lower():
            return None
        return [l for l in text.splitlines() if 'controlbox' in l.lower()][:2]
    except OSError:
        return None


def probe(host):
    kni = is_open(host, KNI_PORT)
    web = is_open(host, HTTP_PORT)
    if not (kni or web):
        return None
    log = read_log_head(host) if web else None
    return host, kni, web, log


def main(args):
    nets = [ipaddress.ip_network(a, strict=False) for a in args] or local_networks()
    if not nets:
        print('Ağ bulunamadı. Ethernet kablosunu ve adresi kontrol edin veya ağı elle verin.')
        return 1
    hosts = [str(h) for n in nets for h in n.hosts()]
    if len(hosts) > MAX_HOSTS:
        print(f'{len(hosts)} adres çok fazla (en çok {MAX_HOSTS}). Daha küçük ağ verin.')
        return 1
    print('Taranıyor:', ', '.join(map(str, nets)), f'({len(hosts)} adres)')
    with ThreadPoolExecutor(64) as pool:
        results = [r for r in pool.map(probe, hosts) if r]
    for host, kni, web, log in results:
        print(f'{host}  KNI 5566: {"açık" if kni else "kapalı"}  HTTP 80: {"açık" if web else "kapalı"}')
        for line in log or []:
            print('   ', line.strip())
    if not results:
        print('Hiçbir adres yanıt vermedi. Robot başka bir ağda olabilir: '
              'arp -a veya Wireshark ile IP\'yi bulun.')
    else:
        print('\nKNI 5566 açık ve günlükte controlbox görünen adres Katana kontrol kartıdır.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
