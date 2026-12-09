#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-5: KARAKTER YAZICI TALİMATININ İZ ANALİZİ (eip 0x10593048).

V449-4 ek bulgu: 0x10593048 = 126 turcha tur-sonu karakter yazımını yapan TEK
talimat (tur başına 23 yazımdan sonuncusu). Statik çözümleme anlamsız (runtime
kod). BU ANALİZ v445u1 izinden:
  1) eip=10593048 satırları (tümü): insn, yazmaç durumu;
  2) talimatın ÖNCEKİ satırıyla yazmaç deltaları (talimat neyi değiştiriyor);
  3) 126 karakterin EAX/ECX/EDX'den hangisinde göründüğü (karakter kaynağı
     yazmacı) — tur-sonu değerle yazmaç korelasyonu;
  4) talimatın tur içindeki KONUMU (tur başından insn uzaklığı — sabit mi?).
Çıktı: v449_5_karakter_talimati.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()
HEDEF_EIP = '10593048'
TUR_BAS = 123231316
ADIM = 33488

satirlar = []      # (insn, regs(9), prev_regs(9))
prev = None
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if p[1] == HEDEF_EIP and prev is not None:
            satirlar.append((int(p[0]), p[2:], prev[2:]))
        prev = p
print(f'eip={HEDEF_EIP}: {len(satirlar)} çalışma (iz aralığı tur 0-83)')

# mesaj karakterleri (tur → karakter)
ev = json.load(open(f'{W}/v449_2b_tur_deger_duzlemi.json'))['tur_sonu_evrimi']
mesaj = [int(x, 16) for x in ev['0x2f7102']['tum_degerler']]

# 1) tur başına çalışma sayısı + tur içi konum
from collections import defaultdict
tur_gorunum = defaultdict(list)
for insn, regs, prev_regs in satirlar:
    t = (insn - TUR_BAS) // ADIM
    tur_gorunum[t].append(insn - TUR_BAS - t * ADIM)
print('tur başına çalışma: tur-0 =', tur_gorunum[0])
print('tur-sonu (karakter) çalışma konumu:')
for t in sorted(tur_gorunum)[:6]:
    print(f'  tur {t}: konumlar {tur_gorunum[t]}')

# 2) yazmaç deltaları (talimat neyi değiştiriyor — izde talimat SONRASI durum)
REG = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'ebp', 'esp']
degisim = {r: 0 for r in REG}
ornekler = []
for insn, regs, pr in satirlar[:200]:
    farkli = [REG[i] for i in range(8) if regs[i] != pr[i]]
    for r in farkli:
        degisim[r] += 1
    if len(ornekler) < 4:
        ornekler.append((insn, {REG[i]: (pr[i], regs[i]) for i in range(8)
                                if regs[i] != pr[i]}))
print('\nyazmaç değişim sıklığı (ilk 200 çalışma):', degisim)
for insn, o in ornekler:
    print(f'  #{insn}: {o}')

# 3) karakter kaynağı yazmacı: tur-t'nin SON çalışmasında karakter mesaj[t]'de
#    hangi yazmaçta görünüyor (talimat ÖNCESİ durumda ara)
kaynak = {r: 0 for r in REG}
karakter_oncesi = []
for t in sorted(tur_gorunum):
    son_insn = TUR_BAS + t * ADIM + tur_gorunum[t][-1]
    for insn, regs, pr in satirlar:
        if insn == son_insn:
            c = mesaj[t] if t < len(mesaj) else None
            if c is not None:
                for i, r in enumerate(REG):
                    if int(pr[i], 16) == c:
                        kaynak[r] += 1
                if len(karakter_oncesi) < 8:
                    karakter_oncesi.append(
                        (t, chr(c), {'once': {REG[i]: pr[i] for i in range(8)},
                                     'sonra': {REG[i]: regs[i] for i in range(8)}}))
            break
print('\nkarakterin talimat-ÖNCESİ yazmaçta görünme sayısı:', kaynak)
for t, ch, o in karakter_oncesi[:4]:
    print(f'  tur {t} ({ch!r}): önce eax={o["once"]["eax"]} ecx={o["once"]["ecx"]} '
          f'edx={o["once"]["edx"]} | sonra eax={o["sonra"]["eax"]} '
          f'ecx={o["sonra"]["ecx"]}')

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'talimat_eip': '0x10593048',
 'iz_calisma_sayisi': len(satirlar),
 'tur_basi_calisma': {str(t): v for t, v in list(tur_gorunum.items())[:12]},
 'yazmac_degisim_200': degisim,
 'karakter_kaynak_yazmac': kaynak,
 'ornek_calismalar': karakter_oncesi[:6],
}
json.dump(SONUC, open(f'{W}/v449_5_karakter_talimati.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
