#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v364f_kalan_varyantlar.py — RSZ'li (pack'siz) ORJ varyantlarin analizi:
improtprotection / memoryprotection / debugger_* / virtualization_tools / resource / bos.
Her biri icin: .text/.pdata orijinalle karsilastirma + known-plaintext import anahtari + ozel bolumler.
"""
import struct, os, sys, json
sys.path.insert(0, '/home/z/my-project/scripts')
from v364d_statik_unpack import pe_yukle

def rotl32(x, i):
    i %= 32
    return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF

def hizli_key_tara(data, bilinen=b'api-ms-win-crt-environment-l1-1-0.dll', pencere=None):
    n = len(bilinen)
    bas, son = (0, len(data)) if pencere is None else pencere
    ks_hedef = None
    adaylar = []
    for off in range(bas, min(son, len(data) - n)):
        if data[off] ^ bilinen[0] == 0: continue
        b0 = data[off] ^ bilinen[0]
        b8 = (data[off+8] ^ bilinen[8]) - 8
        b16 = (data[off+16] ^ bilinen[16]) - 16
        b24 = (data[off+24] ^ bilinen[24]) - 24
        key = (b0 | (b24 & 0xFF) << 8 | (b16 & 0xFF) << 16 | (b8 & 0xFF) << 24) & 0xFFFFFFFF
        ok = all(((rotl32(key, i) + i) & 0xFF) ^ data[off+i] == bilinen[i] for i in range(n))
        if ok:
            adaylar.append((off, key))
    return adaylar

def bolum_karsilastir(dosya, orj_data, orj_secs, bolum_adi):
    data, ib, ep, secs = pe_yukle(dosya)
    hedef = next((s for s in secs if s[0].lower() == bolum_adi.lower()), None)
    orj_hedef = next((s for s in orj_secs if s[0].lower() == bolum_adi.lower()), None)
    if not hedef or not orj_hedef or hedef[3] == 0:
        return None
    a = data[hedef[4]:hedef[4]+min(hedef[3], orj_hedef[3])]
    b = orj_data[orj_hedef[4]:orj_hedef[4]+len(a)]
    ayni = sum(1 for x, y in zip(a, b) if x == y)
    return ayni, len(a)

def hizli_string_say(data, key, min_uz=6, maks_uz=100):
    ks = bytes(((rotl32(key, i) + i) & 0xFF) for i in range(maks_uz))
    L = len(data); i = 0; sonuc = []
    while i < L - min_uz:
        if 32 <= (data[i] ^ ks[0]) < 127:
            n = 1
            ust = min(maks_uz, L - i)
            while n < ust and 32 <= (data[i+n] ^ ks[n]) < 127:
                n += 1
            if n >= min_uz:
                sonuc.append(bytes(data[i+k] ^ ks[k] for k in range(n)).decode('ascii'))
                i += n; continue
        i += 1
    return sonuc

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries/derlenen'
    orijinal = f'{base}/VMProtect3.9.4/test641.exe'
    orj_data, orj_ib, orj_ep, orj_secs = pe_yukle(orijinal)
    dosyalar = [
        'test641.improtprotection.vmp.exe',
        'test641.memoryprotection.vmp.exe',
        'test641.debugger_usermode.vmp.exe',
        'test641.debugger_usermode_kernelmode.vmp.exe',
        'test641.virtualization_tools.vmp.exe',
        'test641.resourceprotection.vmp.exe',
        'test641.vmp_bos.exe',
    ]
    print(f"{'VARYANT':44s} {'BOYUT':>9s} {'BOLUM SAYISI':>12s} {'EP':>10s} {'.text':>14s} {'.pdata':>14s} KEY")
    print('-' * 130)
    rapor = []
    for ad in dosyalar:
        dosya = f'{base}/VMProtect3.9.4/{ad}'
        data, ib, ep, secs = pe_yukle(dosya)
        text_r = bolum_karsilastir(dosya, orj_data, orj_secs, '.text')
        pdata_r = bolum_karsilastir(dosya, orj_data, orj_secs, '.pdata')
        # import anahtari: .rdata bolgesinde tara (hizli)
        rdata = next((s for s in secs if s[0].lower() == '.rdata'), None)
        key_sonuc = []
        if rdata and rdata[3] > 0:
            pencere = (rdata[4], rdata[4] + rdata[3])
            key_sonuc = hizli_key_tara(data, pencere=pencere)
            if not key_sonuc:
                # tum dosyada dene (buyuk bolumlerde olabilir)
                key_sonuc = hizli_key_tara(data, pencere=(0, min(len(data), 0x2000000)))
        key_str = hex(key_sonuc[0][1]) if key_sonuc else '-'
        tr = f"{text_r[0]}/{text_r[1]}" if text_r else 'SANAL'
        pr = f"{pdata_r[0]}/{pdata_r[1]}" if pdata_r else 'SANAL'
        print(f"{ad:44s} {len(data):>9d} {len(secs):>12d} {hex(ep):>10s} {tr:>14s} {pr:>14s} {key_str}")
        rapor.append(dict(ad=ad, boyut=len(data), bolum=[s[0] for s in secs], ep=hex(ep),
                          text=text_r, pdata=pdata_r, key=key_str,
                          key_off=hex(key_sonuc[0][0]) if key_sonuc else None))
        # ozel bolumleri listele (orijinalde olmayanlar)
        orj_adlar = {s[0].lower() for s in orj_secs}
        yeni = [s for s in secs if s[0].lower() not in orj_adlar]
        if yeni:
            print(f"    yeni bolumler: {[(s[0], hex(s[2]), hex(s[3])) for s in yeni]}")
        # key bulunduysa ornek stringler
        if key_sonuc:
            ornek = hizli_string_say(data[:0x200000] if len(data) > 0x200000 else data, key_sonuc[0][1], min_uz=8)
            dlller = [s for s in ornek if s.lower().endswith(('.dll', '.sys'))]
            print(f"    string ornekleri ({len(ornek)} cozulen, {len(dlller)} dll/sys): {dlller[:8]}")
    json.dump(rapor, open('/home/z/my-project/work/binaries/kalan_varyant_rapor.json', 'w'), indent=1)
    print("\n[kaydedildi] kalan_varyant_rapor.json")
