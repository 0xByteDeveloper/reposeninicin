#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V485 · İş-1a — KEŞİF: S-tamamlama turu öncesi tam envanter.
1) 112 sayfa yeniden ayrıştır (v481_10 kalıbı)
2) GÖMÜLÜ S-TABLOSU taraması: 20 bilinen giriş filtresi, 256B tablo adayı (tüm dosya)
3) CYCLE anahtarının dosyadaki YERLERİ: havuz-dolgu dışında bir yerde duruyor mu?
4) Near-duplicate sayfa çiftleri (faz kısıtı kaynağı)
5) Sözlük istatistikleri: tekrar-harflili kelimeler (en güçlü çapalar)
6) Kullanıcı 15'inin sayfa/havuz yerleşimi + 8 faz aday puanlaması
"""
import struct, json, re
from collections import Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DVA, DRAW = 0x1017a000, 0xaade00
dd = data[DRAW:DRAW+0x400000]
SOZLUK = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]
SOZ_SET = set(SOZLUK)

# --- 1) sayfa ayrıştırıcı (v481_10 ile birebir) ---
sayfalar = []
i = 0
while i < len(dd) - 24:
    if 0x1017a000 <= DVA+i < 0x10187000 and dd[i] == 0x01 and dd[i+2] == 0x00 and dd[i+1] >= 0x80:
        j = i + 3
        v0 = struct.unpack_from('<H', dd, j)[0]
        if 0 < v0 < 0x800:
            offs = [v0]
            while True:
                v = struct.unpack_from('<H', dd, j + 2*len(offs))[0]
                if v == 0: break
                if offs[-1] < v < 0x800 and len(offs) < 60: offs.append(v)
                else: break
            if len(offs) >= 3:
                pool_off = j + 2*len(offs) + 2
                while pool_off < len(dd) and dd[pool_off] == 0x00: pool_off += 1
                k = pool_off; son = pool_off + offs[-1]
                while k < pool_off + offs[-1] + 512:
                    if dd[k] == 0x00 or dd[k] >= 0x80:
                        r = k
                        while r < len(dd) and (dd[r] == 0x00 or dd[r] >= 0x80): r += 1
                        if r - k >= 4: son = k; break
                        k = r
                    else: k += 1
                else: son = pool_off + offs[-1]
                if len(dd[pool_off:son]) >= 16:
                    sayfalar.append(dict(va=DVA+i, xx=dd[i+1], offs=offs,
                                         pool_va=DVA+pool_off, pool=dd[pool_off:son]))
                i = max(son, i+1); continue
    i += 1
print(f"[1] sayfa sayısı: {len(sayfalar)}")

# havuz bölgeleri (dosya-ofset cinsinden) — CYCLE dolgusu sayılacak yerler
pool_aralik = [(s['pool_va'] - DVA + DRAW, s['pool_va'] - DVA + DRAW + len(s['pool'])) for s in sayfalar]
def havuzda_mi(off):
    return any(a <= off < b for a, b in pool_aralik)

# --- 2) gömülü S-tablosu taraması ---
S_bilinen = {0x2d:0x75, 0x44:0x25, 0x45:0x24, 0x4b:0x2d, 0x4d:0x09, 0x4e:0x26, 0x4f:0x4e,
             0x50:0x41, 0x53:0x30, 0x54:0x22, 0x61:0x10, 0x62:0x13, 0x64:0x23, 0x65:0x07,
             0x6c:0x20, 0x6d:0x3f, 0x6e:0x19, 0x6f:0x37, 0x73:0x03, 0x74:0x33}
adaylar = []
for o in range(len(data) - 0x100):
    # hızlı filtre: iki giriş
    if data[o+0x44] != 0x25 or data[o+0x61] != 0x10: continue
    if data[o+0x2d] != 0x75 or data[o+0x53] != 0x30: continue
    if all(data[o+c] == v for c, v in S_bilinen.items()):
        tablo = data[o:o+0x100]
        dolu = sum(1 for b in tablo if b)
        adaylar.append((o, dolu))
print(f"[2] gömülü S-tablosu adayı: {len(adaylar)}")
for o, dolu in adaylar[:10]:
    print(f"    dosya-ofset {hex(o)} (VA {hex(o+0x10000000) if o<0x10000000 else '?'}) dolu-giriş={dolu}/256")

# --- 3) CYCLE anahtar yerleri ---
yerler = [m.start() for m in re.finditer(re.escape(CYCLE), data)]
disarida = [o for o in yerler if not havuzda_mi(o)]
print(f"[3] CYCLE-literal toplam: {len(yerler)} · havuz-dolgusu dışında: {len(disarida)}")
for o in disarida[:10]:
    print(f"    dosya-ofset {hex(o)} — DİŞARIDA (anahtar/saf-kopya olabilir!)")

# --- 4) near-duplicate sayfa çiftleri ---
ciftler = []
for a in range(len(sayfalar)):
    for b in range(a+1, len(sayfalar)):
        pa, pb = sayfalar[a]['pool'], sayfalar[b]['pool']
        # 12B ortak blok, ±0x40 kaydırmalı (v481 bulgusu 0xC0 ailesi)
        best = None
        for d in range(-0x40, 0x41):
            if d >= 0:
                x, y = pa, pb[d:]
            else:
                x, y = pa[-d:], pb
            n = min(len(x), len(y))
            for k in range(0, n-12, 4):
                if x[k:k+12] == y[k:k+12] and k+12 <= n:
                    best = (d, k, x[k:k+12].hex())
                    break
            if best: break
        if best:
            ciftler.append((hex(sayfalar[a]['va']), hex(sayfalar[b]['va']), best))
print(f"[4] near-duplicate çift: {len(ciftler)}")
for c in ciftler[:15]: print("   ", c)

# --- 5) sözlük: tekrar-harflili kelimeler (kendi-içi doğrulamalı çapalar) ---
def tekrar_puani(w):
    cnt = Counter(w); return sum(v-1 for v in cnt.values() if v > 1)
güçlü = sorted(((tekrar_puani(w)*2 + len(w), w) for w in SOZLUK), reverse=True)
print(f"[5] sözlük: {len(SOZLUK)} kelime; en güçlü 20 çapa:")
for p, w in güçlü[:20]: print(f"    puan={p:3d}  {w!r}")

# --- 6) kullanıcı 15 yerleşimi + faz puanları ---
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
print(f"[6] kullanıcı string sayısı: {len(kull)}")
for k in kull[:20]:
    va = k['va']; hit = next((s for s in sayfalar if s['pool_va'] <= va < s['pool_va']+len(s['pool'])+8), None)
    if not hit:
        print(f"    VA={hex(va)} — SAYFA DIŞI!"); continue
    rel = va - hit['pool_va']
    print(f"    VA={hex(va)} uzunluk={k['uzunluk']} sayfa@{hex(hit['va'])} xx={hex(hit['xx'])} havuz+{rel} ofs-listesi={len(hit['offs'])}")

json.dump({'sayfa': len(sayfalar),
           'sayfalar': [{'va': s['va'], 'xx': s['xx'], 'offs': s['offs'],
                         'pool_va': s['pool_va'], 'pool': s['pool'].hex()} for s in sayfalar],
           'sozluk': SOZLUK},
          open('/home/z/my-project/scripts/v485_0_sayfalar.json', 'w'))
print("kaydedildi: v485_0_sayfalar.json")
