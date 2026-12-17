"""Katana R-02: single read-only KNI snapshot, no controller initialization."""
import socket
import struct
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

# KNI 4.3.0, address 24. Fixed complete frames, no arbitrary command input.
ECHO = bytes.fromhex('01 18 01 5a 3b 80')
STATUS = bytes.fromhex('01 18 03 4e 01 00 87 61')
POSITION = bytes.fromhex('01 18 03 4e 03 00 e7 60')


def checksum(data):
    value = 0
    for octet in data:
        value ^= octet
        for _ in range(8):
            value = (value >> 1) ^ (0xA001 if value & 1 else 0)
    return value.to_bytes(2, 'big')


def query(conn, frame):
    label, size, expected = {
        ECHO: ('Bağlantı', 3, b'z'),
        STATUS: ('Durum', 15, b'n'),
        POSITION: ('Enkoder', 15, b'n'),
    }[frame]
    data = bytearray()
    try:
        conn.settimeout(3)
        conn.sendall(frame)
        end = time.monotonic() + 3
        while len(data) < size:
            remaining = end - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('Yanıt süresi doldu')
            conn.settimeout(remaining)
            part = conn.recv(size - len(data))
            if not part:
                raise ConnectionError('Bağlantı kapandı')
            data.extend(part)
            if data[:1] != expected:
                raise ValueError('Beklenmeyen yanıt başlığı')
        if checksum(data[:-2]) != data[-2:]:
            raise ValueError('CRC doğrulanamadı')
        return bytes(data[1:-2])
    except (OSError, ValueError) as exc:
        raise ValueError(f'{label} • {exc} • {len(data)}/{size} bayt • {data.hex(" ")}') from exc


def snapshot():
    with socket.create_connection(('192.168.1.9', 5566), timeout=3,
                                  source_address=('192.168.1.100', 0)) as conn:
        query(conn, ECHO)
        flags = query(conn, STATUS)[:6]
        counts = struct.unpack('>6h', query(conn, POSITION))
    return list(zip(flags, counts))


def main():
    import tkinter as tk
    from tkinter import ttk
    root = tk.Tk()
    root.title('Katana V02  •  R-02  /  KNI')
    root.configure(bg='#112639')
    root.geometry('740x485')
    root.minsize(700, 460)

    def line(message, color='#d6e8f2', size=11):
        widget = tk.Label(root, text=message, font=('Segoe UI', size), fg=color,
                          bg='#112639', anchor='w', justify='left', wraplength=665)
        widget.pack(fill='x', padx=22, pady=5)
        return widget

    line('R-02    /    Tek seferlik eksen okuması', '#ffffff', 17)
    line('192.168.1.9   •   TCP 5566   •   Katana ID 24   •   Salt okunur')
    line('Önceki günlükte 1. eksen heartbeat hatası var. Bu ölçüm hareket izni vermez.',
         '#ffcb82')
    table = ttk.Treeview(root, columns=('Eksen', 'Ham durum kodu', 'Enkoder sayımı'),
                         show='headings', height=6)
    for name in table['columns']:
        table.heading(name, text=name)
        table.column(name, anchor='center')
    table.pack(fill='x', padx=22, pady=8)
    line('Değerler kartın raporladığı ham sayılardır. Eski veya geçersiz olabilir.')
    pool = ThreadPoolExecutor(1)

    def read():
        table.delete(*table.get_children())
        button.config(state='disabled')
        info.config(text='Okunuyor…', fg='#d6e8f2')
        job = pool.submit(snapshot)

        def poll():
            if not job.done():
                root.after(100, poll)
                return
            try:
                for index, (flag, count) in enumerate(job.result(), 1):
                    table.insert('', 'end', values=(index, f'{flag} (0x{flag:02X})', count))
                info.config(text=f'Yanıtlar doğrulandı • {datetime.now():%H:%M:%S}', fg='#83e7cf')
            except Exception as exc:
                info.config(text=f'Okuma durdu • {exc}', fg='#ffafa5')
            finally:
                button.config(state='normal')
        poll()

    button = ttk.Button(root, text='Bir kez oku', command=read)
    button.pack(pady=6)
    info = line('Bağlantı kurulmadı. Okuma için düğmeye basın.')
    root.mainloop()
    pool.shutdown(wait=False)


if __name__ == '__main__':
    main()
