#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V460-0b: DETERMİNİZM KANITI #8 — bant-düzeyi birebirlik
(V456-0'nın #7 kanıtının aynısı, yeni kurtarma üzerinde).

Tam-dosya farkı BEKLENDİ (orj = V414s3 koşusu 7.653 kayıt; regen kaynağı =
v427u2 koşusu 7.657 kayıt — iz-pencere farkı). Kanıt bant düzeyinde:
  - WALK BANDI: keylog'da ilk r[0]=141.198.249 & r[2]=0x1070e1ff kaydından
    ilk r[2]=0x8128c1fc kaydına kadar → 820 kayıt · band sha
    d11adc2d0fb56b41 (V456 kaydı) iki koşuda özdeş olmalı;
  - OLAY_OKUMA BANDI: [141.19M, 141.31M) → 1.378/1.378 birebir.
Çıktı: work/v393/v460_0b_determinizm8.json
"""
import gzip
import hashlib
import json
import time

W = '/home/z/my-project/work/v393'
LO, HI = 141_190_000, 141_307_700
t0 = time.time()
R = {'tur': 'V460-0b determinizm kanıtı #8',
     'beklenen_band_sha': 'd11adc2d0fb56b41'}


def walk_band(kl):
    i0 = next(i for i, r in enumerate(kl)
              if r[0] == 141198249 and r[2] == 0x1070e1ff)
    i1 = next(i for i, r in enumerate(kl) if r[2] == 0x8128c1fc)
    return kl[i0:i1 + 1]


def sha_json(obj):
    # V456 kaydı serileştirmesi: json.dumps varsayılan ayraçlar
    # (d11adc2d0fb56b41 referansı bu formatta)
    return hashlib.sha256(json.dumps(obj).encode()).hexdigest()


# 1) orijinal V414s3 koşusu (V418-6a arşivi)
with gzip.open(f'{W}/v414s3_keylog.json.ORJ.gz', 'rt') as f:
    kl_orj = json.load(f)
with gzip.open(f'{W}/v414s3_olay_okuma.json.ORJ.gz', 'rt') as f:
    ok_orj = json.load(f)
print(f'orj: keylog {len(kl_orj):,} kayıt · olay_okuma {len(ok_orj):,}')

# 2) regen (v433_0 çıktısı — v427u2 kaynağı)
kl_re = json.load(open(f'{W}/v414s3_keylog.json'))
ok_re = json.load(open(f'{W}/v414s3_olay_okuma.json'))
print(f'regen: keylog {len(kl_re):,} kayıt · olay_okuma {len(ok_re):,}')

# 3) walk bandı karşılaştırması
wb_orj, wb_re = walk_band(kl_orj), walk_band(kl_re)
sha_orj, sha_re = sha_json(wb_orj), sha_json(wb_re)
R['walk_bandi'] = {
    'orj_uzunluk': len(wb_orj), 'regen_uzunluk': len(wb_re),
    'orj_sha': sha_orj, 'regen_sha': sha_re,
    'birebir': wb_orj == wb_re,
    'v456_kaydi_ile': sha_re.startswith('d11adc2d')}
print(f"walk bandı: orj {len(wb_orj)} · regen {len(wb_re)} · "
      f"{'BİREBİR' if wb_orj == wb_re else 'FARKLI!'} · "
      f"sha {sha_re[:16]}… (V456 kaydı d11adc2d… "
      f"{'ÖZDEŞ' if sha_re.startswith('d11adc2d') else 'FARKLI!'})")

# 4) olay_okuma bandı karşılaştırması
bb_orj = [r for r in ok_orj if LO <= r[0] < HI]
bb_re = [r for r in ok_re if LO <= r[0] < HI]
R['olay_okuma_bandi'] = {
    'orj_bant': len(bb_orj), 'regen_bant': len(bb_re),
    'birebir': bb_orj == bb_re}
print(f"olay_okuma bandı: orj {len(bb_orj)} · regen {len(bb_re)} · "
      f"{'BİREBİR' if bb_orj == bb_re else 'FARKLI!'}")

R['sonuc'] = (R['walk_bandi']['birebir']
              and R['olay_okuma_bandi']['birebir'])
R['sure_sn'] = round(time.time() - t0, 1)
json.dump(R, open(f'{W}/v460_0b_determinizm8.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\nDETERMİNİZM KANITI #8: "
      f"{'SAĞLANDI' if R['sonuc'] else 'SAĞLANAMADI'} · {R['sure_sn']} sn")
