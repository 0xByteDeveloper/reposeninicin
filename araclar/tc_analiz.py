#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tc_analiz.py — Sohbette ogrenilen yontemlerle VMProtect korumali PE analizi.
Yontemler: Y30 (ilk-bayt tesisi), Y22 (RSZ=0 sanal bolum kalibi), Y16 (props imzasi),
Y15 (PACKER_INFO), Y17 (known-plaintext import anahtari), Y18 (OEP).
Cikti: her dosya icin detayli tes is raporu + orijinal .text ile karsilastirma.
"""
import sys, os, struct, math, json

def rva_to_off(sections, rva):
    for name, vsz, va, rsz, ra in sections:
        if va <= rva < va + max(vsz, rsz):
            d = rva - va
            if d < rsz:
                return ra + d
            return None  # sanal
    return None

def parse_pe(data):
    """PE ozet: (machine, bit, ep_rva, image_base, sections[(name,vsz,va,rsz,ra)])"""
    if data[:2] != b'MZ': return None
    e_lfanew = struct.unpack_from('<I', data, 0x3C)[0]
    if data[e_lfanew:e_lfanew+4] != b'PE\0\0': return None
    coff = e_lfanew + 4
    machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, coff)
    opt = coff + 20
    magic = struct.unpack_from('<H', data, opt)[0]
    bit64 = (magic == 0x20b)
    if bit64:
        ep_rva = struct.unpack_from('<I', data, opt+16)[0]
        image_base = struct.unpack_from('<Q', data, opt+24)[0]
    else:
        ep_rva = struct.unpack_from('<I', data, opt+16)[0]
        image_base = struct.unpack_from('<I', data, opt+28)[0]
    sec_off = opt + opt_size
    sections = []
    for i in range(nsec):
        so = sec_off + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii', 'replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        sections.append((ad, vsz, va, rsz, ra))
    return dict(machine=machine, bit64=bit64, ep_rva=ep_rva, image_base=image_base,
                sections=sections, nsec=nsec)

def entropy(b):
    if not b: return 0.0
    freq = [0]*256
    for x in b: freq[x] += 1
    n = len(b); e = 0.0
    for f in freq:
        if f:
            p = f/n
            e -= p * math.log2(p)
    return e

def ilk_bayt_teshisi(data, pe, hedef_rva=0x14C0):
    """Y30: hedef fonksiyon RVA'sindaki ilk baytlarla koruma tipi tesisi"""
    off = rva_to_off(pe['sections'], hedef_rva)
    if off is None:
        return None, None
    b = data[off:off+16]
    if b[0] == 0xE9:
        rel = struct.unpack_from('<i', b, 1)[0]
        hedef = pe['image_base'] + hedef_rva + 5 + rel
        return 'E9', (hedef, b[:8].hex())
    if b[0] == 0xCC:
        return 'CC', b[:8].hex()
    if all(x == 0 for x in b[:8]):
        return '00', b[:8].hex()
    return 'NATIV', b[:8].hex()

def lzma_props_ara(data):
    """Y16: 5D 00 00 00 01 imzasini tara (tek aday aranir)"""
    adaylar = []
    imza = bytes([0x5D, 0, 0, 0, 1])
    start = 0
    while True:
        i = data.find(imza, start)
        if i < 0: break
        adaylar.append(i)
        start = i + 1
        if len(adayarlar) if False else len(adaylar) > 50: break
    return adaylar

def packer_info_ara(data, props_rva=None):
    """Y15: [props_RVA][00000005] desenini ara"""
    sonuc = []
    if props_rva is None: return sonuc
    desen = struct.pack('<II', props_rva, 5)
    start = 0
    while True:
        i = data.find(desen, start)
        if i < 0: break
        # tabloyu oku (Src, Dst ciftleri)
        giris = []
        p = i
        for k in range(12):
            src, dst = struct.unpack_from('<II', data, p + k*8)
            if dst == 0 and k > 0: break
            giris.append((src, dst))
        sonuc.append((i, giris))
        start = i + 1
    return sonuc

def known_plaintext_key(data, bilinen=b'api-ms-win-crt-environment-l1-1-0.dll'):
    """Y17: enc[i] = pt[i] XOR uint8(rotl32(key,i)+i) — i=0/8/16/24 dilimleri"""
    n = len(bilinen)
    # tum olası konumlarda 37 baytlik eslesme dene: b0,b8,b16,b24 dilimlerini cikar
    # dogrudan tarama: her ofset icin 4 dilimden key hesapla, 37 bayt dogrula
    adaylar = []
    L = len(data)
    hedef_uzunluk = n
    for off in range(0, L - hedef_uzunluk):
        b0 = data[off] ^ bilinen[0]
        b8 = (data[off+8] ^ bilinen[8]) - 8
        b16 = (data[off+16] ^ bilinen[16]) - 16
        b24 = (data[off+24] ^ bilinen[24]) - 24
        key = (b0 | (b24 & 0xFF) << 8 | (b16 & 0xFF) << 16 | (b8 & 0xFF) << 24) & 0xFFFFFFFF
        # dogrula
        def rotl32(x, i):
            i %= 32
            return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF
        ok = True
        for i in range(min(37, hedef_uzunluk)):
            k = (rotl32(key, i) + i) & 0xFF
            if data[off+i] ^ k != bilinen[i]:
                ok = False; break
        if ok:
            adaylar.append((off, key))
    return adaylar

def coz_string(enc, key):
    def rotl32(x, i):
        i %= 32
        return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF
    return bytes(((enc[i] ^ ((rotl32(key, i) + i) & 0xFF)) & 0xFF) for i in range(len(enc)))

def analiz(dosya, orijinal=None, hedef_rva=0x14C0):
    data = open(dosya, 'rb').read()
    pe = parse_pe(data)
    if not pe:
        print(f"  [!] PE degil: {dosya}")
        return None
    r = dict(dosya=os.path.basename(dosya), boyut=len(data))
    r['makine'] = 'x64' if pe['bit64'] else 'x86'
    r['ep_rva'] = hex(pe['ep_rva'])
    r['image_base'] = hex(pe['image_base'])
    bolumler = []
    for ad, vsz, va, rsz, ra in pe['sections']:
        bolumler.append(dict(ad=ad, vsz=vsz, va=hex(va), rsz=rsz, ra=ra,
                             entropi=round(entropy(data[ra:ra+min(rsz, 1<<20)]), 2) if rsz else None))
    r['bolumler'] = bolumler
    # Y22: sanal bolum kalibi (RSZ=0)
    sanal = [b for b in bolumler if b['rsz'] == 0 and b['vsz'] > 0]
    r['sanal_bolum_sayisi'] = len(sanal)
    # Y30: hedef fonksiyon ilk bayt
    tip, detay = ilk_bayt_teshisi(data, pe, hedef_rva)
    r['hedef_ilk_bayt'] = dict(tip=tip, detay=str(detay))
    # Y16: props adaylari
    props = lzma_props_ara(data)
    r['lzma_props_aday'] = [hex(a) for a in props[:8]]
    # Y15: PACKER_INFO (props RVA ile — RVA uzayi tahmini: props dosya ofseti + ilk bolum RA - VA)
    if props:
        # RVA'yi dosya ofsetinden turet: en yakin bolum
        for off in props[:3]:
            # props_rva = off - ra + va (bulundugu bolum icin)
            for ad, vsz, va, rsz, ra in pe['sections']:
                if ra <= off < ra + rsz:
                    props_rva = off - ra + va
                    tablolar = packer_info_ara(data, props_rva)
                    if tablolar:
                        r['packer_info'] = [dict(dosya_ofset=hex(t), giris=[(hex(s), hex(d)) for s, d in g]) for t, g in tablolar]
                    break
    # orijinal karsilastirma
    if orijinal:
        od = open(orijinal, 'rb').read()
        ope = parse_pe(od)
        if ope:
            # orijinal .text ile ayni RVA'daki bolumleri karsilastir
            o_text = next((s for s in ope['sections'] if s[0].lower().startswith('.text')), None)
            if o_text and sanal:
                r['orijinal_text_vs'] = dict(orijinal_boyut=o_text[1], sanal_mi=True)
    return r

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries/derlenen'
    orj = f'{base}/VMProtect3.9.4/test641.exe'
    print("=" * 110)
    print("ORIJINAL GIRDI ANALIZI: test641.exe")
    print("=" * 110)
    r = analiz(orj)
    print(json.dumps(r, indent=1, ensure_ascii=False))
