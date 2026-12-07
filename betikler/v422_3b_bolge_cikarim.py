#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-3b: 16M İZ-UFKU BÖLGE ÇIKARIMI — bölge 30+ (34 yeni commit) +
bölge-29 öngörü kapanışı.

V422-3a bulgusu: yazma halkası 60.000 kayıt kapasiteli — 16M koşusunda
döndü; 0-8.36M yazmaları kayboldu (ring-dersi). İz birebir (7.999.999/7.999.999
= determinizm kanıtı) → commit değerleri İZDEN çıkarılır:
  · commit talimatı: EIP 0x106141e9 → SONRAKİ satırın ECX'i = yazılan crc
  · yürüyüş-başı: commit(k-1)+39.400 sonrası İLK döngü-A (EIP 0x10721d6d)
    girişi; EAX=taban, EDX=boyut (v421_7b deseni)
  · statik değer-kanıtı: crc_aile(oku(taban, boyut)) == commit crc
    (V411 formülü: CRC-32 init=0 final=^FF)
"""
import json
import struct

W = '/home/z/my-project/work/v393'
CE = 0x106141e9          # commit EIP
DA = 0x10721d6d          # döngü-A EIP

# ---- statik imaj okuma (V411 deseni) ----
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def oku(adres, n):
    img = adres - 0x10000000
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                al = min(n, rsz - d)
                return D[rp + d:rp + d + al]
    return b'\x00' * n


MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)


def crc_aile(data):
    s = 0
    for b in data:
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
    return (s ^ 0xFFFFFFFF) & 0xFFFFFFFF


# ---- 1) izden TÜM commit'leri çıkar (previous-line deseni: önceki satır
# EIP 0x106141e9 ise ŞU ANKİ satırın ECX'i = yazılan crc; nxt-tüketme yok) ----
commits = []       # (insn, ecx_commit)
with open(f'{W}/v422t9_tamiz.txt') as f:
    onceki = None
    for i, line in enumerate(f, 1):
        p = line.split()
        if onceki is not None and onceki[1] == '106141e9':
            commits.append((i - 1, int(p[4], 16)))   # ECX = p[4]
        onceki = p
        if i % 2_000_000 == 0:
            print(f'  iz tarama {i:,} · commit {len(commits)}', flush=True)
print(f'TOPlam commit (16M izi): {len(commits)}')

# ---- 2) bölge-29 kontrolü (8M koşusunda ring-dışı kalan) ----
b29 = [c for c in commits if 8_100_000 < c[0] < 8_200_000]
print(f'bölge-29 commit: {b29} (öngörü: #8.133.785 · 0x3032dad5)')

# ---- 3) 8M sonrası commitler = bölge 30+ ----
yeni = [c for c in commits if c[0] > 8_200_000]
print(f'bölge 30+ aday commit: {len(yeni)}')

# ---- 4) her yeni commit için yürüyüş-başı tespiti ----
# döngü-A girişlerini topla (izde ikinci tarama) — EDX = p[5] (V421 dersi)
dongu_a = []       # (insn, eax, edx)
with open(f'{W}/v422t9_tamiz.txt') as f:
    for i, line in enumerate(f, 1):
        if i < 8_200_000:
            continue
        p = line.split()
        if p[1] == '10721d6d':
            dongu_a.append((i, int(p[2], 16), int(p[5], 16)))
        if i % 2_000_000 == 0:
            print(f'  döngü-A tarama {i:,} · {len(dongu_a):,} giriş',
                  flush=True)
print(f'döngü-A girişi (8.2M+): {len(dongu_a):,}')

# commit(k-1) referansları: bölge-29 #8.133.784 + yeni commit listesi
tum_ref = [(8_133_784, 0x3032dad5)] + yeni
bolgeler_yeni = []
for k, (ci, cv) in enumerate(yeni):
    onceki_insn = tum_ref[k][0]      # bir önceki commit insn
    # yürüyüş-başı: onceki_insn+39.400 sonrası İLK döngü-A
    aday = [d for d in dongu_a if d[0] > onceki_insn + 39_400
            and d[0] < ci]
    if not aday:
        bolgeler_yeni.append({'bolge': 30 + k, 'commit_insn': ci,
                              'crc': hex(cv), 'yuruyus_basi': None})
        continue
    bas = aday[0]
    taban, boyut = bas[1], bas[2]
    statik = crc_aile(oku(taban, boyut))
    bolgeler_yeni.append({
        'bolge': 30 + k, 'commit_insn': ci, 'crc': hex(cv),
        'yuruyus_basi': bas[0], 'taban': hex(taban), 'boyut': boyut,
        'statik_crc': hex(statik), 'deger_kaniti': statik == cv})

print(f'\n=== BÖLGE 30+ TABLOSU ({len(bolgeler_yeni)}) ===')
kanitli = 0
for b in bolgeler_yeni:
    ok = b.get('deger_kaniti')
    if ok:
        kanitli += 1
    print(f"  b{b['bolge']:>2} @{b['commit_insn']:>9,} crc {b['crc']} "
          f"taban {b.get('taban','?'):>10} boyut {b.get('boyut','?'):>7} "
          f"{'✓' if ok else '? yürüyüş-başı yok' if not b.get('yuruyus_basi') else '✗ '+b.get('statik_crc','')}")
print(f'değer-kanıtı: {kanitli}/{len(bolgeler_yeni)}')

json.dump({'bolge29': {'commit_insn': b29[0][0] if b29 else None,
                       'crc': hex(b29[0][1]) if b29 else None,
                       'ongoru': '0x3032dad5 @#8133785',
                       'eslesti': bool(b29 and b29[0][1] == 0x3032dad5)},
           'bolge30_plus': bolgeler_yeni,
           'deger_kanitli': kanitli, 'toplam_yeni': len(bolgeler_yeni)},
          open(f'{W}/v422_3b_bolge30_63.json', 'w'), indent=1)
print(f'→ v422_3b_bolge30_63.json')
