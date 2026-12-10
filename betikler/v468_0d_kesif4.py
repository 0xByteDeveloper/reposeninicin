#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V468-0d: (1) tam akış eşitliği (bayt-bayt, tamamı), (2) packed vs altın
başlık difi — yeniden-inşa kuralının çıkarılması, (3) altın dosyanın birebir
yeniden üretilebilirlik denemesi."""
import hashlib
import lzma
import struct

BIN = '/home/z/my-project/work/binaries'
FILTRE = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
           'lc': 3, 'lp': 0, 'pb': 2}]
TABLO = {'MOB': 0x22f86c, 'SING': 0x255789}
DOSYA = {'MOB': ('metin2-mobware-v3.dll',
                 'metin2-mobware-v3.UNPACKED.dll'),
         'SING': ('Singularity_final.dll', 'Singularity_final.UNPACKED.dll')}


def bolumler(veri):
    e = struct.unpack_from('<I', veri, 0x3c)[0]
    n = struct.unpack_from('<H', veri, e + 6)[0]
    ob = struct.unpack_from('<H', veri, e + 20)[0]
    fa = struct.unpack_from('<I', veri, e + 24 + 36)[0]
    bs = []
    for i in range(n):
        o = e + 24 + ob + i * 40
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', 'replace')
        vsz, va, rsz = struct.unpack_from('<III', veri, o + 8)
        ham = struct.unpack_from('<I', veri, o + 20)[0]
        bs.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz, 'ham': ham})
    return bs, fa


def rva_ham(bs, rva):
    for b in bs:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz'], 1):
            d = rva - b['va']
            if d < b['rsz']:
                return b['ham'] + d
    return None


def isle(etiket):
    pak_yol, acik_yol = DOSYA[etiket]
    v = open(f'{BIN}/{pak_yol}', 'rb').read()
    altin = open(f'{BIN}/{acik_yol}', 'rb').read()
    bs, fa = bolumler(v)
    bsa, _ = bolumler(altin)
    rapor = {'dosya': etiket, 'fa': hex(fa)}

    t = TABLO[etiket]
    akislar = []
    for i in range(8):
        src, dst = struct.unpack_from('<II', v, t + i * 8)
        if dst == 5:
            continue
        ham = rva_ham(bs, src)
        if ham is None:
            break
        d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTRE)
        cikti = d.decompress(v[ham:], max_length=512 * 1024 * 1024)
        if not cikti:
            break
        akislar.append((dst, cikti))

    # 1) tam eşitlik
    for dst, cikti in akislar:
        bolum = next((b for b in bsa if b['va'] == dst and b['rsz'] > 0), None)
        if bolum is None:
            rapor.setdefault('tam_esitlik', {})[hex(dst)] = 'altın bölüm yok'
            continue
        altin_icerik = altin[bolum['ham']:bolum['ham'] + bolum['rsz']]
        rapor.setdefault('tam_esitlik', {})[hex(dst)] = {
            'uzunluklar': (len(cikti), len(altin_icerik)),
            'tam_esit': cikti == altin_icerik,
        }

    # 2) başlık difi (0x400'a kadar — ilk bölüm verisi öncesi)
    farklar = []
    for i in range(0, 0x400, 4):
        a = struct.unpack_from('<I', v, i)[0]
        b = struct.unpack_from('<I', altin, i)[0]
        if a != b:
            farklar.append({'ofset': hex(i), 'packed': hex(a),
                            'altin': hex(b)})
    rapor['baslik_farklari'] = farklar

    # 3) bölüm tablosu yan yana
    rapor['bolum_tablo_pak'] = [{'ad': b['ad'], 'vsz': hex(b['vsz']),
                                 'rsz': hex(b['rsz']), 'ham': hex(b['ham'])}
                                for b in bs]
    rapor['bolum_tablo_altin'] = [{'ad': b['ad'], 'vsz': hex(b['vsz']),
                                   'rsz': hex(b['rsz']), 'ham': hex(b['ham'])}
                                  for b in bsa]
    rapor['altin_sha256'] = hashlib.sha256(altin).hexdigest()
    rapor['packed_sha256'] = hashlib.sha256(v).hexdigest()
    return rapor


if __name__ == '__main__':
    import json
    print(json.dumps([isle('MOB'), isle('SING')], indent=1,
                     ensure_ascii=False))
