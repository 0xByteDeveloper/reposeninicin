#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V433-0: v414s3 bağımlılıklarının GERİ KURULUMU (determinizm temelli).
Sorun: kampanya zinciri (v418_2c → v417_2a → v416_2b) v414s3_tamiz.txt /
v414s3_keylog.json / v414s3_olay_okuma.json okur — bunlar V432 kapanışında
disk (6,4 GB) baskısıyla silindi; sandbox geri-dönüşümünde süreçler öldü.

Çözüm: v427u2 koşusu (TRACE_FROM=139,66M · bütçe 141,31M+) aynı yürüyüş
bandını kapsıyor. İzler deterministik (6 ikili-katman çapası: tam-band
birebir) → bant [141,19M, 141,31M) v427u2'den çıkarılıp v414s3 adıyla
geri kurulur. DOĞRULAMA motorun içindedir: import sırasında
  - EBX_ORIG[-1] == K_GOZLENEN (0x8128c1fc) assert'i
  - 'derleyici↔skalar: 0 uyumsuzluk' (iz-geçişi dondurma birebirliği)
  - 'EBP giriş serisi izle birebir: 819/819'
çalışır — geri kurulum yanlış olsaydı üçü de düşerdi.
Ayrıca sha256 kaydı tutulur (V434+ doğrulama için).
Çıktı: v433_0_v414s3_gerikurulum.json
"""
import gzip
import hashlib
import json
import shutil
import time

W = '/home/z/my-project/work/v393'
LO, HI = 141_190_000, 141_307_700   # motor ihtiyacı [141.198.200, 141.307.695) + pay
t0 = time.time()
SONUC = {'kaynak': 'v427u2 (deterministik iz)', 'bant': [LO, HI]}

# 1) tam iz bandı
n_iz = 0
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f, \
        open(f'{W}/v414s3_tamiz.txt', 'w') as c:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < LO:
                continue
            if n >= HI:
                break
            c.write(line)
            n_iz += 1
SONUC['tamiz_satir'] = n_iz
print(f'1) v414s3_tamiz.txt: {n_iz:,} satır [{LO:,}, {HI:,})')

# 2) keylog — v427u2'nin tamamı (yürüyüş bandı dahil; i0/i1 motor içinde bulunur)
shutil.copy2(f'{W}/v427u2_keylog.json', f'{W}/v414s3_keylog.json')
kl = json.load(open(f'{W}/v414s3_keylog.json'))
i0 = next(i for i, r in enumerate(kl)
          if r[0] == 141198249 and r[2] == 0x1070e1ff)
i1 = next(i for i, r in enumerate(kl) if r[2] == 0x8128c1fc)
walk = kl[i0:i1 + 1]
SONUC['keylog'] = {'kayit': len(kl), 'walk_kl': len(walk),
                   'walk_ilk': walk[0], 'walk_son': walk[-1],
                   'son_ebx': hex(walk[-1][2])}
print(f"2) v414s3_keylog.json: {len(kl):,} kayıt · walk_kl {len(walk)} · "
      f"son EBX {hex(walk[-1][2])} (0x8128c1fc beklenir)")

# 3) olay_okuma — bant içi + önceki bağlam (motor insn anahtarlı okur)
ok = json.load(open(f'{W}/v427u2_olay_okuma.json'))
band = [r for r in ok if LO <= r[0] < HI]
json.dump(band, open(f'{W}/v414s3_olay_okuma.json', 'w'))
SONUC['olay_okuma_bant'] = len(band)
print(f'3) v414s3_olay_okuma.json: {len(band):,} bant-içi okuma olayı')

# 4) sha256 kayıtları
for ad in ('v414s3_tamiz.txt', 'v414s3_keylog.json',
           'v414s3_olay_okuma.json'):
    h = hashlib.sha256(open(f'{W}/{ad}', 'rb').read()).hexdigest()
    SONUC[f'sha256_{ad}'] = h
    print(f'4) sha256 {ad}: {h[:16]}…')

json.dump(SONUC, open(f'{W}/v433_0_v414s3_gerikurulum.json', 'w'), indent=1)
print(f'→ v433_0_v414s3_gerikurulum.json ({time.time()-t0:.0f} sn)')
