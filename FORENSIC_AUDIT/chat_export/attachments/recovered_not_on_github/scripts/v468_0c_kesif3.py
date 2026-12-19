#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V468-0c KEŞİF: (1) çözülen akışlarda düzmetin DLL/fonksiyon taraması,
(2) MOB/SING OEP 32/32 doğrulaması (decoded .text vs altın UNPACKED),
(3) .UzA1 IAT bölgesi incelemesi, (4) akış→altın bölüm karşılaştırması."""
import json
import lzma
import re
import struct

BIN = '/home/z/my-project/work/binaries'
LZMA_PROPS = b'\x5d\x00\x00\x00\x01'
FILTRE = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
           'lc': 3, 'lp': 0, 'pb': 2}]
TABLO = {'MOB': 0x22f86c, 'SING': 0x255789}
OEP_RVA = {'MOB': 0x9EB0, 'SING': 0x5F070}
DOSYA = {'MOB': ('metin2-mobware-v3.dll',
                 'metin2-mobware-v3.UNPACKED.dll'),
         'SING': ('Singularity_final.dll', 'Singularity_final.UNPACKED.dll')}


def pe_bolumler(veri):
    e = struct.unpack_from('<I', veri, 0x3c)[0]
    n = struct.unpack_from('<H', veri, e + 6)[0]
    ob = struct.unpack_from('<H', veri, e + 20)[0]
    bs = []
    for i in range(n):
        o = e + 24 + ob + i * 40
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', 'replace')
        vsz, va, rsz, ham = struct.unpack_from('<IIII', veri, o + 8)[:4] \
            if False else (*struct.unpack_from('<III', veri, o + 8),
                           struct.unpack_from('<I', veri, o + 20)[0])
        bs.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz, 'ham': ham})
    return bs


def rva_ham(bs, rva):
    for b in bs:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz'], 1):
            d = rva - b['va']
            if d < b['rsz']:
                return b['ham'] + d
    return None


def coz(v, src):
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTRE)
    return d.decompress(v[src:], max_length=512 * 1024 * 1024)


def isle(etiket):
    pak_yol, acik_yol = DOSYA[etiket]
    v = open(f'{BIN}/{pak_yol}', 'rb').read()
    altin = open(f'{BIN}/{acik_yol}', 'rb').read()
    bs_pak = pe_bolumler(v)
    bs_acik = pe_bolumler(altin)
    rapor = {'dosya': etiket}

    # akışları çöz
    t = TABLO[etiket]
    akislar = []
    for i in range(8):
        src, dst = struct.unpack_from('<II', v, t + i * 8)
        if dst == 5:
            continue
        if src == 0 and dst == 0:
            break
        ham = rva_ham(bs_pak, src)
        if ham is None:
            break
        try:
            cikti = coz(v, ham)
        except Exception:
            break
        if not cikti:
            break
        akislar.append((dst, cikti))
    rapor['akis_sayisi'] = len(akislar)

    # düzmetin DLL adları her akışta
    dll_bulgu = {}
    for dst, cikti in akislar:
        isimler = sorted(set(m.group(0).decode()
                             for m in re.finditer(rb'[\w\-\.]{4,60}\.dll',
                                                  cikti, re.IGNORECASE)))
        if isimler:
            dll_bulgu[hex(dst)] = isimler
    rapor['duzmetin_dll'] = dll_bulgu

    # fonksiyon-adayı string sayısı (ilk akışta)
    for dst, cikti in akislar:
        adaylar = re.findall(rb'[\x20-\x7e]{6,64}', cikti[:0x20000])
        rapor.setdefault('ilk32k_string_sayisi', {})[hex(dst)] = len(adaylar)

    # akış → altın bölüm bayt-karşılaştırması (ilk 64KB + son 4KB)
    kars = []
    for dst, cikti in akislar:
        bolum = next((b for b in bs_acik
                      if b['va'] == dst and b['rsz'] > 0), None)
        if not bolum:
            kars.append({'dst': hex(dst), 'altin_bolum': 'YOK'})
            continue
        n = min(len(cikti), bolum['rsz'])
        dilim_uz = min(n, 0x10000)
        esit_bas = (cikti[:dilim_uz] ==
                    altin[bolum['ham']:bolum['ham'] + dilim_uz])
        esit_son = (cikti[n - 0x1000:n] ==
                    altin[bolum['ham'] + n - 0x1000:bolum['ham'] + n])
        kars.append({'dst': hex(dst), 'bolum': bolum['ad'],
                     'cozulen': len(cikti), 'altin_rsz': bolum['rsz'],
                     'ilk64k_esit': esit_bas, 'son4k_esit': esit_son})
    rapor['altin_karsilastirma'] = kars

    # OEP 32/32: decoded .text @OEP_RVA vs altın .text @OEP_RVA
    oep = OEP_RVA[etiket]
    metin_akis = next((c for d, c in akislar if d == 0x1000), None)
    metin_altin_bolum = next((b for b in bs_acik if b['va'] == 0x1000), None)
    if metin_akis and metin_altin_bolum:
        d_off = oep - 0x1000
        a_off = metin_altin_bolum['ham'] + d_off
        d_bayt = metin_akis[d_off:d_off + 32]
        a_bayt = altin[a_off:a_off + 32]
        rapor['oep'] = {
            'rva': hex(oep),
            'decoded_32': d_bayt.hex(),
            'altin_32': a_bayt.hex(),
            'birebir_32': d_bayt == a_bayt,
        }
        # OEP prolog çevresi (önceki 16 bayt — çağıran bağlam)
        rapor['oep']['decoded_onceki16'] = metin_akis[d_off - 16:d_off].hex()

    # SING: .UzA1 içeriği (IAT adayı) — ham 0x400, 0x800 bayt
    if etiket == 'SING':
        uzA1 = v[0x400:0x400 + 0x800]
        rapor['uzA1_ilk64'] = uzA1[:64].hex()
        rapor['uzA1_sifir_olmayan'] = sum(1 for b in uzA1 if b != 0)
        # dword değerleri RVA aralığında mı (IAT deliği = işaretçi tablosu)
        dws = struct.unpack_from('<64I', uzA1, 0)
        rapor['uzA1_dword_ilk16'] = [hex(x) for x in dws[:16]]
    return rapor


if __name__ == '__main__':
    print(json.dumps([isle('MOB'), isle('SING')], indent=1,
                     ensure_ascii=False))
