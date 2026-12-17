"""Katana R-02: compare two reported slave firmware versions once."""
import socket
import sys
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from V02.Katana_V02 import checksum, receive, error_detail, query, ECHO


def read_version(conn, axis):
    # KNI 4.3.0 CMotBase::recvSFW. Fixed R-02 address 24.
    body = {2: b'V\x02\x20', 1: b'V\x01\x20'}[axis]
    conn.settimeout(3)
    conn.sendall(bytes.fromhex('01 18 03') + body + checksum(body))
    reply = receive(conn, 15, b'v')
    if reply == b'\xc0':
        try:
            detail = error_detail(conn)
        except (OSError, ValueError) as exc:
            detail = f'Ayrıntı okunamadı: {exc}'
        raise ValueError(f'KNI C0: {detail}')
    if not reply[1]:
        raise ValueError(f'Sürüm sorgusu başarısız (geçerlilik 0). Veri: {reply.hex(" ")}')
    return tuple(reply[3:6]), reply.hex(' ')


def compare():
    step = 'Ethernet'
    try:
        with socket.create_connection(('192.168.1.9', 5566), timeout=3,
                                      source_address=('192.168.1.100', 0)) as conn:
            step = 'KNI yankı'
            query(conn, ECHO)
            for axis in (2, 1):
                step = f'Eksen {axis}'
                version, raw = read_version(conn, axis)
                print(f'{step} | Sürüm {".".join(map(str, version))} | Veri {raw}')
                if axis == 2 and version != (2, 0, 2):
                    print('Referans sürüm günlükteki 2.0.2 ile eşleşmedi. Karşılaştırma durdu.')
                    return 1
            if not any(version):
                print('Eksen 1 sürümü sıfır. Günlükle uyumlu. Arızalı parça belirlenemedi.')
            else:
                print('Eksen 1 için sürüm bildirildi. Canlı heartbeat ayrıca doğrulanmalı.')
            return 0
    except (ValueError, OSError) as exc:
        print(f'{step} | Okuma durdu | {exc}')
        return 1


if __name__ == '__main__':
    print('R-02 | Kartın bildirdiği sürümler | Canlı heartbeat testi değildir.')
    sys.exit(compare())
