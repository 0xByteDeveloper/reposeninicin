#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V468-0b KEŞİF: PACKER_INFO (Src=RVA) + akış decode + akış-içi import
saldırısı + OEP dword araması."""
import json
import lzma
import struct

BIN_DIR = '/home/z/my-project/work/binaries'
LZMA_PROPS = b'\x5d\x00\x00\x00\x01'
FILTRE = [{'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24,
           'lc': 3, 'lp': 0, 'pb': 2}]
OEP_BILINEN = {'MOB': 0x10009EB0, 'SING': 0x1005F070}   # VA (Y60/Y63)
TABLO_BILINEN = {'MOB': 0x22f86c, 'SING': 0x255789}     # ham ofset (K2)


def pe_ayristir(veri):
    e_lfanew = struct.unpack_from('<I', veri, 0x3c)[0]
    n_bolum = struct.unpack_from('<H', veri, e_lfanew + 6)[0]
    karakteristik = struct.unpack_from('<H', veri, e_lfanew + 22)[0]
    opt_boyut = struct.unpack_from('<H', veri, e_lfanew + 20)[0]
    opt = e_lfanew + 24
    ep_rva = struct.unpack_from('<I', veri, opt + 16)[0]
    taban = struct.unpack_from('<I', veri, opt + 28)[0]
    bolumler = []
    bt = opt + opt_boyut
    for i in range(n_bolum):
        o = bt + i * 40
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', errors='replace')
        vsz, va, rsz = struct.unpack_from('<III', veri, o + 8)
        ham = struct.unpack_from('<I', veri, o + 20)[0]
        bolumler.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz,
                         'ham': ham})
    return {'ep_rva': ep_rva, 'taban': taban, 'bolumler': bolumler,
            'dll': bool(karakteristik & 0x2000)}


def rva_ham(pe, rva):
    for b in pe['bolumler']:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz'], 1):
            d = rva - b['va']
            if d < b['rsz']:
                return b['ham'] + d
            return None  # sanal bölge — ham karşılığı yok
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


def saldiri_4dilim(buf, pt, sinir=3):
    """Tam 4-dilim (>=25 bayt bilinen metin)."""
    sonuc = []
    konum = 0
    while True:
        k = buf.find(bytes([pt[0]]), konum)
        if k < 0 or k + len(pt) > len(buf):
            break
        konum = k + 1
        enc = buf[k:k + len(pt)]
        b0 = enc[0] ^ pt[0]
        b8 = ((enc[8] ^ pt[8]) - 8) & 0xFF
        b16 = ((enc[16] ^ pt[16]) - 16) & 0xFF
        b24 = ((enc[24] ^ pt[24]) - 24) & 0xFF
        key = b0 | (b24 << 8) | (b16 << 16) | (b8 << 24)
        tamam = True
        for i in range(1, len(pt)):
            if i % 8 == 0 and i <= 24:
                continue
            if enc[i] ^ ((rotl32(key, i) + i) & 0xFF) != pt[i]:
                tamam = False
                break
        if tamam:
            sonuc.append({'konum': k, 'key': hex(key)})
            if len(sonuc) >= sinir:
                break
    return sonuc


def saldiri_3dilim(buf, pt, sinir=3):
    """3-dilim (>=17 bayt): key[0],key[2],key[3] türetilir; key[1] 256 aday."""
    sonuc = []
    konum = 0
    while True:
        k = buf.find(bytes([pt[0]]), konum)
        if k < 0 or k + len(pt) > len(buf):
            break
        konum = k + 1
        enc = buf[k:k + len(pt)]
        b0 = enc[0] ^ pt[0]
        b16 = ((enc[16] ^ pt[16]) - 16) & 0xFF
        b8 = ((enc[8] ^ pt[8]) - 8) & 0xFF   # key[3]
        for k1 in range(256):
            key = b0 | (k1 << 8) | (b16 << 16) | (b8 << 24)
            tamam = True
            for i in range(1, len(pt)):
                if i in (8, 16):
                    continue
                if enc[i] ^ ((rotl32(key, i) + i) & 0xFF) != pt[i]:
                    tamam = False
                    break
            if tamam:
                sonuc.append({'konum': k, 'key': hex(key),
                              'key1_brute': k1})
                break
        if len(sonuc) >= sinir:
            break
    return sonuc


def zincir_say(buf, key, baslangic, pencere=8192):
    a = max(0, baslangic - pencere)
    b = min(len(buf), baslangic + pencere)
    coz = bytes(buf[i] ^ ((rotl32(key, i) + i) & 0xFF)
                for i in range(a, b))
    say, uzun = 0, 0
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


def isle(etiket, yol):
    veri = open(yol, 'rb').read()
    pe = pe_ayristir(veri)
    kayit = {'dosya': etiket}
    # ---- PACKER_INFO tablosu (bilinen konum) → girdiler ----
    t = TABLO_BILINEN[etiket]
    girdiler = []
    for i in range(64):
        src, dst = struct.unpack_from('<II', veri, t + i * 8)
        girdiler.append((src, dst))
    kayit['tablo_girdileri'] = [
        {'i': i, 'src_rva': hex(s), 'dst': hex(d)} for i, (s, d)
        in enumerate(girdiler)][:24]
    # ---- akış decode (src= RVA → ham) ----
    akislar = []
    buf_birlesik = bytearray()
    for i, (src, dst) in enumerate(girdiler):
        if dst == 5:
            continue  # props girdisi
        if src == 0 or dst == 0:
            break
        ham = rva_ham(pe, src)
        if ham is None:
            akislar.append({'i': i, 'src_rva': hex(src), 'hata': 'ham yok'})
            continue
        cikti, hata = lzma_coz(veri, ham)
        akislar.append({'i': i, 'src_rva': hex(src), 'src_ham': hex(ham),
                        'dst': hex(dst),
                        'uzunluk': len(cikti) if cikti else 0,
                        'hata': hata})
        if cikti:
            akislar[-1]['ilk16'] = cikti[:16].hex()
            buf_birlesik += cikti
    kayit['akislar'] = akislar
    # ---- OEP dword araması ----
    oep_va = OEP_BILINEN[etiket]
    oep_rva = oep_va - pe['taban']
    ep_rva = pe['ep_rva']
    kayit['oep'] = {'va': hex(oep_va), 'rva': hex(oep_rva)}
    va_konumlar, rva_konumlar = [], []
    k = 0
    desen_va = struct.pack('<I', oep_va)
    while True:
        k = veri.find(desen_va, k)
        if k < 0:
            break
        va_konumlar.append(k)
        k += 1
    k = 0
    desen_rva = struct.pack('<I', oep_rva)
    while True:
        k = veri.find(desen_rva, k)
        if k < 0:
            break
        rva_konumlar.append(k)
        k += 1
    kayit['oep_va_dword_konumlari'] = [hex(x) for x in va_konumlar]
    kayit['oep_rva_dword_konumlari_ilk12'] = [hex(x) for x in rva_konumlar[:12]]
    # EP'ye yakınlık (ham uzayda EP hangi bölgede?)
    ep_ham = rva_ham(pe, ep_rva)
    kayit['ep_ham'] = hex(ep_ham) if ep_ham else None
    if ep_ham:
        kayit['oep_dword_ep_yakini'] = [
            {'konum': hex(x), 'uzaklik_ep': hex(x - ep_ham)}
            for x in (va_konumlar + rva_konumlar)
            if abs(x - ep_ham) < 0x4000]
    # ---- import saldırısı: ham dosya + birleşik akış ----
    kayit['import_ham4'] = saldiri_4dilim(
        veri, b'api-ms-win-crt-runtime-l1-1-0.dll', sinir=2)
    if buf_birlesik:
        kayit['import_akis4'] = saldiri_4dilim(
            bytes(buf_birlesik), b'api-ms-win-crt-runtime-l1-1-0.dll', sinir=2)
        kayit['import_akis3_mob'] = saldiri_3dilim(
            bytes(buf_birlesik), b'D3DCOMPILER_43.dll', sinir=2)
        # zincir doğrulama
        for anahtar in ('import_akis4', 'import_akis3_mob'):
            for blg in kayit.get(anahtar, []):
                blg['zincir'] = zincir_say(
                    bytes(buf_birlesik), int(blg['key'], 16), blg['konum'])
    return kayit


if __name__ == '__main__':
    rapor = [isle('MOB', f'{BIN_DIR}/metin2-mobware-v3.dll'),
             isle('SING', f'{BIN_DIR}/Singularity_final.dll')]
    print(json.dumps(rapor, indent=1, ensure_ascii=False))
