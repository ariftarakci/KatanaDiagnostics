"""R-02 — Salt okunur günlük görüntüleyici. Python 3.11, standart kütüphane."""
import re
import http.client
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

HOST = '192.168.1.9'
LIMIT = 2_000_000

def read_robot():
    c = http.client.HTTPConnection(HOST, 80, timeout=5,
                                   source_address=('192.168.1.100', 0))
    try:
        c.request('GET', '/general_log.txt', headers={'Connection':'close'})
        r = c.getresponse()
        if r.status != 200:
            raise ValueError(f'HTTP {r.status}')
        return r.read(LIMIT + 1)
    finally:
        c.close()

def parse(data):
    if len(data) > LIMIT:
        raise ValueError('Dosya 2 MB sınırını aşıyor.')
    raw = data.decode('utf-8-sig', errors='replace').replace('\r','')
    s = re.split(r'(?im)^\s*starting controlbox\s*$', raw)[-1]
    m = re.search(r'(?i)controlbox (?:firmware|version)\s*:?\s*(V?[\d.]+)', s)
    if not m:
        raise ValueError('Kontrol kartı sürümü bulunamadı. Günlük biçimini kontrol et.')
    def versions(label):
        row = re.search(r'(?im)^[ \t]*'+label+r'[ \t]*:[ \t]*(.*)$',s)
        parts = [v.strip() for v in row[1].split('|')] if row else []
        return parts if len(parts)==6 else ['—']*6
    rows=[]
    for i, vals in enumerate(zip(*(versions(k) for k in ('firmware','bootloader','hardware'))),1):
        fault = re.search(rf'(?i)axis\s+{i}\s+has no heartbeat|heartbeat error\s*\(axis\s+{i}\)',s)
        status = 'Heartbeat hatası' if fault else 'Canlı durum bilinmiyor'
        rows.append((i,*vals,status))
    alerts = [l.strip() for l in s.splitlines() if re.search('warning|error|fail|no heartbeat|fault|CAN_BUS_ERR|CAN EMERGENCY|no longer receiving heartbeat|InstantStop',l,re.I)]
    return m[1],rows,alerts,raw

def main():
    import tkinter as tk
    from tkinter import ttk, filedialog
    from tkinter.scrolledtext import ScrolledText
    root=tk.Tk()
    root.title('Katana V01  |  Günlük inceleme')
    root.geometry('900x660')
    root.minsize(780,550)
    root.configure(bg='#102839')
    def label(txt,size,color):
        w=tk.Label(root,text=txt,bg='#102839',fg=color,font=('Segoe UI',size),anchor='w')
        w.pack(fill='x',padx=20,pady=4)
        return w
    label('KATANA    /    R-02     •     Salt okunur',17,'white')
    label('Son açılış kaydı gösterilir. Canlı eksen durumu ve hareket izni doğrulanmaz.',10,'#b4dce5')
    bar=ttk.Frame(root)
    bar.pack(fill='x',padx=20,pady=8)
    info=label('Bağlantı kurulmadı. Robot günlüğünü oku veya kayıtlı bir dosya aç.',10,'#78edda')
    table=ttk.Treeview(root,columns=('Eksen','Firmware','Bootloader','Donanım','Günlük bulgusu'),show='headings',height=6)
    for k in table['columns']:
        table.heading(k,text=k)
        table.column(k,width=220 if k=='Günlük bulgusu' else 110,anchor='center')
    table.tag_configure('fault',background='#ffe2db',foreground='#8d251b')
    table.pack(fill='x',padx=20,pady=6)
    label('Uyarılar ve tam günlük',11,'white')
    box=ScrolledText(root,bg='#081c2a',fg='#e2edf1',font=('Consolas',10),wrap='word',state='disabled')
    box.pack(expand=True,fill='both',padx=20,pady=(0,16))
    pool=ThreadPoolExecutor(1)
    def display(t):
        box.config(state='normal')
        box.delete('1.0','end')
        box.insert('1.0',t)
        box.config(state='disabled')
    def start(local=False):
        f=filedialog.askopenfilename() if local else None
        if local and not f: return
        for b in buttons: b.config(state='disabled')
        table.delete(*table.get_children())
        display('')
        info.config(text='Okunuyor…',fg='#78edda')
        def work():
            if f:
                with open(f,'rb') as fp: return parse(fp.read(LIMIT+1))
            return parse(read_robot())
        job=pool.submit(work)
        def check():
            if not job.done():
                root.after(100,check)
                return
            try:
                ver,rows,alerts,raw=job.result()
                source='Dosya • '+Path(f).name if f else 'HTTP • '+HOST
                info.config(text=f'{source}     |     Kart {ver}     |     Okuma {datetime.now():%H:%M:%S}')
                for row in rows:
                    table.insert('','end',values=row,tags=('fault',) if 'hatası' in row[-1] else ())
                display('\n'.join(alerts or ['Tanımlı hata ifadesi bulunamadı.'])+'\n\n--- TAM GÜNLÜK ---\n'+raw)
            except Exception as e:
                info.config(text='Okuma başarısız. Aşağıdaki ayrıntıya bak.',fg='#ffb39f')
                display(str(e)+'\n\nDoğrudan Ethernet bağlantısını ve PC adresini (192.168.1.100) kontrol et.')
            finally:
                for b in buttons: b.config(state='normal')
        check()
    buttons=[ttk.Button(bar,text='Robot günlüğünü oku',command=start),
             ttk.Button(bar,text='Dosya aç',command=lambda:start(True))]
    for b in buttons: b.pack(side='left',padx=4,pady=4)
    root.mainloop()
    pool.shutdown(wait=False)

if __name__=='__main__':
    main()
