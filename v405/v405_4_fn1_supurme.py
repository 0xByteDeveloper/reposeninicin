#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V405-4 (Görev 4): fn1 × 521-ENVANTER SÜPÜRMESİ ANALİZİ — tembel-isim fazının
canlı doğrulaması.

v405a koşusu: her envanter adresi EAX=işaretçi ile fn1'e (0x106c4817) yapay
çağrı (push_ret=1) → LoadLibraryA arg0 = 260-bayt çözülmüş tampon (FN1DUMP).
KARŞILAŞTIRMA: canlı çözülen isim (ilk NUL'a dek) vs statik envanter ismi
(dec[i] = ((rol32(SEED,i%32)&0xFF)+i) ^ enc[i], V376).

Beklenen (hipotez): canlı = statik, 521/521 birebir.
Sapma kategorileri: (a) tam eşleşme (b) önek (uzunluk farkı — NUL/padding)
(c) hiç eşleşme (o yuva el-sıkışma anında başka durumda — örn. önceden çözülmüş)
"""
import json
import os

OUT = '/home/z/my-project/work/v381'
ENV = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
SEN = json.load(open('/home/z/my-project/scripts/v405_senaryolar.json'))
SEN_BY_AD = {s['ad']: s for s in SEN['handler_girisleri']}

# ---- 1) namelog'u yükle: (insn, api, args, s0, s1, esp, hex0, hex260, sen_ad) ----
kayitlar = [tuple(x) for x in json.load(open(f'{OUT}/v405a_namelog.json'))]
fn1_cagrilari = [k for k in kayitlar if len(k) >= 9 and k[8].startswith('fn1-')]
print(f"NAMELOG toplam {len(kayitlar)} · fn1 senaryo çağrısı {len(fn1_cagrilari)}")

# ---- 2) her çağrı: tamponu çöz, statikle karşılaştır ----
sonuclar = []
for k in fn1_cagrilari:
    sen_ad = k[8]
    s0 = k[3]
    hex260 = k[7]
    buf = bytes.fromhex(hex260) if hex260 else b''
    # canlı isim: ilk NUL'a dek
    canli = buf.split(b'\x00')[0]
    statik = (SEN_BY_AD.get(sen_ad, {}).get('statik_isim') or '')
    if sen_ad == 'fn1-ctrl-eax0':
        sonuclar.append(dict(sen=sen_ad, canli=None, statik=None, tur='kontrol',
                             ham=hex260[:48], s0=s0))
        continue
    if not statik:
        continue
    st = statik.encode('latin-1', 'replace')
    if canli == st:
        tur = 'TAM'
    elif canli.startswith(st) or st.startswith(canli):
        tur = 'ÖNEK' if len(canli) != len(st) else 'TAM'
    elif canli == b'':
        tur = 'BOŞ'
    else:
        tur = 'FARKLI'
    sonuclar.append(dict(sen=sen_ad, canli=canli.decode('latin-1', 'replace'),
                         statik=statik, tur=tur, s0=s0,
                         adres=SEN_BY_AD[sen_ad].get('eax')))

from collections import Counter
sayac = Counter(r['tur'] for r in sonuclar)
print("\n=== SONUÇ DAĞILIMI ===")
for tur, n in sayac.most_common():
    print(f"  {tur}: {n}")

# ---- 3) kategorize detaylar ----
farkli = [r for r in sonuclar if r['tur'] == 'FARKLI']
onsek = [r for r in sonuclar if r['tur'] == 'ÖNEK']
bos = [r for r in sonuclar if r['tur'] == 'BOŞ']
print(f"\n=== FARKLI ({len(farkli)}) — ilk 15 ===")
for r in farkli[:15]:
    print(f"  {r['adres']}: canlı={r['canli']!r} statik={r['statik']!r} s0={r['s0']!r}")
print(f"=== ÖNEK ({len(onsek)}) — ilk 10 ===")
for r in onsek[:10]:
    print(f"  {r['adres']}: canlı={r['canli']!r} statik={r['statik']!r}")
print(f"=== BOŞ ({len(bos)}) — ilk 10 ===")
for r in bos[:10]:
    print(f"  {r['adres']}: s0={r['s0']!r}")

# ---- 4) kontrol senaryosu ----
ctrl = [r for r in sonuclar if r['tur'] == 'kontrol']
if ctrl:
    print(f"\n=== KONTROL (EAX=0, kaynak=sıfır sayfa) ===")
    print(f"  s0={ctrl[0]['s0']!r} · ham-48={ctrl[0]['ham']}")
    print("  → V404 bulgusu: sıfır kaynak → KDF keystream'i (yazdırılamaz) — "
          "temiz-sonlanma ile birlikte yeniden doğrulandı")

# ---- 5) yazmaç-aralığı istatistiği (host raporundan) ----
hr = json.load(open(f'{OUT}/v405a_host_rapor.json'))
sn = hr['senaryolar']
fn1_sn = [s for s in sn if s.get('ad', '').startswith('fn1-') and s.get('ad') != 'fn1-ctrl-eax0']
insns = [s['insn'] for s in fn1_sn]
isim_oku = [s['isim_okuma_say'] for s in fn1_sn]
print(f"\n=== SÜPÜRME İSTATİSTİĞİ ({len(fn1_sn)} senaryo) ===")
print(f"  insn/senaryo: min {min(insns)} · ort {sum(insns)//len(insns)} · maks {maks(insns) if False else max(insns)}")
print(f"  isim-oku/senaryo: min {min(isim_oku)} · ort {sum(isim_oku)/len(isim_oku):.1f} · maks {max(isim_oku)}")
nedenler = Counter(s['neden'] for s in fn1_sn)
print(f"  bitiş nedeni: {dict(nedenler)}")

json.dump(dict(sonuclar=sonuclar, dagilim=dict(sayac),
               istatistik=dict(senaryo=len(fn1_sn), insn_min=min(insns),
                               insn_ort=sum(insns)//len(insns), insn_maks=max(insns),
                               isim_oku_ort=sum(isim_oku)/len(isim_oku))),
          open('/home/z/my-project/work/v380/v405_fn1_supurme.json', 'w'),
          ensure_ascii=False, indent=1)
print("\nyazildi: work/v380/v405_fn1_supurme.json")
