"""R-02. Bounded, read-only comparison. No KNI driver initialization."""
import argparse
import socket
import struct
import sys
import time
from datetime import datetime
from pathlib import Path
from http.client import HTTPException

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from Katana_V01 import read_robot, parse
from V02.Katana_V02 import ECHO, query, checksum, receive, error_detail

ORDER = (2, 1, 3, 4, 5, 6)


def read_axis(conn, axis, version):
    if axis not in ORDER:
        raise ValueError('Eksen 1-6 olmalı')
    body = bytes([86, axis, 32]) if version else bytes([68, axis])
    conn.settimeout(3)
    conn.sendall(bytes([1, 24, len(body)]) + body + checksum(body))
    data = receive(conn, 15 if version else 10, b'v' if version else b'd')
    if data == bytes([192]):
        try:
            detail = error_detail(conn)
        except (ValueError, OSError) as exc:
            detail = f'Ayrıntı alınamadı: {exc}'
        raise ValueError('KNI C0 • ' + detail)
    if data[1] == 0:
        raise ValueError('Kart geçersiz veri bildirdi: ' + data.hex(' '))
    if version:
        if data[1:3] != body[1:]:
            raise ValueError('V yanıtı R-02 adresiyle uyuşmuyor: ' + data.hex(' '))
        return '.'.join(map(str, data[3:6])), data[6], data[7]
    return struct.unpack('>BhhB', data[2:])


def report(emit, log_only=False):
    step = 'Günlük'
    try:
        fw, rows, alerts, _ = parse(read_robot())
        emit('Kontrol kartı ' + fw)
        for line in alerts:
            emit(line)
        if log_only:
            for axis, firmware, loader, hardware, _ in rows:
                emit(f'E{axis} | Açılış {firmware} | Bootloader {loader} | Donanım {hardware}')
            emit('Yalnızca HTTP günlüğü okundu. KNI sorgusu yapılmadı.')
            return 0
        if fw.upper() != 'V2.2.0':
            raise ValueError('R-02 için beklenen kart sürümü bulunamadı')
        step = 'KNI bağlantısı'
        with socket.create_connection(('192.168.1.9', 5566), timeout=3,
                                      source_address=('192.168.1.100', 0)) as sock:
            step = 'KNI yankı (Z), eksen sorguları henüz başlamadı'
            query(sock, ECHO)
            for axis in ORDER:
                step = f'Eksen {axis} / V'
                ver, kind, sub = read_axis(sock, axis, True)
                boot = rows[axis-1][1]
                note = ' (farklı)' if ver != boot else ''
                emit(f'E{axis} | Açılış {boot} | V {ver}{note} | Tip {kind} | Alt tip {sub}')
                if axis == 2 and ver != '2.0.2':
                    raise ValueError('Eksen 2 referans sürümü uyuşmadı')
                time.sleep(0.2)
                step = f'Eksen {axis} / D'
                flag, pos, speed, pwm = read_axis(sock, axis, False)
                emit(f'E{axis} | Durum 0x{flag:02X} | Sayım {pos} | Ham hız {speed} | Ham PWM {pwm}')
                time.sleep(0.2)
        return 0
    except (ValueError, OSError, HTTPException) as exc:
        emit(f'{step} | Okuma durdu | {exc}')
        return 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--log-only', action='store_true', help='Sadece HTTP günlüğünü oku')
    args = parser.parse_args()
    folder = ROOT / 'kayitlar'
    folder.mkdir(exist_ok=True)
    path = folder / datetime.now().strftime('R02_%Y%m%d_%H%M%S_%f.txt')
    print('Rapor:', path)
    with path.open('x', encoding='utf-8') as out:
        def emit(line):
            print(line, file=out, flush=True)
            print(line, flush=True)
        emit('R-02 V05 • ' + datetime.now().isoformat(timespec='seconds'))
        emit('Salt okunur. Akım, canlı heartbeat ve hareket güvenliği doğrulanmaz.')
        return report(emit, args.log_only)


if __name__ == '__main__':
    sys.exit(main())
