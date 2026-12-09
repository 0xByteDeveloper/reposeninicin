#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-5: t-BAYT DOĞRULAMASI — [esp+eax] @ +221 okunan bayt == t mi (126 tur)?

V453-4 bulgusu: +221 movzx cx,byte[esp+eax] → CX=t (4 tur örneği). Bu betik
tam iz geçişiyle 126 turda kontrol eder + bağlam yazmaçlarını kaydeder:
  - +221 satırı: EAX (indeks), ESP, okunan CX
  - +222 ECX (tam) · +203 EBP (image imleci) · EBX (anahtar)
  - [esp+eax] baytının ADRESİ (slot) turlar arası sabit mi?
Çıktı: v453_5_t_bayt.json
"""
import gzip
import json
import time

W = '/home/z/my-project/work/v393'
TUR, ADIM, N = 123231316, 33488, 126
t0 = time.time()
KAYIT = {203, 204, 221, 222, 281, 282, 285, 286}

satir = {}
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < TUR:
            continue
        rel = n - TUR
        t, off = rel // ADIM, rel % ADIM
        if t >= N:
            break
        if off in KAYIT:
            satir[(t, off)] = line.split()

print(f'satırlar: {len(satir)} ({time.time()-t0:.0f} sn) · '
      f'beklenen: {len(KAYIT)*N}')

dogru = 0
slotlar = set()
kayitlar = []
for t in range(N):
    r221 = satir.get((t, 221))
    r222 = satir.get((t, 222))
    r203 = satir.get((t, 203))
    if not (r221 and r222):
        continue
    eax = int(r221[2], 16)
    esp = int(r221[8], 16)
    cx = int(r222[4], 16) & 0xffff          # +222'de ECX (movzx sonrası)
    slot = esp + (eax & 0xff)               # movzx cx, byte [esp+eax] — eax indeksi
    slotlar.add(slot)
    ebp = int(r203[9], 16) if r203 else None
    ebx = int(r221[3], 16)
    ok = (cx & 0xff) == t
    dogru += ok
    kayitlar.append({'tur': t, 'eax_idx': eax & 0xff, 'esp': hex(esp),
                     'slot': hex(slot), 'cx': hex(cx), 't_ok': ok,
                     'ebp_203': hex(ebp) if ebp else None,
                     'ebx': hex(ebx)})
print(f'\n=== t-BAYT DOĞRULAMASI ===')
print(f'CX@+222 düşük bayt == t: {dogru}/{N}')
print(f'slot adresleri (esp+eax): {sorted(hex(s) for s in slotlar)}')
ebp_set = set(k['ebp_203'] for k in kayitlar if k['ebp_203'])
ebx_set = set(k['ebx'] for k in kayitlar)
print(f'EBP@+203 (image imleci) tekil mi: {len(ebp_set) == 1} → {ebp_set}')
print(f'EBX@+221 tekil mi: {len(ebx_set) == 1} → {ebx_set}')
# +286 EAX (t-dönüşümünün ilk ürünü) — turlar arası
eax286 = [int(satir[(t, 286)][2], 16) & 0xffff for t in range(N)
          if (t, 286) in satir]
print(f'+286 AX değerleri tekil sayısı: {len(set(eax286))}/{len(eax286)}')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'dogru': dogru, 'toplam': N,
    'slotlar': [hex(s) for s in sorted(slotlar)],
    'ebp_203_tekil': len(ebp_set) == 1, 'ebp_203': sorted(ebp_set),
    'ebx_tekil': len(ebx_set) == 1,
    'kayitlar': kayitlar,
}, open(f'{W}/v453_5_t_bayt.json', 'w'), indent=0)
print(f'v453_5_t_bayt.json yazıldı ({time.time()-t0:.0f} sn)')
