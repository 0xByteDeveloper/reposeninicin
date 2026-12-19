#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-3: AŞAMA H ADIM-2 — IAT geri-yazım prototipi (IMGUIM import-koçanları).

Girdi : paketli decode .text + özgün .text referansı + koçan envanteri (V473-2)
Yöntem: 408 VM-yönelen koçanı özgün baytlarıyla geri yaz →
        (a) koçan-bazlı özdeşlik: her koçan bölgesi bayt-birebir kapanıyor mu?
        (b) geniş özdeşlik: geri-yazılmış .text'in tamamı özgünle farkı
            (kalan 9 bölge '8b/2d/a1' tek-talimat değişimleri dahil)
Çıktı : work/v473/v473_3_iat_geri_yazim.json + restore edilmiş .text (bin)
Kanıt: BL_07 Aşama H 'API çözümü → IAT geri yazımı' halkasının referans-modu
       kapanışı; referanssız mod = sonraki aşama (VM çözücü hash çözümü).
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul

KOK = '/home/z/my-project'
PAK = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
ORJ = f'{KOK}/work/vmpliproje/ImguimDemo.exe'
kb = kb_modul.kb_yukle()

pak = pe32.PE32(open(PAK, 'rb').read())
orj = pe32.PE32(open(ORJ, 'rb').read())
akislar, detay, _ = lzma_asamasi(pak, kb)
text_p = bytearray(akislar[0x1000])
text_o = orj.veri[orj.metin_bolumu().ham:orj.metin_bolumu().ham + orj.metin_bolumu().rsz]

ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))

# --- geri-yazım: VM-yönelen koçanlar ---
kapanan = 0
kapanmayan = []
vm_yonlenen = [s for s in ENV['kocanlar'] if not s['paketli_ayni'] and s['vm_girisleri']]
for s in vm_yonlenen:
    ofset = s['ofset']
    # özgün 6 bayt (ff25/ff15 + dword) — bazı koçanlar ff25+ff15 ardışık (bölge)
    ozgun_6 = text_o[ofset:ofset + 6]
    text_p[ofset:ofset + 6] = ozgun_6

# koçan-bazlı doğrulama: artık text_p[ofset:ofset+6] == text_o[...]
for s in vm_yonlenen:
    ofset = s['ofset']
    if text_p[ofset:ofset + 6] == text_o[ofset:ofset + 6]:
        kapanan += 1
    else:
        kapanmayan.append(s['rva'])
print(f'VM-yönelen koçan: {len(vm_yonlenen)} · geri-yazımla kapanan: {kapanan}')
if kapanmayan:
    print('kapanmayan (ilk 10):', kapanmayan[:10])

# --- geniş fark: geri-yazılmış .text vs özgün ---
fark_ofsetler = []
i = 0
n = min(len(text_p), len(text_o))
while i < n:
    if text_p[i] != text_o[i]:
        fark_ofsetler.append(i)
    i += 1
print(f'geri-yazım SONRASI fark baytı: {len(fark_ofsetler)} / {n} '
      f'(%{100*len(fark_ofsetler)/n:.4f})')

# fark bölgeleri (ardışık kümeleme)
bolgeler = []
if fark_ofsetler:
    bas = fark_ofsetler[0]
    onceki = fark_ofsetler[0]
    for f in fark_ofsetler[1:]:
        if f - onceki > 16:
            bolgeler.append((bas, onceki - bas + 1))
            bas = f
        onceki = f
    bolgeler.append((bas, onceki - bas + 1))
print(f'fark bölge sayısı: {len(bolgeler)} (V471-0c ölçümü: 162 işlev bölgesi)')
print('en büyük 5 bölge:', [(hex(0x1000 + b), u) for b, u in
                            sorted(bolgeler, key=lambda x: -x[1])[:5]])

# 153 import-koçanı dışındaki kalan bölgeler — '8b/2d/a1' sınıfı (Ö36)
kalan_8b2da1 = 0
for b, u in bolgeler:
    ilk = text_o[b]
    if ilk in (0x8b, 0x2d, 0xa1):
        kalan_8b2da1 += 1
print(f"kalan bölgelerden '8b/2d/a1' başlangıçlı: {kalan_8b2da1}")

# restore edilmiş .text kaydet
open(f'{KOK}/work/v473/v473_3_restore_text.bin', 'wb').write(bytes(text_p))

json.dump({
    'vm_yonlenen_kocan': len(vm_yonlenen),
    'geri_yazimla_kapanan': kapanan,
    'kapanmayan': kapanmayan[:20],
    'fark_bayt_sonrasi': len(fark_ofsetler),
    'fark_bolge_sayisi': len(bolgeler),
    'kalan_8b2da1_bolge': kalan_8b2da1,
    'en_buyuk_5_bolge': [(hex(0x1000 + b), u) for b, u in
                         sorted(bolgeler, key=lambda x: -x[1])[:5]],
}, open(f'{KOK}/work/v473/v473_3_iat_geri_yazim.json', 'w'),
    ensure_ascii=False, indent=1)
print('\nkaydedildi → work/v473/v473_3_iat_geri_yazim.json + restore_text.bin')
