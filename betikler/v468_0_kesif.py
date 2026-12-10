#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V468-0 KEŞİF: 5-adım reçetenin gerçek ikililerde canlı doğrulanması.

Kanıtlanacaklar:
  K1  PE ayrıştırma 4 ikilide (bölüm tabloları + EP)
  K2  LZMA props konumları + PACKER_INFO tablosu (Src=ham-ofset mi RVA mı?)
  K3  LZMA FORMAT_RAW decode → akış sayısı, boyutlar, Dst haritası
  K4  Import known-plaintext saldırısı (Y17) → key + konum
  K5  OEP: altın UNPACKED dosyaların EP'si + packed içinde OEP dword arama
"""
import json
import lzma
import struct

BIN_DIR = '/home/z/my-project/work/binaries'
DOSYALAR = {
    'MOB': f'{BIN_DIR}/metin2-mobware-v3.dll',
    'SING': f'{BIN_DIR}/Singularity_final.dll',
    'MOB_UNPACKED': f'{BIN_DIR}/metin2-mobware-v3.UNPACKED.dll',
    'SING_UNPACKED': f'{BIN_DIR}/Singularity_final.UNPACKED.dll',
}
LZMA_PROPS = b'\x5d\x00\x00\x00\x01'
FILTRE = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
           'lc': 3, 'lp': 0, 'pb': 2}]

BILINEN_METINLER = [
    'api-ms-win-crt-environment-l1-1-0.dll',
    'api-ms-win-crt-runtime-l1-1-0.dll',
    'api-ms-win-crt-stdio-l1-1-0.dll',
    'api-ms-win-crt-math-l1-1-0.dll',
    'api-ms-win-crt-convert-l1-1-0.dll',
    'api-ms-win-crt-string-l1-1-0.dll',
    'api-ms-win-crt-locale-l1-1-0.dll',
    'api-ms-win-crt-filesystem-l1-1-0.dll',
    'api-ms-win-crt-time-l1-1-0.dll',
    'api-ms-win-crt-heap-l1-1-0.dll',
    'api-ms-win-crt-process-l1-1-0.dll',
    'api-ms-win-crt-utility-l1-1-0.dll',
    'api-ms-win-crt-multibyte-l1-1-0.dll',
    'api-ms-win-crt-conio-l1-1-0.dll',
]


def pe_ayristir(veri):
    e_lfanew = struct.unpack_from('<I', veri, 0x3c)[0]
    n_bolum = struct.unpack_from('<H', veri, e_lfanew + 6)[0]
    karakteristik = struct.unpack_from('<H', veri, e_lfanew + 22)[0]
    opt_boyut = struct.unpack_from('<H', veri, e_lfanew + 20)[0]
    opt = e_lfanew + 24
    ep_rva = struct.unpack_from('<I', veri, opt + 16)[0]
    bolumler = []
    bt = opt + opt_boyut
    for i in range(n_bolum):
        o = bt + i * 40
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', errors='replace')
        vsz, va, rsz = struct.unpack_from('<III', veri, o + 8)
        ham = struct.unpack_from('<I', veri, o + 20)[0]
        bolumler.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz,
                         'ham': ham})
    return {'ep_rva': ep_rva, 'bolumler': bolumler,
            'dll': bool(karakteristik & 0x2000)}


def rva_bul(pe, rva):
    for b in pe['bolumler']:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz'], 1):
            return b['ham'] + (rva - b['va']), b
    return None, None


def ham_bolum_bul(pe, ham):
    for b in pe['bolumler']:
        if b['rsz'] > 0 and b['ham'] <= ham < b['ham'] + b['rsz']:
            return b
    return None


def lzma_coz(veri, kaynak):
    try:
        d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=FILTRE)
        return d.decompress(veri[kaynak:], max_length=512 * 1024 * 1024), None
    except Exception as e:
        return None, f'{type(e).__name__}: {e}'


def rotl32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def import_saldiri(veri, bilinen=BILINEN_METINLER):
    """Y17: 4-dilim key türet + 25 bağımsız bayt doğrulama."""
    sonuc = []
    for metin in bilinen:
        pt = metin.encode('ascii')
        if len(pt) < 25:
            continue
        konum = 0
        while True:
            k = veri.find(bytes([pt[0]]), konum)
            if k < 0 or k + len(pt) > len(veri):
                break
            konum = k + 1
            enc = veri[k:k + len(pt)]
            b0 = enc[0] ^ pt[0]
            b8 = ((enc[8] ^ pt[8]) - 8) & 0xFF
            b16 = ((enc[16] ^ pt[16]) - 16) & 0xFF
            b24 = ((enc[24] ^ pt[24]) - 24) & 0xFF
            key = b0 | (b24 << 8) | (b16 << 16) | (b8 << 24)
            tamam = True
            for i in range(1, len(pt)):
                if i % 8 == 0 and i <= 24:
                    continue  # dilim konumları türetmede kullanıldı
                if enc[i] ^ ((rotl32(key, i) + i) & 0xFF) != pt[i]:
                    tamam = False
                    break
            if tamam:
                sonuc.append({'metin': metin, 'konum': hex(k),
                              'key': hex(key)})
                if len(sonuc) >= 4:
                    return sonuc
    return sonuc


def zincir_say(veri, key, baslangic, geri_uzunluk=4096, ileri_uzunluk=4096):
    """Key doğrulanınca çevredeki çözülen string sayısı (zincir-filtre)."""
    a = max(0, baslangic - geri_uzunluk)
    b = min(len(veri), baslangic + ileri_uzunluk)
    coz = bytes(veri[i] ^ ((rotl32(key, i - 0) + i) & 0xFF)
                for i in range(a, b))
    # dizge: yazdırılabilir sıralar >= 6
    say = 0
    uzun = 0
    for bayt in coz:
        if 0x20 <= bayt < 0x7F:
            uzun += 1
        else:
            if uzun >= 6:
                say += 1
            uzun = 0
    if uzun >= 6:
        say += 1
    return say


def anahtar():
    rapor = {}
    for etiket, yol in DOSYALAR.items():
        veri = open(yol, 'rb').read()
        pe = pe_ayristir(veri)
        kayit = {'boyut': len(veri), 'ep_rva': hex(pe['ep_rva']),
                 'dll': pe['dll'],
                 'bolumler': [{'ad': b['ad'], 'vsz': hex(b['vsz']),
                               'va': hex(b['va']), 'rsz': hex(b['rsz']),
                               'ham': hex(b['ham'])} for b in pe['bolumler']]}
        if 'UNPACKED' not in etiket:
            # ---- K2: props + PACKER_INFO ----
            props_konumlar = [i for i in range(len(veri) - 5)
                              if veri[i:i + 5] == LZMA_PROPS]
            kayit['lzma_props'] = [hex(k) for k in props_konumlar]
            adaylar = []
            for p in props_konumlar:
                src_adaylari = {'ham': p}
                b = ham_bolum_bul(pe, p)
                if b:
                    src_adaylari['rva'] = b['va'] + (p - b['ham'])
                for etiket2, src in src_adaylari.items():
                    for k in range(len(veri) - 8):
                        if (struct.unpack_from('<I', veri, k)[0] == src
                                and struct.unpack_from('<I', veri, k + 4)[0] == 5):
                            adaylar.append({'props': hex(p), 'yorum': etiket2,
                                            'tablo_ham': hex(k)})
            kayit['packer_info_adaylari'] = adaylar
            # ---- K3: tablo oku + decode ----
            akislar = []
            for ad in adaylar:
                t = int(ad['tablo_ham'], 16)
                girdiler = []
                for i in range(48):
                    src, dst = struct.unpack_from('<II', veri, t + i * 8)
                    girdiler.append((src, dst))
                gecerli = []
                for src, dst in girdiler:
                    if dst == 5:
                        continue
                    if src == 0 or dst == 0 or src >= len(veri):
                        continue
                    cikti, hata = lzma_coz(veri, src)
                    if cikti and len(cikti) > 0:
                        gecerli.append({'src': hex(src), 'dst': hex(dst),
                                        'uzunluk': len(cikti),
                                        'ilk8': cikti[:8].hex()})
                if len(gecerli) >= 2:
                    akislar = gecerli
                    kayit['aktif_tablo'] = ad
                    break
            kayit['lzma_akislari'] = akislar
            # ---- K4: import saldırısı ----
            kayit['import_bulgu'] = import_saldiri(veri)
            for blg in kayit['import_bulgu']:
                blg['zincir'] = zincir_say(veri, int(blg['key'], 16),
                                           int(blg['konum'], 16))
        rapor[etiket] = kayit
    return rapor


if __name__ == '__main__':
    r = anahtar()
    print(json.dumps(r, indent=1, ensure_ascii=False))
