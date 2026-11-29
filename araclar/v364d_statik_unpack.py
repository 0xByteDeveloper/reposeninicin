#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v364d_statik_unpack.py — Y22: 5 adimli statik ALL/Pack unpack (ORJ 3.9.4 dosyalarina).
Adim 1: bolum tablosu — RSZ=0 sanal bolumler + paket bolumu (isim degil desen)
Adim 2: props imzasi 5D 00 00 00 01 -> tek aday
Adim 3: PACKER_INFO: [props_RVA][00000005] -> [Src][Dst] ciftleri
Adim 4: LZMA FORMAT_RAW decode (dict 1<<24, lc3 lp0 pb2 — basliksiz, end-marker'li)
Adim 5: known-plaintext import anahtari + IAT + OEP + orijinal karsilastirma
"""
import struct, lzma, os, sys, json

def pe_yukle(dosya):
    data = open(dosya, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    machine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, e+4)
    opt = e + 24
    ep = struct.unpack_from('<I', data, opt+16)[0]
    ib = struct.unpack_from('<Q', data, opt+24)[0]
    secs = []
    for i in range(nsec):
        so = opt + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs.append((ad, vsz, va, rsz, ra))
    return data, ib, ep, secs

def rva_to_off(secs, rva):
    for ad, vsz, va, rsz, ra in secs:
        if va <= rva < va + max(vsz, rsz):
            d = rva - va
            return (ra + d) if d < rsz else None
    return None

def off_to_rva(secs, off):
    for ad, vsz, va, rsz, ra in secs:
        if ra <= off < ra + rsz:
            return va + (off - ra)
    return None

def lzma_decode_props5(akisi_bas, dosya):
    """props 5 bayt ayri (5D 00 00 00 01) + basliksiz end-marker'li akis"""
    d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[{
        'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}])
    return d.decompress(akisi_bas)

def known_plaintext_key(data, bilinen=b'api-ms-win-crt-environment-l1-1-0.dll'):
    def rotl32(x, i):
        i %= 32
        return ((x << i) | (x >> (32 - i))) & 0xFFFFFFFF
    n = len(bilinen)
    adaylar = []
    L = len(data)
    # hizli yol: ilk bayt eslesmesi b0 = data[off]^bilinen[0] -> key bayt0; tarama
    for off in range(0, L - n):
        if (data[off] ^ bilinen[0]) != data[off]:  # b0 sifir olamaz (key'in ilk bayti)
            pass
        b0 = data[off] ^ bilinen[0]
        if b0 == 0: continue
        b8 = (data[off+8] ^ bilinen[8]) - 8
        b16 = (data[off+16] ^ bilinen[16]) - 16
        b24 = (data[off+24] ^ bilinen[24]) - 24
        key = (b0 | (b24 & 0xFF) << 8 | (b16 & 0xFF) << 16 | (b8 & 0xFF) << 24) & 0xFFFFFFFF
        ok = True
        for i in range(min(32, n)):
            k = (rotl32(key, i) + i) & 0xFF
            if data[off+i] ^ k != bilinen[i]:
                ok = False; break
        if ok:
            adaylar.append((off, key))
    return adaylar

def unpack(dosya, orijinal, cikti_onesi):
    print(f"\n{'='*100}")
    print(f"STATIK UNPACK: {os.path.basename(dosya)}")
    print(f"{'='*100}")
    data, ib, ep, secs = pe_yukle(dosya)
    print(f"  boyut={len(data)} EP={hex(ep)} base={hex(ib)}")
    for ad, vsz, va, rsz, ra in secs:
        print(f"    {ad:10s} vsz={vsz:#9x} va={va:#9x} rsz={rsz:#9x} ra={ra:#9x}")
    # ADIM 1: sanal bolumler
    sanal = [(ad, vsz, va) for ad, vsz, va, rsz, ra in secs if rsz == 0]
    print(f"  ADIM 1: {len(sanal)} sanal bolum: {[s[0] for s in sanal]}")

    # ADIM 2: props imzasi
    imza = bytes([0x5D, 0, 0, 0, 1])
    adaylar = []
    start = 0
    while True:
        i = data.find(imza, start)
        if i < 0: break
        adaylar.append(i); start = i + 1
    print(f"  ADIM 2: props adaylari: {[hex(a) for a in adaylar]}")

    # ADIM 3: PACKER_INFO
    packer_info = None
    for ad in adaylar:
        props_rva = off_to_rva(secs, ad)
        if props_rva is None: continue
        desen = struct.pack('<II', props_rva, 5)
        j = data.find(desen)
        if j >= 0:
            giris = []
            p = j
            for k in range(16):
                src, dst = struct.unpack_from('<II', data, p + k*8)
                if dst == 0: break
                giris.append((src, dst))
            print(f"  ADIM 3: PACKER_INFO @dosya-ofset {hex(j)} (props RVA {hex(props_rva)}): {len(giris)} giris")
            for s, d in giris:
                print(f"    Src {hex(s)} -> Dst {hex(d)}")
            packer_info = giris
            props_off = ad
            break
    if not packer_info:
        print("  [!] PACKER_INFO bulunamadi — pack YOK olabilir"); return

    # ADIM 4: LZMA decode
    cozulen = {}
    for k, (src, dst) in enumerate(giris[1:] if giris[0][1] == 5 else giris):
        src_off = rva_to_off(secs, src)
        if src_off is None:
            # Src paket bolumunde RVA olarak degil, dosya ofseti olarak? dene
            src_off = src if src < len(data) else None
        if src_off is None:
            print(f"    akis {k}: Src cozulemedi {hex(src)}"); continue
        try:
            ham = data[src_off:]
            d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[{
                'id': lzma.FILTER_LZMA1, 'dict_size': 1 << 24, 'lc': 3, 'lp': 0, 'pb': 2}])
            coz = d.decompress(ham)
            cozulen[dst] = coz
            print(f"    akis {k}: Src {hex(src)} (ofset {hex(src_off)}) -> Dst {hex(dst)}: {len(coz)} bayt COZULDU")
        except Exception as ex:
            print(f"    akis {k}: LZMA hatasi: {ex}")
    if not cozulen:
        print("  [!] akis cozulemedi"); return

    # ADIM 5a: known-plaintext import anahtari
    orj_data, orj_ib, orj_ep, orj_secs = pe_yukle(orijinal)
    print(f"  ADIM 5: import anahtari (known-plaintext)...")
    anahtarlar = known_plaintext_key(data)
    print(f"    aday anahtarlar: {[(hex(o), hex(k)) for o, k in anahtarlar[:5]]}")

    # OEP kontrolu: orijinal .text'te EP (0x13B0) baytlari cozulen .text icinde duruyor mu?
    orj_text_sec = next(s for s in orj_secs if s[0] == '.text')
    orj_text_off = orj_text_sec[4]
    orj_ep_bayt = orj_data[orj_text_off + (0x13B0 - orj_text_sec[2]): orj_text_off + (0x13B0 - orj_text_sec[2]) + 32]
    for dst, coz in cozulen.items():
        dst_rva = dst
        if dst_rva <= 0x13B0 < dst_rva + len(coz):
            yerel = 0x13B0 - dst_rva
            eslesen = sum(1 for a, b in zip(coz[yerel:yerel+32], orj_ep_bayt) if a == b)
            print(f"    OEP 0x13B0 bu akista (Dst {hex(dst)}): 32 baytin {eslesen}i birebir")
    # .text birebirlik
    for dst, coz in cozulen.items():
        if dst == 0x1000:
            uz = min(len(coz), orj_text_sec[1])
            ayni = sum(1 for a, b in zip(coz[:uz], orj_data[orj_text_off:orj_text_off+uz]) if a == b)
            print(f"    .text: {ayni}/{uz} bayt birebir (%{100*ayni/uz:.1f})")
    # cozulen bolumleri kaydet
    for dst, coz in cozulen.items():
        ad = f"{cikti_onesi}_dst{dst:x}.bin"
        open(ad, 'wb').write(coz)
    print(f"  [kaydedildi] {cikti_onesi}_dst*.bin")
    return cozulen, anahtarlar

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries/derlenen'
    orijinal = f'{base}/VMProtect3.9.4/test641.exe'
    cikti = '/home/z/my-project/work/binaries/cozulen'
    os.makedirs(cikti, exist_ok=True)
    for ad in ('test641.packtheoutputfile.vmp.exe', 'test641_fileALLTRUE.vmp.exe'):
        unpack(f'{base}/VMProtect3.9.4/{ad}', orijinal, f'{cikti}/ORJ_{ad.replace(".vmp.exe","")}')
