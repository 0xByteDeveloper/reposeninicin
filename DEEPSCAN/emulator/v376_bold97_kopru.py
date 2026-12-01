#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V376-G: bold97 unicorn_extractor KÖPRÜSÜ + vid-IAT algoritmasının statik verilere uygulanması.

bold97/vmprotect-research tekniği (Y40): Unicorn'da dispatch-tablosuna mem-write hook +
şifre çözme anında yazmaçlardan XOR anahtarını yakalama. Bizim karşılığımız:
  1) KDF döngüsü emülatörde yakalanır (V376_KLO/KHI pencere + tam iz)
  2) Döngü gövdesindeki `mov eax, SEED` talimatından tohum YAZMAÇTAN okunur (bold97 yazmaç-yakalama)
  3) Tohumla TÜM blob statik taranır → isim envanteri (koşuya gerek kalmadan)
Bu script 2. ve 3. adımların genel (yeni DLL'ye uygulanabilir) halidir.

vid-IAT (forum): canlı Windows --pid ile IAT slot doldurulmasını izler.
Statik karşılık: isim envanteri → modül-bazlı import MANİFESTİ →
UNPACKED görüntü için sembol/işaret dosyası (IDA/Ghidra'ya yedirilebilir).
"""
import struct, json, re, sys, os
from collections import Counter, defaultdict
import pefile

M32 = 0xFFFFFFFF
def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x

def key_akisi(seed):
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(264))

def coz(KEY, data, off):
    out = bytearray()
    for i in range(260):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            return (bytes(out), i + 1) if len(out) >= 3 else None
        if not (0x20 < d < 0x7f):
            return None
        out.append(d)
    return None

KELIME = re.compile(r'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')

def envanter(yol, seed):
    KEY = key_akisi(seed)
    pe = pefile.PE(yol); data = open(yol, 'rb').read()
    bul = []
    for s in pe.sections:
        if s.SizeOfRawData == 0:
            continue
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        lo, hi = s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData
        for off in range(lo, hi - 8):
            r = coz(KEY, data, off)
            if r and KELIME.match(r[0].decode('latin-1')):
                bul.append((0x10000000 + s.VirtualAddress + (off - lo), nm,
                            r[0].decode('latin-1'), r[1]))
    return bul

def manifest_uret(bul, yol_cikti, etiket, seed):
    """vid-IAT statik uygulaması: modül → API listesi manifesti."""
    kayit = sorted(bul)
    MOD_SON = ('.dll', '.drv', '.sys')
    grup = defaultdict(list)
    aktif_modul = '(başlangıç/loader)'
    for va, sec, isim, uz in kayit:
        if isim.lower().endswith(MOD_SON) or isim.lower().startswith('api-ms-'):
            aktif_modul = isim
        grup[aktif_modul].append((hex(va), isim))
    toplam = sum(len(v) for v in grup.values())
    out = {
        'arac': 'v376_bold97_kopru + vid-IAT-statik (V376)',
        'hedef': etiket,
        'kdf_seed': hex(seed),
        'kdf_formul': 'dec[i] = ((rol32(SEED, i mod 32) & 0xFF) + i) ^ enc[i]',
        'toplam_isim': len(bul),
        'toplam_modul': sum(1 for k in grup if k != '(başlangıç/loader)'),
        'manifest': {k: [i for _, i in v] for k, v in grup.items()},
        'konumlar': {k: v for k, v in grup.items()},
    }
    json.dump(out, open(yol_cikti, 'w'), indent=1)
    print(f"{etiket}: {len(bul)} isim, {out['toplam_modul']} modül → {yol_cikti}")
    return out

if __name__ == '__main__':
    BASE = '/home/z/my-project'
    IS = [
        ('mob', f'{BASE}/work/binaries/metin2-mobware-v3.dll', 0x37A93A62),
        ('sing', f'{BASE}/work/binaries/Singularity_final.dll', 0x343C3DC2),
    ]
    for et, yol, seed in IS:
        if not os.path.exists(yol):
            continue
        bul = envanter(yol, seed)
        man = manifest_uret(bul, f'{BASE}/download/{et}_import_manifesti.json', et, seed)
        print(f"  modüller: {list(man['manifest'].keys())}")
