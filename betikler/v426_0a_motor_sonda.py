#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-0a: MOTOR SIFIRLAMA SONDASI — sandbox geri-dönüşümü sonrası unicorn
2.1.4 + capstone yeniden kurulumunun v425u1 soyuyla BİREBİR determinizmini
kanıtlamak. 3M bütçelik kısa koşu (v426p1) → 4 günlük çapa karşılaştırması:
  yazma  (olay/son)  ↔ v425u1 ön-ek (insn ≤ 3M)
  okuma               ↔ v425u1 ön-ek
  rdtsc  (30 olay)    ↔ v425u1 ön-ek
  keylog              ↔ v425u1 ön-ek
Tam eşitlik → büyük koşu (v426u1, bütçe 98,5M) güvenle başlatılır.
"""
import json
import subprocess
import os
import sys

W = '/home/z/my-project/work/v393'

# --- 1) kısa koşu ---
env = dict(os.environ)
env.update({
    'V372_DLL': '/home/z/my-project/work/binaries/metin2-mobware-v3.dll',
    'V372_UNPACKED': '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
    'V373_OUTDIR': W,
    'V372_BUDGET': '3000000',
    'V373_MINIHOST': '0x042bb869',
    'V373_RINGEIP': '1',
    'V373_TRACEREG': '1',
    'V373_TRACE_FROM': '0',      # iz kapalı — sadece günlükler
    'V373_TRACE_MAX': '0',
    'V373_KEYLOG': '1',
    'V373_KLLO': '0',
    'V373_KLHI': '3000000',
    'V373_YAZPLO': '0',
    'V373_YAZPHI': '3000000',
    'V373_YAZRING': '2000000',
    'V373_OKRING': '2000000',
    'V373_TAG': 'v426p1',
})
print('[1] kısa koşu v426p1 (bütçe 3M) başlıyor...')
r = subprocess.run(['/home/z/.venv/bin/python3', '-u',
                    '/home/z/my-project/scripts/v373_diff.py'],
                   env=env, capture_output=True, text=True, timeout=900)
log = r.stdout + r.stderr
open(f'{W}/log/v426p1.log', 'w').write(log)
tail = [l for l in log.splitlines() if 'BUDGET' in l or 'bitti' in l.upper()
        or 'sonuç' in l.lower() or 'KEYLOG' in l]
print('  koşu bitti rc=%d' % r.returncode)
for l in tail[-4:]:
    print('   |', l[:120])

# --- 2) çapa karşılaştırması ---
SONUC = {}
for ad, yeni_d, eski_d, insn_idx in (
        ('yazma', 'v426p1_son_yazma.json', 'v425u1_son_yazma.json', 0),
        ('okuma', 'v426p1_son_okuma.json', 'v425u1_son_okuma.json', 0),
        ('rdtsc', 'v426p1_rdtsc.json', 'v425u1_rdtsc.json', 0),
        ('keylog', 'v426p1_keylog.json', 'v425u1_keylog.json', 0)):
    yeni = json.load(open(f'{W}/{yeni_d}'))
    eski = [e for e in json.load(open(f'{W}/{eski_d}')) if e[0] <= 3_000_000]
    esit = yeni == eski
    ilk_fark = None
    if not esit:
        for i, (a, b) in enumerate(zip(yeni, eski)):
            if a != b:
                ilk_fark = (i, a, b)
                break
        else:
            ilk_fark = ('uzunluk', len(yeni), len(eski))
    SONUC[ad] = {'yeni': len(yeni), 'beklenen': len(eski), 'birebir': esit,
                 'ilk_fark': ilk_fark}
    print(f"[2] {ad}: {len(yeni):,} ↔ {len(eski):,} → "
          f"{'BİREBİR ✓' if esit else 'FARK ✗ ' + str(ilk_fark)[:120]}")

SONUC['hüküm'] = ('MOTOR SOYU DOĞRULANDI — v426u1 büyük koşusu güvenli'
                  if all(v['birebir'] for v in SONUC.values() if isinstance(v, dict))
                  else 'FARK VAR — büyük koşu BAŞLATMA')
json.dump(SONUC, open(f'{W}/v426_0a_motor_sonda.json', 'w'), indent=1)
print('→ v426_0a_motor_sonda.json ·', SONUC['hüküm'])
