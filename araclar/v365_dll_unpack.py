#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v365_dll_unpack.py — Hedef DLL'lerin statik unpack'i (B1-B3/B6 yöntemleri).
32-bit (i386) VMProtect ALL-pack'li DLL: Singularity_final.dll + metin2-mobware-v3.dll
Adım 1: bölüm tablosu (RSZ=0 sanal bölümler)
Adım 2: props imzası taraması — 5D 00 00 00 01 (dict 1<<24) ve benzer varyantlar
Adım 3: PACKER_INFO [props_RVA][00000005] → Src/Dst çiftleri
Adım 4: LZMA FORMAT_RAW decode (lc3 lp0 pb2, end-marker'lı)
Adım 5: çözülen bölümleri kaydet + OEP bölgesi incelemesi (orijinal yok → içerik analizi)
"""
import struct, lzma, os, sys, math

def pe_yukle(dosya):
    data = open(dosya, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    makine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, e+4)
    opt = e + 24
    magic = struct.unpack_from('<H', data, opt)[0]
    is64 = (magic == 0x20b)
    if is64:
        ep = struct.unpack_from('<I', data, opt+16)[0]
        ib = struct.unpack_from('<Q', data, opt+24)[0]
    else:
        ep = struct.unpack_from('<I', data, opt+16)[0]
        ib = struct.unpack_from('<I', data, opt+28)[0]
    secs = []
    for i in range(nsec):
        so = opt + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs.append((ad, vsz, va, rsz, ra))
    return data, ib, ep, secs, is64, makine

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

def lzma_props_oku(props5):
    """props 5 bayt → (lc, lp, pb, dict_size)"""
    d = props5[0]
    lc = d % 9; rem = d // 9; lp = rem % 5; pb = rem // 5
    dict_size = struct.unpack('<I', props5[1:5])[0]
    return lc, lp, pb, dict_size

def unpack(dosya, cikti_onesi, rapor=None):
    R = rapor if rapor is not None else print
    R(f"\n{'='*100}")
    R(f"STATİK UNPACK: {os.path.basename(dosya)}")
    R(f"{'='*100}")
    data, ib, ep, secs, is64, makine = pe_yukle(dosya)
    R(f"  boyut={len(data)} makine={hex(makine)} ({'64' if is64 else '32'}-bit) EP={hex(ep)} base={hex(ib)}")
    for ad, vsz, va, rsz, ra in secs:
        R(f"    {ad:10s} vsz={vsz:#9x} va={va:#9x} rsz={rsz:#9x} ra={ra:#9x}")

    sanal = [(ad, vsz, va) for ad, vsz, va, rsz, ra in secs if rsz == 0 and vsz > 0]
    R(f"  ADIM 1: {len(sanal)} sanal bölüm: {[(s[0], hex(s[2])) for s in sanal]}")

    # ADIM 2: props imzası — tüm 5D varyantlarını tara (dict_size farklı olabilir)
    adaylar = []
    start = 0
    while True:
        i = data.find(b'\x5D', start)
        if i < 0 or i + 5 > len(data): break
        if data[i+1] == 0 and data[i+2] == 0 and data[i+3] == 0 and data[i+4] in (0x01, 0x10, 0x08, 0x04, 0x02, 0x20):
            # 5D 00 00 00 XX — geçerli LZMA props (pb0 lc3 lp0)
            adaylar.append(i)
        start = i + 1
    R(f"  ADIM 2: props adayları ({len(adaylar)}): {[hex(a) for a in adaylar[:20]]}{' ...' if len(adaylar)>20 else ''}")

    # ADIM 3: PACKER_INFO — [props_RVA][00000005] deseni
    packer_info = None
    props_off = None
    for ad in adaylar:
        props_rva = off_to_rva(secs, ad)
        if props_rva is None: continue
        desen = struct.pack('<II', props_rva, 5)
        j = data.find(desen)
        if j >= 0:
            giris = []
            for k in range(32):
                src, dst = struct.unpack_from('<II', data, j + k*8)
                if src == 0 and dst == 0: break
                giris.append((src, dst))
            R(f"  ADIM 3: PACKER_INFO @dosya-ofset {hex(j)} (props RVA {hex(props_rva)}): {len(giris)} giriş")
            for s, d in giris:
                R(f"    Src {hex(s)} -> Dst {hex(d)}")
            packer_info = giris
            props_off = ad
            break
    if not packer_info:
        R("  [!] PACKER_INFO bulunamadı — props imzası RVA'ya düşmüyor olabilir; ham tarama deneniyor")
        # fallback: props adayının hemen önünde/hindisinde 8-bayt hizalı tablo ara
        for ad in adaylar:
            for delta in range(-0x200, 0x10, 4):
                j = ad + delta
                if j < 0 or j + 16 > len(data): continue
                src, dst = struct.unpack_from('<II', data, j)
                # ilk giriş özel: [props_RVA][5]
                if dst == 5 and off_to_rva(secs, ad) is not None:
                    pr = off_to_rva(secs, ad)
                    if src == pr:
                        giris = [(src, dst)]
                        for k in range(1, 32):
                            s2, d2 = struct.unpack_from('<II', data, j + k*8)
                            if s2 == 0 and d2 == 0: break
                            giris.append((s2, d2))
                        R(f"  ADIM 3 (fallback): PACKER_INFO @ {hex(j)}: {len(giris)} giriş")
                        packer_info = giris; props_off = ad
                        break
            if packer_info: break
    if not packer_info:
        R("  [!] PACKER_INFO YOK — pack'siz koruma olabilir (sadece VIRT/MUTATION)"); return None

    lc, lp, pb, dict_size = lzma_props_oku(data[props_off:props_off+5])
    R(f"  props çözümü: lc={lc} lp={lp} pb={pb} dict={hex(dict_size)}")

    # ADIM 4: LZMA decode
    cozulen = {}
    akislar = packer_info[1:] if packer_info[0][1] == 5 else packer_info
    for k, (src, dst) in enumerate(akislar):
        src_off = rva_to_off(secs, src)
        if src_off is None:
            src_off = src if src < len(data) else None
        if src_off is None:
            R(f"    akış {k}: Src çözülemedi {hex(src)}"); continue
        try:
            ham = data[src_off:]
            d = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[{
                'id': lzma.FILTER_LZMA1, 'dict_size': dict_size or (1<<24),
                'lc': lc, 'lp': lp, 'pb': pb}])
            coz = d.decompress(ham)
            cozulen[dst] = coz
            hedef_ad = next((a for a, vsz, va, rsz, ra in secs if va == dst), '?')
            hedef_vsz = next((vsz for a, vsz, va, rsz, ra in secs if va == dst), 0)
            dol = 100*len(coz)/hedef_vsz if hedef_vsz else 0
            R(f"    akış {k}: Src {hex(src)} → Dst {hex(dst)} ({hedef_ad}): {len(coz)} bayt ÇÖZÜLDÜ (hedef vsz {hex(hedef_vsz)}, doluluk %{dol:.0f})")
        except Exception as ex:
            R(f"    akış {k}: LZMA hatası: {ex}")
    if not cozulen:
        R("  [!] akış çözülemedi"); return None

    # ADIM 5: kaydet + OEP bölgesi incelemesi
    os.makedirs(os.path.dirname(cikti_onesi), exist_ok=True)
    for dst, coz in cozulen.items():
        ad = f"{cikti_onesi}_dst{dst:x}.bin"
        open(ad, 'wb').write(coz)
    R(f"  [kaydedildi] {cikti_onesi}_dst*.bin ({len(cozulen)} akış)")

    # OEP: EP_RVA hangi çözülen akışın içinde?
    for dst, coz in cozulen.items():
        if dst <= ep < dst + len(coz):
            yerel = ep - dst
            ep_bayt = coz[yerel:yerel+48]
            R(f"  OEP {hex(ep)} Dst {hex(dst)} akışında; ilk 48 bayt: {ep_bayt.hex(' ')}")
            # tipik DllMain/CRT başlangıçları
            if ep_bayt[:1] in (b'\x55', b'\x53', b'\x56', b'\x57', b'\x48', b'\x6a', b'\xe9'):
                R("    → ilk bayt makul giriş kodu (push/mov/jmp) — unpack başarılı görünüyor")
            if ep_bayt[:2] == b'\xe9':
                rel = struct.unpack('<i', ep_bayt[1:5])[0]
                R(f"    → E9 jmp rel32 = {hex((ep + 5 + rel) & 0xffffffff)} hedefine")
    return cozulen

if __name__ == '__main__':
    base = '/home/z/my-project/work/binaries'
    cikti = f'{base}/cozulen'
    os.makedirs(cikti, exist_ok=True)
    log = []
    def R(s):
        print(s); log.append(s)
    for ad, onek in (('Singularity_final.dll', 'SINGULARITY'), ('metin2-mobware-v3.dll', 'MOBWARE_V3')):
        unpack(f'{base}/{ad}', f'{cikti}/{onek}', R)
    open(f'{base}/v365_unpack_rapor.txt', 'w').write('\n'.join(log))
    print(f"\n[rapor] {base}/v365_unpack_rapor.txt")
