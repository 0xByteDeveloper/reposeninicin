#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V447-2c: TUR ANATOMİSİ — 238-dispatch'lik VM programının yapısı.

Otokorelasyon lag 238 = %100: döngü bölgesi dispatch dizisi TAM
periyodik. BU BETİK bir turu (238 dispatch) tam olarak çıkarır:
  - L1/L2 karışımı ve dönem yapısı (tur içi kaç L1↔L2 geçişi?);
  - tekil handler kullanımı (238'in kaçı tekil? — tekrar desenleri);
  - tur'un handler sırası = VM PROGRAMI (kayıt altına alınıyor);
  - tur sayısı + bölge sınırları (126 tam tur + kısmi?);
  - fetch hacmi tahmini: L1/L2 sayısı × ortalama fetch genişliği.
"""
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0

kayit = []
with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip == L1_DISP:
            kayit.append((int(p[0]), 'L1', int(p[7], 16)))
        elif eip == L2_DISP:
            kayit.append((int(p[0]), 'L2', int(p[6], 16)))

BAS, SON = 123_230_564, 127_450_058
bolge = [(n, k, h) for (n, k, h) in kayit if BAS <= n <= SON]
N = len(bolge)
PERIYOT = 238

# hizalama: ilk tam turun başlangıcı — dizi[N % 238:] tam turlar verir
kayma = N % PERIYOT
tam_tur_sayisi = N // PERIYOT
print(f'bölge: {N:,} dispatch · {tam_tur_sayisi} tam tur + {kayma} artık')

tur0 = bolge[kayma:kayma + PERIYOT]
katman0 = [k for (_n, k, _h) in tur0]
hedef0 = [h for (_n, _k, h) in tur0]

print(f'tur uzunluğu: {PERIYOT} · L1 {katman0.count("L1")} · '
      f'L2 {katman0.count("L2")}')
tekil = Counter(hedef0)
print(f'tekil handler (tur içinde): {len(tekil)} · tekrar top: '
      f'{tekil.most_common(6)}')

# tur içi dönem geçişleri
g = sum(1 for i in range(1, PERIYOT) if katman0[i] != katman0[i - 1])
print(f'tur içi L1↔L2 geçiş: {g}')

# tüm turların birebirliği (hızlı: 5 örnekle)
ornek_ok = True
for t in range(0, min(5, tam_tur_sayisi)):
    a = kayma + t * PERIYOT
    dil = [h for (_n, _k, h) in bolge[a:a + PERIYOT]]
    if dil != hedef0:
        ornek_ok = False
        print(f'  tur {t} FARKLI!')
        break
print(f'ilk 5 tur birebir: {ornek_ok}')

# tur insn-süresi
turlar_insn = []
for t in range(tam_tur_sayisi):
    a = kayma + t * PERIYOT
    turlar_insn.append(bolge[a + PERIYOT - 1][0] - bolge[a][0])
print(f'tur insn süresi: min {min(turlar_insn):,} · maks {max(turlar_insn):,}'
      f' · ort {sum(turlar_insn)//len(turlar_insn):,}')
sure_sabit = (max(turlar_insn) - min(turlar_insn)) < 100
print(f'tur süreleri sabit mi: {sure_sabit} '
      f'(Δ={max(turlar_insn)-min(turlar_insn)})')

# fetch hacmi: L1 bayt-fetch [ebp]+1; L2 dword-fetch [edi]+4 (çoğunluk)
# kabaca: L1×1 + L2×4 bayt/tur
l1n, l2n = katman0.count('L1'), katman0.count('L2')
print(f'fetch hacmi/tur (kaba): {l1n}×1B + {l2n}×4B ≈ {l1n + 4*l2n} B'
      f' · ×{tam_tur_sayisi} tur ≈ {(l1n + 4*l2n)*tam_tur_sayisi:,} B')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bolge': [BAS, SON], 'bolge_dispatch': N,
    'periyot': PERIYOT, 'tam_tur': tam_tur_sayisi, 'artik': kayma,
    'tur_l1': l1n, 'tur_l2': l2n,
    'tur_tekil_handler': len(tekil),
    'tur_tekrar_top': [[hex(h), c] for h, c in tekil.most_common(10)],
    'tur_icin_donem_gecisi': g,
    'tum_turlar_birebir': ornek_ok,
    'tur_insn_sure': {'min': min(turlar_insn), 'maks': max(turlar_insn),
                      'sabit': sure_sabit},
    'vm_programi': [
        {'sira': i, 'katman': katman0[i], 'handler': hex(hedef0[i])}
        for i in range(PERIYOT)],
}
json.dump(SONUC, open(f'{W}/v447_2c_tur_anatomisi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v447_2c_tur_anatomisi.json')
