#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V466-1: DÖRT İKİLİNİN PE YAPI ENVANTERİ (kapasite envanteri + tespitçi temeli).

Çıktı: work/v393/v466_pe_envanteri.json — packed/unpacked farklar,
bölüm tabloları, PACKER_INFO/LZMA imzaları, ortak packer-stub baytları.
"""
import json
import os
import struct

BIN = '/home/z/my-project/work/binaries'
DOSYALAR = {
    'MOB_packed': f'{BIN}/metin2-mobware-v3.dll',
    'MOB_unpack': f'{BIN}/metin2-mobware-v3.UNPACKED.dll',
    'SING_packed': f'{BIN}/Singularity_final.dll',
    'SING_unpack': f'{BIN}/Singularity_final.UNPACKED.dll',
}


def pe_ayristir(yol):
    veri = open(yol, 'rb').read()
    assert veri[:2] == b'MZ', 'MZ değil'
    e_lfanew = struct.unpack_from('<I', veri, 0x3c)[0]
    assert veri[e_lfanew:e_lfanew + 4] == b'PE\0\0'
    makine = struct.unpack_from('<H', veri, e_lfanew + 4)[0]
    n_bolum = struct.unpack_from('<H', veri, e_lfanew + 6)[0]
    opt_boyut = struct.unpack_from('<H', veri, e_lfanew + 20)[0]
    opt = e_lfanew + 24
    sihirli = struct.unpack_from('<H', veri, opt)[0]
    ep_rva = struct.unpack_from('<I', veri, opt + 16)[0]
    img_taban = struct.unpack_from('<I', veri, opt + 28)[0]
    # veri dizileri: import/export sayfa yapısı
    dd = opt + 96
    import_rva = struct.unpack_from('<I', veri, dd + 8)[0]
    export_rva = struct.unpack_from('<I', veri, dd)[0]
    bolumler = []
    bt = opt + opt_boyut
    for i in range(n_bolum):
        o = bt + i * 40
        ad = veri[o:o + 8].rstrip(b'\0').decode('ascii', errors='replace')
        vsz, va, rsz = struct.unpack_from('<III', veri, o + 8)
        karakter = struct.unpack_from('<I', veri, o + 36)[0]
        bolumler.append({'ad': ad, 'vsz': vsz, 'va': va, 'rsz': rsz,
                         'rsz_sifir': rsz == 0,
                         'karakter': hex(karakter)})
    return {
        'boyut': len(veri),
        'makine': hex(makine),
        '32bit': sihirli == 0x10b,
        'ep_rva': hex(ep_rva),
        'img_taban': hex(img_taban),
        'import_rva': hex(import_rva),
        'export_rva': hex(export_rva),
        'bolumler': bolumler,
    }


def imza_tara(yol):
    """Packer imzaları: PACKER_INFO 0xFACE0100, LZMA props 5D 00 00 00 01."""
    veri = open(yol, 'rb').read()
    sonuc = {
        'packer_info_face0100': veri.count(struct.pack('<I', 0xFACE0100)),
        'lzma_props_5d': [i for i in range(len(veri) - 5)
                          if veri[i:i + 5] == b'\x5d\x00\x00\x00\x01'][:8],
        'face_konumlar': [i for i in range(len(veri) - 4)
                          if veri[i:i + 4] == struct.pack('<I', 0xFACE0100)][:8],
    }
    return sonuc


def main():
    env = {}
    for ad, yol in DOSYALAR.items():
        e = pe_ayristir(yol)
        e['imzalar'] = imza_tara(yol)
        env[ad] = e

    # ortak packer-stub araması: MOB_packed ∩ SING_packed (24-bayt ortak dilimler)
    # HIZLI: MOB'un ilk 0x10000 bölgesinde adım 16, erken çıkış 12 bulguda
    mob = open(DOSYALAR['MOB_packed'], 'rb').read()
    sing = open(DOSYALAR['SING_packed'], 'rb').read()
    ortak = []
    uzunluk = 24
    deneme = 0
    for off in range(0, min(len(mob), 0x10000) - uzunluk, 16):
        dilim = mob[off:off + uzunluk]
        if b'\0\0\0\0' in dilim:
            continue
        deneme += 1
        p = sing.find(dilim)
        if p >= 0:
            ortak.append({'mob_ofs': hex(off), 'sing_ofs': hex(p),
                          'uzunluk': uzunluk})
        if len(ortak) >= 12:
            break
    env['ortak_stub_dilimleri'] = {
        'aranan_dilim': deneme,
        'bulunan': len(ortak),
        'ornekler': ortak[:12],
        'not': '24-bayt hizalı dilimler; MOB .text ön-bölgesinde SING ile birebir',
    }

    cikti = '/home/z/my-project/work/v393/v466_pe_envanteri.json'
    json.dump(env, open(cikti, 'w'), indent=1, ensure_ascii=False)
    # özet
    for ad, e in env.items():
        if ad == 'ortak_stub_dilimleri':
            continue
        bl = ', '.join(f"{b['ad']}(vsz={b['vsz']:#x},rsz={b['rsz']:#x})"
                       for b in e['bolumler'])
        print(f"{ad}: {e['boyut']}B · EP={e['ep_rva']} · bölümler: {bl}")
        print(f"   imzalar: PACKER_INFO={e['imzalar']['packer_info_face0100']} · "
              f"LZMA props={len(e['imzalar']['lzma_props_5d'])} konum")
    print(f"ortak stub dilimleri: {env['ortak_stub_dilimleri']['bulunan']}/{env['ortak_stub_dilimleri']['aranan_dilim']} deneme")
    print(f'→ {cikti}')


if __name__ == '__main__':
    main()
