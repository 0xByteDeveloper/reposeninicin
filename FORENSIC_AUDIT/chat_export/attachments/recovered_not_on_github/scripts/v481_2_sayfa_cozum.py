#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V481 · İş-1 — T-ailesi sayfa yapıları: kesin çıkarım + şifre saldırısı
Keşif (ham dökümdden): sayfa = [00 0X 00 02 ff c8 01 fe 01 b8 00][uint16 ofsetler][00 01][veri]
İki sayfa (0x101817b2, 0x10181872) aynı havuz önekini paylaşıyor → aynı faz.
"""
import struct, json, re
from collections import Counter, defaultdict

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]

# ---- 1) Sayfa çıpaları: ff c8 01 fe 01 b8 00 ----
ANCHOR = bytes.fromhex('ffc801fe01b800')
sayfa = []
for m in re.finditer(re.escape(ANCHOR), dd):
    a = m.start()
    # başlık başı: [00 0X 00] geride 3 bayt
    hdr = a - 3
    # ofset dizisi: b8 00'dan sonra, artan uint16'lar
    j = m.end()          # ilk uint16 konumu (b8 00'nın sonu)
    offs = []
    while j + 1 < len(dd):
        v = struct.unpack_from('<H', dd, j)[0]
        if v == 0 and offs:
            break
        if offs and not (offs[-1] < v < 0x800):
            break
        if not (0 < v < 0x800):
            break
        offs.append(v); j += 2
    # veri başı: dizi sonrası 00 (+belki 01)
    p = j
    term = dd[p:p+2]
    veri_off = p + 2
    if dd[veri_off:veri_off+1] == b'\x01':
        ayirac_var = True
    sayfa.append(dict(hdr=hdr, va=DVA+hdr, offs=offs, veri=veri_off,
                      veri_va=DVA+veri_off, term=term.hex()))
print(f"sayfa sayısı: {len(sayfa)}")
for s in sayfa[:10]:
    print(f"  hdr@{hex(s['va'])} offs={s['offs']} term={s['term']} veri@{hex(s['veri_va'])}")

# veri sonu = sonraki sayfa başı (hdr'ye kadar)
for i, s in enumerate(sayfa):
    s['veri_son'] = sayfa[i+1]['hdr'] if i+1 < len(sayfa) else min(len(dd), s['veri']+4096)

# ---- 2) Kullanıcı stringleri hangi sayfada? ----
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
print(f"\n--- KULLANICI STRINGLERİ ({len(kull)}) → sayfa eşlemesi ---")
for k in kull:
    va = k['va']; off = va - DVA
    hangi = None
    for i, s in enumerate(sayfa):
        if s['veri'] <= off < s['veri_son']:
            hangi = i; break
    if hangi is not None:
        rel = off - sayfa[hangi]['veri']
        print(f"VA={hex(va)} → sayfa[{hangi}] veri+{rel:>3} hex={k['hex']}")
    else:
        print(f"VA={hex(va)} → SAYFA DIŞI hex={k['hex']}")

# ---- 3) Sayfa verilerini 8 fazda XOR'la, ASCII skoru ----
def skor_ascii(b):
    if not b: return 0
    return sum(1 for x in b if 0x20 <= x < 0x7f) / len(b)

print("\n--- 8 FAZ × XOR-CYCLE (sayfa bazında) ---")
for i, s in enumerate(sayfa):
    veri = dd[s['veri']:s['veri_son']]
    if len(veri) < 8: continue
    satirlar = []
    for f in range(8):
        dec = bytes(b ^ CYCLE[(p + f) % 8] for p, b in enumerate(veri))
        satirlar.append((skor_ascii(dec), f, dec))
    satirlar.sort(reverse=True)
    en = satirlar[0]
    s['eniyi_faz'] = en[1]; s['eniyi_skor'] = en[0]; s['dec'] = en[2]
    print(f"sayfa[{i}] veri={len(veri)}B faz={en[1]} ascii={en[0]:.2f} "
          f"| baş: {en[2][:40].hex()}")

# ---- 4) En iyi fazları görüntüle: ilk 5 sayfanın çözülmüş verisi ----
print("\n--- ÇÖZÜLMÜŞ VERİ (en iyi faz, ilk 6 sayfa) ---")
for i, s in enumerate(sayfa[:6]):
    dec = s.get('dec')
    if dec is None: continue
    print(f"\nsayfa[{i}] faz={s['eniyi_faz']} skor={s['eniyi_skor']:.2f}:")
    for r in range(0, len(dec), 32):
        satir = dec[r:r+32]
        h = ' '.join(f'{b:02x}' for b in satir)
        a = ''.join(chr(b) if 0x20 <= b < 0x7f else '·' for b in satir)
        print(f"  {s['veri_va']+r:08x} {h}  {a}")

json.dump([{'va': s['va'], 'offs': s['offs'], 'veri_va': s['veri_va'],
            'veri_son_va': DVA+s['veri_son'], 'veri': dd[s['veri']:s['veri_son']].hex()}
           for s in sayfa],
          open('/home/z/my-project/scripts/v481_sayfalar.json', 'w'), indent=1)
print("\nkaydedildi: scripts/v481_sayfalar.json")
