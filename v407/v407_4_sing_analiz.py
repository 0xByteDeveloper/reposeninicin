#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-4: v407s (SING GMHA/GPA-eş süpürmesi) sonuç analizi.
NAMELOG kayıtlarını senaryolarla eşleştir:
  gmhaes-XXXX senaryosu → GetModuleHandleA arg0 = statik isim+NUL (Ö6)
  gpaes-XXXX senaryosu  → GetProcAddress arg1 = statik isim+NUL (Ö7)
  fn1es-saglama-XXXX   → LoadLibraryA arg0 = statik isim+NUL (Ö8)
Kontroller: null-kaynak keystream'leri (EAX=0 / [ebp+0xc]=0) karşılaştırması.
"""
import json
import re
from collections import Counter

D = '/home/z/my-project/work/v386'
SEN = json.load(open('/home/z/my-project/scripts/v407_sing_senaryolar.json'))['handler_girisleri']
namelog = json.load(open(f'{D}/v407s_namelog.json'))
host = json.load(open(f'{D}/v407s_host_rapor.json'))

print(f"namelog: {len(namelog)} kayıt · host senaryo: {len(host['senaryolar'])}")

# senaryo adı → statik isim
statik = {}
for s in SEN:
    if s.get('statik_isim') is not None:
        statik[s['ad']] = s['statik_isim']
print(f"statik-isimli senaryo: {len(statik)}")

# namelog kayıtları: (insn, api, args, s0, s1, esp, hex0, hex260, sen_ad, hex260b)

ist = dict(gmhaes={'tam': 0, 'farkli': 0, 'yok': 0},
           gpaes={'tam': 0, 'farkli': 0, 'yok': 0},
           fn1es={'tam': 0, 'farkli': 0, 'yok': 0})
ornek_farkli = []
for ad, isim in statik.items():
    tip = ad.split('-')[0]
    if tip not in ist:
        tip = 'fn1es' if ad.startswith('fn1es') else tip
    kayit = [r for r in namelog if r[8] == ad]
    if not kayit:
        ist[tip]['yok'] += 1
        continue
    r = kayit[0]
    api = r[1].lower()
    # GMHA: GetModuleHandleA arg0 (s0); GPA: GetProcAddress arg1 (s1); fn1: LoadLibraryA arg0
    cozulen = None
    if ad.startswith('gmhaes') and api == 'getmodulehandlea':
        cozulen = r[3]
    elif ad.startswith('gpaes') and api == 'getprocaddress':
        cozulen = r[4]
    elif ad.startswith('fn1es') and api.startswith('loadlibrary'):
        cozulen = r[3]
    if cozulen is None:
        ist[tip]['yok'] += 1
        if len(ornek_farkli) < 5:
            ornek_farkli.append((ad, isim, f'API={api}', r[3], r[4]))
        continue
    if cozulen == isim:
        ist[tip]['tam'] += 1
    else:
        ist[tip]['farkli'] += 1
        if len(ornek_farkli) < 8:
            ornek_farkli.append((ad, isim, cozulen))

print("\n=== SÜPÜRME SONUÇLARI ===")
for tip, d in ist.items():
    toplam = d['tam'] + d['farkli'] + d['yok']
    print(f"  {tip}: TAM {d['tam']}/{toplam} · farklı {d['farkli']} · kayıt-yok {d['yok']}")

if ornek_farkli:
    print("\nörnek sorunlar:")
    for o in ornek_farkli:
        print(f"  {o}")

# API dağılımı
print("\nAPI dağılımı (senaryolu çağrılar):", dict(Counter(
    r[1] for r in namelog if r[8])))

# kontroller: keystream karşılaştırması
print("\n=== KONTROLLER (null-kaynak) ===")
for ad in ('fn1es-ctrl-eax0', 'gmhaes-ctrl-eax0', 'gpaes-ctrl'):
    kayit = [r for r in namelog if r[8] == ad]
    if kayit:
        r = kayit[0]
        print(f"  {ad}: {r[1]} s0={r[3]!r} s1={r[4]!r} hex0={r[6][:48]}")
    else:
        print(f"  {ad}: namelog kaydı yok")

# senaryo özet istatistikleri
donus = [s for s in host['senaryolar'] if 'minihost-donus' in (s.get('neden') or '')]
print(f"\nminihost-dönüş: {len(donus)}/{len(host['senaryolar'])}")
insns = [s.get('insn', 0) for s in host['senaryolar'] if s.get('ad', '').startswith(('gmhaes-', 'gpaes-', 'fn1es-'))]
if insns:
    print(f"senaryo insn: min {min(insns)} · ort {sum(insns)//len(insns)} · max {max(insns)}")
eips = [s.get('eip_cesit', 0) for s in host['senaryolar'] if s.get('ad', '').startswith(('gmhaes-', 'gpaes-'))]
if eips:
    print(f"EIP çeşit: min {min(eips)} · ort {sum(eips)//len(eips)} · max {max(eips)}")

json.dump(dict(istatistik=ist, api_dagilimi=dict(Counter(r[1] for r in namelog)),
               senaryo=len(host['senaryolar'])),
          open('/home/z/my-project/download/v407_sing_supurme_sonuc.json', 'w'),
          ensure_ascii=False, indent=1)
print("\nyazıldı: download/v407_sing_supurme_sonuc.json")
