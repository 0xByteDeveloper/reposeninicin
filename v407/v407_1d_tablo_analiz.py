#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1d: tablo haritasının derin analizi.
  (1) V406'nın '101 site × 101 tablo' sayımının doğrulaması (8b 34 b5 alt-kümesi)
  (2) veri-load sınıfının niteliği (uniq==256 oranı — kaçırılmış hash döngüsü?)
  (3) çapraz-tablo ilintileri: XOR-delta / permütasyon / bayt dönüşümü / MOB-SING
      aynı VA'da farklı değer mi?
  (4) iz2 (0x10b46d28) sitesinin el analizi — fetch başka chunk'ta mı?
"""
import json
import struct
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

md = Cs(CS_ARCH_X86, CS_MODE_32)
H = json.load(open('/home/z/my-project/download/v407_tablo_haritasi.json'))


def pe_yukle(yol):
    pe = pefile.PE(yol)
    base = pe.OPTIONAL_HEADER.ImageBase
    sec = [(base + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
    return base, sec, pe.__data__


def va2off(va, sec):
    for (b, vs, ad, ptr, rsz) in sec:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


MOB_YOL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
SING_YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
MB, MS, MV = pe_yukle(MOB_YOL)
SB, SS, SV = pe_yukle(SING_YOL)


def tablo_oku(sec, veri, va):
    o = va2off(va, sec)
    return struct.unpack_from('<256I', veri, o)


# ---------- (1) 8b 34 b5 alt-kümesi doğrulaması ----------
for ad in ('MOB', 'SING'):
    k8b34b5 = [s for s in H[ad] if s['hedef'] == 'esi' and s['indeks'] == 'esi']
    farkli = len(set(s['tablo'] for s in k8b34b5))
    print(f"{ad}: 8b-34-b5 alt-kümesi = {len(k8b34b5)} site, {farkli} farklı tablo")
    print(f"   tipleri: {dict(Counter(s['tip'] for s in k8b34b5))}")

# ---------- (2) veri-load niteliği ----------
print()
for ad in ('MOB', 'SING'):
    vl = [s for s in H[ad] if s['tip'] == 'veri-load']
    u256 = sum(1 for s in vl if s['tablo_uniq'] == 256)
    print(f"{ad}: veri-load={len(vl)}, uniq==256: {u256}, uniq<256: {len(vl)-u256}")
    print(f"   bolumler: {dict(Counter(s['bolum'] for s in vl))}")

# ---------- (3) çapraz-tablo ilintileri (MOB, sınıflı siteler) ----------
print()
mob_h = [s for s in H['MOB'] if s['tip'].startswith(('hash', 's-kutusu'))]
tablolar = {}
for s in mob_h:
    tablolar[s['tablo']] = tablo_oku(MS, MV, int(s['tablo'], 16))
anahtarlar = sorted(tablolar, key=lambda t: int(t, 16))
print(f"MOB sınıflı tablo sayısı: {len(anahtarlar)}")

# XOR-delta testi: tablo_B[i] == tablo_A[i] ^ d (sabit d) tüm i için
xor_delta = 0
perm = 0
import itertools
for a, b in itertools.combinations(anahtarlar[:40], 2):
    ta, tb = tablolar[a], tablolar[b]
    d = ta[0] ^ tb[0]
    if all((ta[i] ^ tb[i]) == d for i in range(256)):
        xor_delta += 1
    # permütasyon: değer KÜMESİ aynı mı
    if set(ta) == set(tb):
        perm += 1
print(f"  ilk 40 tablo çiftleri: XOR-delta ilişkisi={xor_delta}, küme-eşitliği={perm}")

# S'[i]=S[i]^S[0] normalize edilmiş biçimde tekrar (S[0]-kanunu ayrımsız)
norm_esit = 0
norm_perm = 0
for a, b in itertools.combinations(anahtarlar[:40], 2):
    ta = [v ^ tablolar[a][0] for v in tablolar[a]]
    tb = [v ^ tablolar[b][0] for v in tablolar[b]]
    if ta == tb:
        norm_esit += 1
    if set(ta) == set(tb):
        norm_perm += 1
print(f"  normalize (S^S0): birebir={norm_esit}, küme-eşitliği={norm_perm}")

# ---------- (4) MOB-SING aynı VA, değer karşılaştırması ----------
print()
mob_tablo_va = {s['tablo'] for s in mob_h}
sing_h = [s for s in H['SING'] if s['tip'].startswith(('hash', 's-kutusu'))]
sing_tablo_va = {s['tablo'] for s in sing_h}
ortak = mob_tablo_va & sing_tablo_va
print(f"MOB tablo VA'ları: {len(mob_tablo_va)} · SING: {len(sing_tablo_va)} · "
      f"ortak VA: {len(ortak)}")
ayni_deger = 0
for t in list(ortak)[:200]:
    tm = tablo_oku(MS, MV, int(t, 16))
    ts = tablo_oku(SS, SV, int(t, 16))
    if tm == ts:
        ayni_deger += 1
print(f"  ortak VA'lardan değeri birebir aynı olan: {ayni_deger}/{min(200, len(ortak))}")

# ---------- (5) iz2 (0x10b46d28) el analizi ----------
print()
iz2 = [s for s in H['MOB'] if s['tablo'] == '0x10b46d28'][0]
va = int(iz2['va'], 16)
print(f"iz2 sitesi: 0x{va:08x} — ham baytlar ve hizalama denemeleri")
o = va2off(va - 48, MS)
print("  önceki 48 bayt:", MV[o:o + 48].hex())
for geri in (48, 40, 32, 24, 16, 8):
    ins = list(md.disasm(MV[o + 48 - geri: o + 48 + 8], va - geri))
    if ins:
        print(f"  --- hizalama -{geri}: {len(ins)} talimat ---")
        for x in ins[:12]:
            print(f"    0x{x.address:08x}: {x.mnemonic:10s} {x.op_str}")
        break
