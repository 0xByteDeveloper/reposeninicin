#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-3b: SING TAM BÖLGE LİSTESİ — CRC-KANITLI (Görev 3 kapanışı).
Kaynak: v412s2 yaz_pencere [100k, 119.7M] (tam) + v412s3 [63.75M, 142.75M].
İmza (v413_3a kanıtlandı):
  [0x2f78ec] ← CRC @EIP 0x10b4988e  (bölge CRC sonucu — motor init=0 final-NOT)
  [0x2f78ec] ← taban @EIP 0x10549235 (sonraki bölge tabanı)
  [0x2f7810] ← taban @EIP 0x10b64091 (ayna teyidi)
Çıktı: (sıra, taban, CRC) dizisi → statik koşan-CRC uzunluk çözümü →
  (taban, uzunluk, CRC) kanıtlı tam liste + toplam bayt + imaj yüzdesi.
"""
import json
import struct

W = '/home/z/my-project/work/v393'
YOL = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
D = open(YOL, 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BASE = 0x10000000
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    isim = D[o:o+8].rstrip(b'\x00').decode('latin1')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((isim, va, vsz, rsz, rp))

def va2off(va):
    img = va - BASE
    for isim, sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            d = img - sva
            if d < rsz:
                return rp + d
    return None

MASTER = []
for i in range(256):
    c = i
    for _ in range(8):
        c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
    MASTER.append(c)

# ---- (1) olay çıkarma ----
def cek(dosya, insn_lo=0, insn_hi=10**12):
    crc, taban = [], []
    for r in json.load(open(dosya)):
        if not (insn_lo <= r[0] <= insn_hi):
            continue
        if r[1] == '0x2f78ec':
            v = int(r[3], 16)
            if r[4] == '0x10b4988e':
                crc.append((r[0], v))
            elif r[4] == '0x10549235':
                taban.append((r[0], v))
    return crc, taban

crc_s2, taban_s2 = cek(f'{W}/v412s2_yaz_pencere.json', 0, 119_700_000)
crc_s3, taban_s3 = cek(f'{W}/v412s3_yaz_pencere.json', 119_700_000, 142_800_000)
print(f's2: {len(crc_s2)} CRC, {len(taban_s2)} taban  (#{taban_s2[0][0]:,}+)')
print(f's3: {len(crc_s3)} CRC, {len(taban_s3)} taban')

crc = crc_s2 + crc_s3
taban = taban_s2 + taban_s3
crc.sort(); taban.sort()
print(f'toplam: {len(crc)} CRC, {len(taban)} taban')

# ---- (2) taban ↔ CRC eşleştirme ----
# sıralı akış: taban_i yazımı, bölge süpürülür, CRC_i yazımı, taban_{i+1}...
# her CRC'den SONRAKİ ilk taban = sonraki bölge; CRC'den ÖNCEKİ son taban = bölgenin kendisi
olaylar = sorted([(t, 'T', v) for t, v in taban] + [(t, 'C', v) for t, v in crc])
bolgeler = []          # (taban, crc, insn_taban, insn_crc)
cur_taban = None
cur_t_insn = None
for t, tur, v in olaylar:
    if tur == 'T':
        cur_taban, cur_t_insn = v, t
    else:
        if cur_taban is not None:
            bolgeler.append((cur_taban, v, cur_t_insn, t))
            cur_taban = None
print(f'eşleşen (taban, CRC) çifti: {len(bolgeler)}')

# ---- (3) statik uzunluk çözümü: koşan CRC ----
def uzunluk_bul(taban, crc_beklenen, maks=4_000_000):
    off = va2off(taban)
    if off is None:
        return None
    s = 0
    for i in range(maks):
        if off + i >= len(D):
            break
        b = D[off + i]
        s = MASTER[(s ^ b) & 0xFF] ^ (s >> 8)
        if (s ^ 0xFFFFFFFF) & 0xFFFFFFFF == crc_beklenen:
            return i + 1
    return None

sonuc = []
uyum = uyumsuz = 0
for i, (tb, cr, ti, ci) in enumerate(bolgeler, 1):
    L = uzunluk_bul(tb, cr)
    if L:
        sonuc.append({'sira': i, 'taban': hex(tb), 'uzunluk': L,
                      'crc': hex(cr), 'insn_taban': ti, 'insn_crc': ci})
        uyum += 1
    else:
        sonuc.append({'sira': i, 'taban': hex(tb), 'uzunluk': None,
                      'crc': hex(cr), 'insn_taban': ti, 'insn_crc': ci})
        uyumsuz += 1

print(f'CRC-kanıtlı: {uyum} · kanıtlanamayan: {uyumsuz}')
toplam = sum(r['uzunluk'] for r in sonuc if r['uzunluk'])
print(f'TOPLAM KANITLI BAYT: {toplam:,} / imaj {len(D):,} = %{100*toplam/len(D):.1f}')
print()
print('İLK 12:')
for r in sonuc[:12]:
    L = f"{r['uzunluk']:,}" if r['uzunluk'] else 'KANITSIZ'
    print(f"  {r['sira']:3d}. {r['taban']} × {L}  crc={r['crc']}  #{r['insn_crc']:,}")
print('SON 8:')
for r in sonuc[-8:]:
    L = f"{r['uzunluk']:,}" if r['uzunluk'] else 'KANITSIZ'
    print(f"  {r['sira']:3d}. {r['taban']} × {L}  crc={r['crc']}  #{r['insn_crc']:,}")

json.dump(sonuc, open(f'{W}/v413_3b_sing_bolge_crc_kanitli.json', 'w'), indent=1)
print(f'\nyazıldı: v413_3b_sing_bolge_crc_kanitli.json')
