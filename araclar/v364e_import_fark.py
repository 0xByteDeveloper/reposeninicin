#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v364e_import_fark.py — Y17: kirilan anahtarla tum sifreli stringleri coz (zincir-filtre)
+ Y6.5: .text farklarinin uc bilincli kategoriye ayrilmasi (thunk/VM-jmp/import-bolgesi).
"""
import struct, sys, json
sys.path.insert(0, '/home/z/my-project/scripts')
from v364d_statik_unpack import pe_yukle, rva_to_off, off_to_rva

def rotl32(x, i):
    i %= 32
    return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF

def coz(enc, key):
    return bytes(((enc[i] ^ ((rotl32(key, i) + i) & 0xFF)) & 0xFF) for i in range(len(enc)))

def string_tara(data, key, min_uz=6, maks_uz=200):
    """Hizli tarama: onceden hesaplanan keystream + erken cikis."""
    ks = bytes(((rotl32(key, i) + i) & 0xFF) for i in range(maks_uz))
    sonuc = []
    L = len(data)
    i = 0
    while i < L - min_uz:
        if 32 <= (data[i] ^ ks[0]) < 127:
            n = 1
            ust = min(maks_uz, L - i)
            while n < ust and 32 <= (data[i+n] ^ ks[n]) < 127:
                n += 1
            if n >= min_uz:
                metin = bytes(data[i+k] ^ ks[k] for k in range(n)).decode('ascii')
                sonuc.append((i, metin))
                i += n
                continue
        i += 1
    return sonuc

def zincir_filtre(kayitlar, data, key):
    """Y17-V334: >=3 ardisik gecerli kayit = tablo blogu (import tablosu taramasi).
    Import tablosu kaydi: [Name_RVA][V1][V2] 12 bayt; DLL basligi [DLL_RVA][IAT_bas][0]."""
    # cozulen string konumlarindan RVA uzayina gec
    # (basit yaklasim: cozulen metinlerde DLL adi/api adi ara)
    dll_api = [k for k in kayitlar if any(k[1].endswith(s) for s in ('.dll', '.DLL', '.sys')) or k[1].startswith(('Nt', 'Zw', 'wine_'))]
    return dll_api

def fark_siniflandir(orijinal, cozulen_text, orj_secs):
    """Y6.5: fark bloklarini 3 bilincli kategoriye ayir"""
    orj_text_sec = next(s for s in orj_secs if s[0] == '.text')
    orj = open(orijinal, 'rb').read()[orj_text_sec[4]:orj_text_sec[4]+orj_text_sec[1]]
    coz = cozulen_text[:len(orj)]
    farklar = []
    i = 0
    while i < min(len(orj), len(coz)):
        if orj[i] != coz[i]:
            j = i
            while j < min(len(orj), len(coz)) and orj[j] != coz[j]:
                j += 1
            farklar.append((i, j, orj[i:j].hex(), coz[i:j].hex()))
            i = j
        else:
            i += 1
    # siniflandir
    kategoriler = {'import-thunk (ff25/ff15->e8)': [], 'VM-jmp (govde->e9)': [], 'diger': []}
    for bas, son, o_b, c_b in farklar:
        rva = 0x1000 + bas
        if o_b.startswith(('ff25', 'ff15')) and c_b.startswith('e8'):
            kategoriler['import-thunk (ff25/ff15->e8)'].append((hex(rva), o_b, c_b))
        elif o_b[:1] and c_b.startswith('e9') and len(c_b) >= 5:
            kategoriler['VM-jmp (govde->e9)'].append((hex(rva), o_b, c_b))
        else:
            kategoriler['diger'].append((hex(rva), o_b, c_b))
    return farklar, kategoriler

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries/derlenen'
    dosya = f'{base}/VMProtect3.9.4/test641_fileALLTRUE.vmp.exe'
    orijinal = f'{base}/VMProtect3.9.4/test641.exe'
    KEY = 0x8083A827

    data, ib, ep, secs = pe_yukle(dosya)
    print("### STRING COZUMU (key=0x8083A827) ###")
    kayitlar = string_tara(data, KEY, min_uz=6)
    print(f"ham cozulen string: {len(kayitlar)}")
    # DLL/anti-debug/ilginc olanlar
    dlller = [k for k in kayitlar if k[1].lower().endswith(('.dll', '.sys'))]
    print(f"\nDLL/SYS adlari ({len(dlller)}):")
    for off, metin in dlller[:40]:
        print(f"  @{hex(off)}: {metin}")
    ntlr = [k for k in kayitlar if k[1].startswith(('Nt', 'Zw'))]
    print(f"\nNt/Zw API ({len(ntlr)}): {[k[1] for k in ntlr[:25]]}")
    ilginc = [k for k in kayitlar if any(s in k[1].lower() for s in ('wine', 'virtual', 'debug', 'sice', 'ntice', 'protect'))]
    print(f"\nilginc stringler ({len(ilginc)}):")
    for off, metin in ilginc[:20]:
        print(f"  @{hex(off)}: {metin}")

    # .text fark siniflandirmasi
    print("\n### .TEXT FARK SINIFLANDIRMASI (fileALLTRUE) ###")
    coz_text = open('/home/z/my-project/work/binaries/cozulen/ORJ_test641_fileALLTRUE_dst1000.bin','rb').read()
    orj_data, orj_ib, orj_ep, orj_secs = pe_yukle(orijinal)
    farklar, kat = fark_siniflandir(orijinal, coz_text, orj_secs)
    print(f"toplam fark blogu: {len(farklar)} | fark bayt: {sum(b-a for a,b,_,_ in farklar)}")
    for k, v in kat.items():
        print(f"\n  {k}: {len(v)} blok")
        for rva, o_b, c_b in v[:12]:
            print(f"    {rva}: {o_b} -> {c_b}")
        if len(v) > 12: print(f"    ... +{len(v)-12} daha")

    # .pdata kontrolu (3.9.4: tamamen sifreli)
    coz_pdata = open('/home/z/my-project/work/binaries/cozulen/ORJ_test641_fileALLTRUE_dst5000.bin','rb').read()
    orj_pdata_sec = next(s for s in orj_secs if s[0] == '.pdata')
    orj_pdata = orj_data[orj_pdata_sec[4]:orj_pdata_sec[4]+orj_pdata_sec[1]]
    ayni = sum(1 for a, b in zip(coz_pdata, orj_pdata) if a == b)
    print(f"\n### .PDATA: {ayni}/{len(orj_pdata)} bayt birebir (%{100*ayni/len(orj_pdata):.1f})")
    print(f"  cozulen ilk 16: {coz_pdata[:16].hex()}")
    print(f"  orijinal ilk 16: {orj_pdata[:16].hex()}")
    ilk_kayit = struct.unpack_from('<III', orj_pdata, 0)
    print(f"  orijinal ilk kayit: bas={hex(ilk_kayit[0])} son={hex(ilk_kayit[1])} unw={hex(ilk_kayit[2])}")
