#!/usr/bin/env python3
"""V483-4: cekilen VM loglarini yapilandirilmis rapora donustur.
Sorular:
  1) inject stack nereden gidiyor? (A1 STACK kareleri)
  2) DllMain calisti mi? (A3 ref yukleme)
  3) kosu nerede? (CRASH eip=modul!RVA tablosu + MENU-LOG API profili)
  4) crash veren fonksiyonlar kac kez iptal edildi? (IPTAL/KARA)
  5) anti-kapanis kanitlari (GUARD engelleri)
Cikti: work/vm_logs/rapor.md + konsol ozeti
"""
import os, re, sys, json
from collections import Counter, defaultdict

D = '/home/z/my-project/work/vm_logs'

def dosyalar(onEk):
    return sorted(f for f in os.listdir(D) if f.startswith(onEk))

def satirlar(ad):
    p = os.path.join(D, ad)
    if not os.path.exists(p):
        return []
    return open(p, encoding='utf-8', errors='replace').read().splitlines()

SATIR = re.compile(r'^(\d\d:\d\d:\d\d\.\d\d\d) \[T([0-9A-Fa-f]+)\] (\S+) (.*)$')

def ayristir(ad):
    out = []
    for s in satirlar(ad):
        m = SATIR.match(s)
        if m:
            out.append((m.group(1), m.group(2), m.group(3), m.group(4)))
    return out

rapor = []
def P(s=''):
    rapor.append(s)
    print(s)

P('# V483 VM Deney Raporu — inject + kalkan (A6 crash-guard)')
P()

# ---------- FAZ-1 ----------
f1 = dosyalar('faz1_')
if f1:
    P('## FAZ-1 YALIN (kalkansiz kontrol grubu)')
    sonuc = json.load(open(f'{D}/faz1_sonuc.json')) if os.path.exists(f'{D}/faz1_sonuc.json') else {}
    P(f"host yasiyor: {sonuc.get('yasiyor')}")
    for ad in f1:
        ls = ayristir(ad)
        for _, tid, st, msj in ls:
            if st in ('S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'OZET'):
                P(f'  [{st}] {msj[:150]}')
    P()

# ---------- FAZ-2 ----------
f2k = [f for f in dosyalar('faz2_') if 'kalkan_' in f and f.endswith('.log')]
if f2k:
    P('## FAZ-2 TAM (kalkanli)')
    kayit = ayristir(f2k[0])
    P(f"kayit sayisi: {len(kayit)} ({f2k[0]})")
    P()

    # 1) inject stack
    P('### 1) Inject stack kaynagi (A1)')
    stack_i = [i for i, r in enumerate(kayit) if r[2] == 'STACK']
    for i in stack_i[:2]:
        baslik = kayit[i][3]
        P(f'  {baslik[:120]}')
        j = i + 1
        while j < len(kayit) and kayit[j][2] == 'STACK':
            P(f'    {kayit[j][3][:120]}')
            j += 1
    P()

    # 2) DllMain durumu
    P('### 2) DllMain / hedef yukleme (A3)')
    for _, tid, st, msj in kayit:
        if st in ('A2', 'A2-cfg', 'A3', 'A6', 'KANCA'):
            P(f'  [{st}] {msj[:150]}')
    P()

    # 3) crash tablosu
    P('### 3) Crash noktalari — "kosu nerede" (modul!RVA x sayi)')
    crash = Counter(); tur = {}; hedef = {}
    for _, tid, st, msj in kayit:
        m = re.match(r'kod=(\w+) (\w+) eip=(\S+) hedefAdres=(\w+)', msj)
        if st == 'CRASH' and m:
            anahtar = (m.group(3), m.group(2))
            crash[anahtar] += 1
            tur[anahtar] = m.group(1)
            hedef[anahtar] = m.group(4)
    for (eip, erisim), sayi in crash.most_common(20):
        P(f'  {eip:<45} {erisim:<10} x{sayi:<5} hedefAdres={hedef[(eip, erisim)]}')
    P(f'  TOPLAM crash olayi: {sum(crash.values())}')
    P()

    # 4) iptal sayisi
    P('### 4) Crash veren fonksiyonlarin iptali (IPTAL)')
    iptal = [r for r in kayit if r[2] == 'IPTAL']
    P(f'  iptal edilen fonksiyon cagrisi: {len(iptal)}')
    for r in iptal[:10]:
        P(f'    {r[3][:150]}')
    P()

    # 5) MENU-LOG profili
    P('### 5) Menu calisma profili (MENU-LOG)')
    ll = Counter(); gpa = Counter()
    for _, tid, st, msj in kayit:
        if st == 'MENU-LOG':
            m = re.search(r'LoadLibrary[AW]\("([^"]+)"\)', msj)
            if m: ll[m.group(1)] += 1
            m = re.search(r'GetProcAddress\("([^"]+)"\)', msj)
            if m: gpa[m.group(1)] += 1
    P(f'  LoadLibrary cagrilari (modul x sayi): {dict(ll.most_common(15))}')
    P(f'  GetProcAddress isimleri (ilk 20): {list(gpa.keys())[:20]}')
    P(f'  toplam GPA cagrisi: {sum(gpa.values())}, benzersiz: {len(gpa)}')
    P()

    # 6) GUARD kanitlari
    P('### 6) Anti-kapanis kanitlari (GUARD)')
    gu = [r for r in kayit if r[2] == 'GUARD']
    P(f'  engellenen olay: {len(gu)}')
    for r in gu[:12]:
        P(f'    {r[3][:150]}')
    P()

    # 7) son DURUM
    P('### 7) Son kalp atisi (DURUM)')
    durumlar = [r for r in kayit if r[2] == 'DURUM']
    if durumlar:
        P(f'  {durumlar[-1][3][:250]}')
    P()

# ---------- kara liste ----------
kara = os.path.join(D, 'kalkan_kara.txt')
if os.path.exists(kara):
    P('## KARA LISTE (kalici crash noktalari)')
    P('```')
    P(open(kara, encoding='utf-8', errors='replace').read().strip())
    P('```')
    P()

open(f'{D}/rapor.md', 'w').write('\n'.join(rapor))
print()
print(f'=== RAPOR: {D}/rapor.md ===')
