"""R-02, beş ölçümlük salt okunur izleme."""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from V02.Katana_V02 import snapshot

LIMIT = 5
LABELS = {1: 'Varsayılan / sınır (sürüme bağlı)', 8: 'Hedefte / tutma bildirimi',
          40: 'Çarpışma bildirimi', 128: 'Geçersiz veri'}


def summarize(samples):
    rows = []
    for i, column in enumerate(zip(*samples), 1):
        flags, values = zip(*column)
        flag = flags[-1]
        description = LABELS.get(flag, 'Yorumlanmadı')
        if i == 1:
            description = 'Önceki heartbeat hatası • teyitsiz'
        changes = sum(a != b for a, b in zip(flags, flags[1:]))
        rows.append((i, f'0x{flag:02X}', description, values[-1],
                     max(values) - min(values), changes))
    return rows


def record(path, samples, error=''):
    with path.open('a', newline='', encoding='utf-8-sig') as out:
        writer = csv.writer(out, delimiter=';')
        if not out.tell():
            writer.writerow(['Zaman','Ölçüm','Eksen','Kod','Ham sayım','Hata'])
        stamp = datetime.now().isoformat(timespec='milliseconds')
        if error:
            writer.writerow([stamp,len(samples)+1,'','','','Hata • '+error])
        else:
            for i, (flag, count) in enumerate(samples[-1], 1):
                writer.writerow([stamp,len(samples),i,f'0x{flag:02X}',count,''])


def main():
    import tkinter as tk
    from tkinter import ttk
    win = tk.Tk()
    win.title('Katana V03   •   R-02   /   Salt okunur')
    win.geometry('940x650')
    win.minsize(850,590)
    bg = '#112639'
    win.configure(bg=bg)
    def line(title, color='#d6e8f2', size=11):
        lab = tk.Label(win, text=title, bg=bg, fg=color, font=('Segoe UI',size),
                       anchor='w', justify='left', wraplength=795)
        lab.pack(fill='x', padx=22, pady=4)
        return lab

    line('R-02   /   Eksen izleme     •     192.168.1.9', '#ffffff', 16)
    line('Eksen 1 için önceki günlükte heartbeat hatası var. Canlı heartbeat ölçülmüyor.',
         '#ffcb82')
    line('Kodlar kartın bildirimidir. Sabit sayım, sensörün güncelliğini veya hareket iznini kanıtlamaz.')
    columns = ('Eksen','Kod','KNI yorumu','Son sayım','Maks − min','Kod değişimi')
    grid = ttk.Treeview(win, columns=columns, show='headings', height=6)
    for title,width in zip(columns,(65,65,300,100,100,120)):
        grid.heading(title,text=title)
        grid.column(title,width=width,anchor='center')
    grid.tag_configure('alert',background='#ffe0da',foreground='#912b20')
    grid.pack(fill='x',padx=22,pady=8)
    line('İlk okumaya göre ham sayım farkı   /   Her satır ayrı ölçeklidir', '#86e7d3')
    chart = tk.Canvas(win,height=175,bg='#091d2c',highlightthickness=0)
    chart.pack(fill='both',expand=True,padx=22)
    controls = tk.Frame(win,bg=bg)
    controls.pack(pady=7)
    status = line('Bekliyor. Başlatıldığında 5 saniye arayla 5 okuma yapılır.')
    log = line('Kayıtlar proje klasöründeki kayitlar dizinine yazılır.',size=9)
    pool = ThreadPoolExecutor(1)
    samples = []
    running = False
    timer = None
    path = None

    def draw(event=None):
        chart.delete('all')
        if not samples:
            return
        w, h = chart.winfo_width(), chart.winfo_height()/6
        for i in range(6):
            vals = [s[i][1]-samples[0][i][1] for s in samples]
            scale = max(1,max(map(abs,vals)))
            y = (i+.5)*h
            chart.create_text(28,y,text=f'E{i+1}',fill='white')
            chart.create_line(65,y,w-100,y,fill='#355164')
            color = '#ffb087' if i==0 else '#70dbcf'
            last = None
            for j,v in enumerate(vals):
                x,yy = 65+j*(w-165)/(LIMIT-1), y-v*.36*h/scale
                if last:
                    chart.create_line(*last,x,yy,fill=color,width=2)
                chart.create_oval(x-3,yy-3,x+3,yy+3,fill=color)
                last = (x,yy)
            chart.create_text(w-48,y,text=f'{vals[-1]:+d}',fill=color)
    chart.bind('<Configure>',draw)

    def finish(message):
        nonlocal running
        running = False
        begin.config(state='normal')
        stop.config(state='disabled')
        status.config(text=message)

    def halt():
        nonlocal running
        running = False
        stop.config(state='disabled')
        if timer is not None:
            win.after_cancel(timer)
            finish('Durduruldu. Tabloda son başarılı ölçüm var.')
        else:
            status.config(text='Devam eden okuma bitince duracak.')

    def read():
        nonlocal timer
        timer = None
        job = pool.submit(snapshot)
        def check():
            nonlocal timer
            if not job.done():
                win.after(100,check)
                return
            try:
                sample = job.result()
            except Exception as exc:
                message = str(exc) or type(exc).__name__
                try:
                    record(path,samples,message)
                except OSError as err:
                    log.config(text=f'Kayıt hatası • {err}')
                finish('Okuma durdu. Önceki satırlar güncel olmayabilir. '+message)
                return
            samples.append(sample)
            grid.delete(*grid.get_children())
            for row in summarize(samples):
                grid.insert('','end',values=row,tags=('alert',) if row[0]==1 or row[1] in ('0x28','0x80') else ())
            draw()
            try:
                record(path,samples)
            except OSError as err:
                finish(f'Kayıt hatası • {err}')
                return
            info = f'{len(samples)}/5   •   Son yanıt {datetime.now():%H:%M:%S}'
            if not running or len(samples)>=LIMIT:
                finish(info+'   •   '+('Tamamlandı' if len(samples)==LIMIT else 'Durduruldu'))
            else:
                status.config(text=info+'   •   Sonraki okuma 5 saniye sonra')
                timer = win.after(5000,read)
        check()

    def start():
        nonlocal running,path
        path = ROOT/'kayitlar'/datetime.now().strftime('R02_%Y%m%d_%H%M%S_%f.csv')
        try:
            path.parent.mkdir(exist_ok=True)
        except OSError as err:
            status.config(text=str(err))
            return
        log.config(text=str(path))
        samples.clear()
        grid.delete(*grid.get_children())
        draw()
        running = True
        begin.config(state='disabled')
        stop.config(state='normal')
        status.config(text='Okunuyor…')
        read()

    begin = ttk.Button(controls,text='5 ölçüm başlat',command=start)
    stop = ttk.Button(controls,text='Okumayı durdur',command=halt,state='disabled')
    for button in (begin,stop):
        button.pack(side='left',padx=5)
    win.mainloop()
    pool.shutdown(wait=False)


if __name__ == '__main__':
    main()
