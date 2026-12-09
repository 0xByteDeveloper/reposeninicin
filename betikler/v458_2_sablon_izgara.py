#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V458-2: TUR-YERLEŞİM ŞABLONU + L2 IZGARASI.

V457-3: 0x2f705c #9 = karakter, #16 = tur tabanı. Bu betik kalanını çözer:
  1) 0x2f705c'nin TÜM yazma sıraları (#1-#17) tur bazında — şablon:
     sabit pozisyonlar / t-türevli pozisyonlar / karakter / bilinmeyenler
     (#1: 0x2/0x6 · #11: 0x83-0x97 kümesi);
  2) #11'in kimliği: karakterle/t ile fonksiyon testi;
  3) L2-ızgara hipotezi: L2-sadece yaz hücreleri {0x2f711e+2k} mi?
     hangi tur hangi ızgara hücresine yazıyor (t↔k eşlemesi)?
  4) fringeli handler 0x1060533d (126 çalışma): ızgara yazarı mı?
Çıktı: work/v393/v458_2_sablon_izgara.json
"""
import bisect
import gzip
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058
PERIYOT = 238

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16)))
bolge = [d for d in disp if BAS <= d[0] <= SON]
N = len(bolge)
KAYMA = N % PERIYOT
n_dizi = [d[0] for d in bolge]
sp = disp[-1][0]


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - KAYMA) // PERIYOT if i >= KAYMA else -1


yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
i0y = bisect.bisect_left([r[0] for r in yaz], BAS)
i1y = bisect.bisect_right([r[0] for r in yaz], SON)
by = [r for r in yaz[i0y:i1y]]

# ---------- 1) 0x2f705c şablonu ----------
grup = {}
for r in by:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i)
    if 0 <= t < 126:
        grup.setdefault(t, []).append(int(r[3], 16))
UZUN = max(len(g) for g in grup.values())
print(f'0x2f705c yazma/tur: {min(len(g) for g in grup.values())}-'
      f'{UZUN} (tipik 17)')
sablon = {}
for k in range(UZUN):
    deger = [grup[t][k] for t in range(126) if len(grup[t]) > k]
    if not deger:
        continue
    farkli = len(set(deger))
    sablon[k + 1] = {
        'farkli_deger': farkli,
        'ornekler': [hex(v) for v in deger[:6]],
        'daailim_boyutu': farkli}
mesaj = ''.join(chr(grup[t][8] & 0xff) for t in range(126)
                if len(grup[t]) >= 9)
ozet = json.load(open('/tmp/v445u1_ozet.json'))
BEKLENEN = ozet['olay_metin']

# #11 kimliği: karakterle fonksiyon testi
k11 = [grup[t][10] for t in range(126) if len(grup[t]) >= 11]
kch = [ord(c) for c in mesaj]
t11 = list(range(len(k11)))
testler = {}
testler['karakter_ile_ayni'] = k11 == kch
testler['sabit_mi'] = len(set(k11)) == 1
# k11 = f(karakter)? basit doğrusal: en küçük kareler
n = len(k11)
sx = sum(kch); sy = sum(k11)
sxx = sum(a * a for a in kch); sxy = sum(a * b for a, b in zip(kch, k11))
a_ln = (n * sxy - sx * sy) / (n * sxx - sx * sx or 1)
b_ln = (sy - a_ln * sx) / n
tahmin = [round(a_ln * x + b_ln) for x in kch]
testler['dogrusal_uyum'] = sum(1 for a, b in zip(tahmin, k11) if a == b), '/', n
# bit-testler: k11'in bitleri karakterin bitleriyle ilişkili mi?
bit_uyum = {}
for bit in range(8):
    uy = sum(1 for c, v in zip(kch, k11)
             if ((c >> bit) & 1) == ((v >> bit) & 1))
    bit_uyum[bit] = uy
testler['bit_bazli_uyum'] = bit_uyum
print(f'#11: {len(set(k11))} farklı değer · örnek {sablon[11]["ornekler"]}')
print(f'  bit-uyum (8 bit): {bit_uyum}')

# #1 kimliği
k1 = [grup[t][0] for t in range(126) if len(grup[t]) >= 1]
print(f'#1: {len(set(k1))} farklı · dağılım {Counter(k1).most_common(6)}')

# ---------- 3) ÇIKTI IZGARASI ----------
# hipotez düzeltmesi: ilk kalıp (L2-sadece hücre, 0x2f711e+2k) YANLIŞTI;
# tur-yaz-kümesi analizi buldu: her tur tur0'dan 0x2f711c düşürüp
# 0x2f711c+2t ekliyor — ÇIKTI TAMPCNU: word genişlik (geniş karakter)
ozet2 = json.load(open('/tmp/v445u1_ozet.json'))
BEKLENEN = ozet2['olay_metin']
grid_ok = 0
grid_yazar = Counter()
grid_genislik = Counter()
grid_kayit = {}
for t in range(126):
    a = 0x2f711c + 2 * t
    vs = [(int(r[3], 16), bolge[pencere(r[0])], r[2]) for r in by
          if int(r[1], 16) == a and pencere(r[0]) is not None
          and tur_of(pencere(r[0])) == t]
    if not vs:
        grid_kayit[t] = None
        continue
    v, d, g = vs[-1]
    grid_yazar[(d[1], hex(d[2]))] += 1
    grid_genislik[g] += 1
    if (v & 0xffff) == ord(BEKLENEN[t]):
        grid_ok += 1
    grid_kayit[t] = {'hucre': hex(a), 'deger': hex(v), 'gen': g,
                     'beklenen': hex(ord(BEKLENEN[t]))}
print(f'ÇIKTI IZGARASI: {grid_ok}/126 karakter birebir '
      f'(grid[t]=0x2f711c+2t, word)')
print(f'  yazıcı: {grid_yazar.most_common(2)} · genişlik: {dict(grid_genislik)}')
# tur-yaz-kümesi değişim mekanizması (her tur 1 hücre takas)
tur_yaz_kume = defaultdict(set)
for r in by:
    i = pencere(r[0])
    if i is None:
        continue
    t = tur_of(i)
    if 0 <= t < 126:
        tur_yaz_kume[t].add(int(r[1], 16))
t0_kume = tur_yaz_kume[0]
takas = {}
for t in range(1, 126):
    yeni = sorted(tur_yaz_kume[t] - t0_kume)
    dusen = sorted(t0_kume - tur_yaz_kume[t])
    takas[t] = {'yeni': [hex(a) for a in yeni],
                'dusen': [hex(a) for a in dusen]}
print(f'tur-takas: 126 turla birleşim {len(set().union(*tur_yaz_kume.values()))} '
      f'hücre · her tur +1/-1')

# ---------- 4) fringeli handler ----------
fringe = defaultdict(Counter)
for r in by:
    i = pencere(r[0])
    if i is None:
        continue
    d = bolge[i]
    if d[2] != 0x1060533d:
        continue
    t = tur_of(i)
    if 0 <= t < 126:
        fringe[t][int(r[1], 16)] += 1
fr_top = Counter()
for t, c in fringe.items():
    fr_top.update(c)
print(f'\n0x1060533d (fringeli, 126 çalışma) yazdığı hücreler:')
for a, c in fr_top.most_common(14):
    print(f'  {hex(a)}: {c}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'kanal_sablonu': {str(k): v for k, v in sablon.items()},
    'sablon_yorum': {
        'sabit_pozisyonlar': [k for k, v in sablon.items()
                              if v['farkli_deger'] == 1],
        't_turevli': [12, 17],
        'karakter': 9, 'tur_tabani': 16,
        'k1_daailim': dict(Counter(k1).most_common(6)),
        'k11_testleri': {k: (v if not isinstance(v, tuple) else
                             f'{v[0]}/{v[1]}')
                          for k, v in testler.items()}},
    'cikti_izgarasi': {
        'hipotez_notu': 'ilk kalıp (L2-sadece 0x2f711e+2k) YANLIŞ — grid L1 penceresinde yazılıyor; tur-yaz-kümesi analiziyle bulundu',
        'kalip': 'grid[t] = 0x2f711c + 2t',
        'genislik': 'word (2) — GENİŞ KARAKTER tamponu (LPCWSTR / MessageBoxW)',
        'dogrulama': f'{grid_ok}/126 karakter birebir',
        'yazici': f'{grid_yazar.most_common(1)[0][0] if grid_yazar else None}',
        'yazici_adet': grid_yazar.most_common(1)[0][1] if grid_yazar else 0,
        'kayit_orn': {str(t): v for t, v in list(grid_kayit.items())[:6]},
        'tur_takas': {str(t): v for t, v in takas.items()
                      if len(v['yeni']) <= 2}},
    'fringe_1060533d': {hex(a): c for a, c in fr_top.most_common(20)},
}
json.dump(SONUC, open(f'{W}/v458_2_sablon_izgara.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v458_2_sablon_izgara.json')
