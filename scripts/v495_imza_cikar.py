#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V495 — MOBWARE imza tarama tablosu çıkarımı (metin2-mobware-v3.UNPACKED.dll).
Amaç: DLL'in init'inin oyun-istemci bölgesinde (0x400000..0x1630000) aradığı
desenleri (sembol adı + x/? maskesi + desen baytları) kanıtlanmış şekilde çıkarmak
→ gerçek-imza bahçesi (mwh_v495) için veri.
Çıktılar:
  scripts/v495_imza_tablo.json  (ad, maske, desen baytları, RVA'lar)
  scripts/v495_imza_bolge.hex   (tablo bölgesi ham döküm)
"""
import struct, json, sys, re

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
OUT = '/home/z/my-project/scripts/v495_imza_tablo.json'

data = open(DLL, 'rb').read()
print(f'dosya: {len(data):,} bayt')

# --- PE32 bölüm tablosu ---
e_lfanew = struct.unpack_from('<I', data, 0x3C)[0]
assert data[e_lfanew:e_lfanew+4] == b'PE\0\0', 'PE imzası yok'
n_sec = struct.unpack_from('<H', data, e_lfanew + 6)[0]
opt_size = struct.unpack_from('<H', data, e_lfanew + 20)[0]
opt = e_lfanew + 24
magic = struct.unpack_from('<H', data, opt)[0]
assert magic == 0x10b, f'PE32 değil (magic={magic:#x})'
image_base = struct.unpack_from('<I', data, opt + 28)[0]
sec_tab = opt + opt_size
secs = []
for i in range(n_sec):
    o = sec_tab + i * 40
    name = data[o:o+8].rstrip(b'\0').decode('latin1')
    vsize, vaddr, rsize, roff = struct.unpack_from('<IIII', data, o + 8)
    secs.append((name, vaddr, vsize, rsize, roff))
    print(f'bölüm {name:10s} RVA={vaddr:#010x} VS={vsize:#x} RS={rsize:#x} FO={roff:#x}')
print(f'ImageBase = {image_base:#x}')

def rva2off(rva):
    for name, vaddr, vsize, rsize, roff in secs:
        if vaddr <= rva < vaddr + max(vsize, rsize):
            d = rva - vaddr
            if d < rsize:
                return roff + d
    return None

def off2rva(off):
    for name, vaddr, vsize, rsize, roff in secs:
        if roff <= off < roff + rsize:
            return vaddr + (off - roff)
    return None

# --- 1) sembol-adı stringlerini bul (.rdata'daki *_INSTANCE/*_FUNCTION çiftleri) ---
target = b'ETERPACKMANAGER_INSTANCE\x00'
i = data.find(target)
assert i >= 0, 'hedef string bulunamadı'
rva_i = off2rva(i)
print(f'\nETERPACKMANAGER_INSTANCE: dosya={i:#x} RVA={rva_i:#x} (VA={image_base + rva_i:#x})')

# string bitişiğinde maske stringi var mı (önce mi sonra mı)?
def cstr_at(off):
    e = data.find(b'\0', off)
    if e < 0 or e - off > 128: return None, None
    s = data[off:e]
    return s, e + 1

prev_s, _ = cstr_at(data.rfind(b'\0', max(0, i - 200), i) + 1) if data.rfind(b'\0', max(0, i - 200), i) >= 0 else (None, None)

# Bölge: string'in bulunduğu ±4KB bloğu tara — çiftleri adres sırasıyla çıkar
BLOK_BAS = i - 0x1000
BLOK_SON = i + 0x2000
blok = data[BLOK_BAS:BLOK_SON]

MASKE_RE = re.compile(rb'^[x?]{4,80}$')
AD_RE = re.compile(rb'^[A-Za-z0-9_]{4,64}$')

def strings_in(buf, base_off):
    """(offset, bytes) string listesi; base_off = buf'nun dosya konumu"""
    out = []
    j = 0
    while j < len(buf):
        e = buf.find(b'\0', j)
        if e < 0: break
        s = buf[j:e]
        if len(s) >= 4:
            out.append((base_off + j, s))
        j = e + 1
        while j < len(buf) and buf[j] == 0: j += 1
    return out

pairs = []          # (ad_rva, ad, maske, maske_rva, sira)
strs = strings_in(blok, BLOK_BAS)
for k in range(len(strs)):
    off, s = strs[k]
    if MASKE_RE.match(s):
        # maske ya öncesindeki ya da sonrasındaki addır — iki yönlü dene
        if k + 1 < len(strs) and AD_RE.match(strs[k+1][1]) and b'INSTANCE' in strs[k+1][1].upper() or b'FUNCTION' in strs[k+1][1].upper() or b'GET' in strs[k+1][1].upper():
            ad_off, ad = strs[k + 1]
            pairs.append((ad, s, off2rva(ad_off), off2rva(off)))
        elif k - 1 >= 0 and AD_RE.match(strs[k-1][1]):
            ad_off, ad = strs[k - 1]
            pairs.append((ad, s, off2rva(ad_off), off2rva(off)))

print(f'\nblok içinde {len(pairs)} (ad, maske) adayı:')
for ad, maske, ad_rva, maske_rva in pairs:
    print(f'  {ad.decode():45s} maske={maske.decode():48s} adRVA={ad_rva:#x} maskeRVA={maske_rva:#x}')

# --- 2) desen baytları nerede? .data'da ad-RVA'sına işaret eden işaretçileri tara ---
print('\n=== .data işaretçi taraması (ad RVA' + "'ları) ===")
data_sec = [s for s in secs if s[0] in ('.data', '.rdata')]
refs = {}
for name, vaddr, vsize, rsize, roff in data_sec:
    buf = data[roff:roff + rsize]
    for k in range(0, len(buf) - 3, 4):
        v = struct.unpack_from('<I', buf, k)[0]
        for ad, maske, ad_rva, maske_rva in pairs:
            if v == image_base + ad_rva:
                refs.setdefault(ad_rva, []).append((name, vaddr + k, roff + k))
for ad, maske, ad_rva, maske_rva in pairs:
    r = refs.get(ad_rva, [])
    print(f'  {ad.decode():45s} → {len(r)} referans: ' +
          ' '.join(f'{n}!RVA={va:#x}' for n, va, o in r[:6]))

# --- 3) ham döküm: ilk referans çevresini göster (yapı çözümü için) ---
if pairs:
    ad, maske, ad_rva, maske_rva = pairs[0]
    r = refs.get(ad_rva, [])
    if r:
        name, va, o = r[0]
        print(f'\n=== ilk referans çevresi ({name}, dosya ofseti {o:#x}) ===')
        chunk = data[o - 64:o + 128]
        for t in range(0, len(chunk), 16):
            row = chunk[t:t+16]
            print(f'  {o-64+t:#010x}: ' + ' '.join(f'{b:02x}' for b in row) +
                  '  |' + ''.join(chr(b) if 32 <= b < 127 else '.' for b in row) + '|')

json.dump({'image_base': image_base,
           'pairs': [[a.decode(), m.decode(), ar, mr] for a, m, ar, mr in pairs],
           'refs': {str(ar): [[n, va, o] for n, va, o in v] for ar, v in refs.items()}},
          open(OUT, 'w'), indent=1)
print(f'\n→ {OUT}')
