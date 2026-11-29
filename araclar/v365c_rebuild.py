#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v365c_rebuild.py — unpack edilmiş DLL üretimi + OEP keşfi + VM bölüm profili.
1. REBUILD: orijinal iskelet + çözülen bölümler; RSZ=0 bölümlere içerik yaz, RSZ güncelle,
   EP korunur (VM stub) → statik analiz için tam dolu DLL (IDA/Ghidra'da açılır)
2. OEP KEŞFİ: .text içinde DllMain/CRT desenleri
3. VM bölüm profili (F2): opcode dağılımı — VIRT/ULTRA ayrımı
4. Kanıt: rebuild sonrası bölüm dolulukları
"""
import struct, os, collections

BASE = '/home/z/my-project/work/binaries'

def pe_yukle(dosya):
    data = open(dosya, 'rb').read()
    e = struct.unpack_from('<I', data, 0x3C)[0]
    makine, nsec, _, _, _, opt_size, _ = struct.unpack_from('<HHIIIHH', data, e+4)
    opt = e + 24
    ep = struct.unpack_from('<I', data, opt+16)[0]
    secs = []
    for i in range(nsec):
        so = opt + opt_size + i*40
        ad = data[so:so+8].rstrip(b'\0').decode('ascii','replace')
        vsz, va, rsz, ra = struct.unpack_from('<IIII', data, so+8)
        secs.append([ad, vsz, va, rsz, ra, so])
    return data, e, opt, opt_size, ep, secs

def rebuild(orj_f, akislar, cikti_f, rapor):
    data, e, opt, opt_size, ep, secs = pe_yukle(orj_f)
    buf = bytearray(data)
    # sanal (RSZ=0) bölümlerin içeriğini dosya sonuna ekle, bölüm tablosunda RA/RSZ güncelle
    for s in secs:
        ad, vsz, va, rsz, ra, so = s
        if rsz == 0 and vsz > 0 and va in akislar:
            coz = akislar[va]
            while len(buf) % 0x200: buf.append(0)
            yeni_ra = len(buf)
            buf.extend(coz)
            while len(buf) % 0x200: buf.append(0)
            # bölüm tablosu: +8 VirtualSize, +12 VirtualAddress, +16 SizeOfRawData, +20 PointerToRawData
            struct.pack_into('<I', buf, so+16, len(coz))   # SizeOfRawData
            struct.pack_into('<I', buf, so+20, yeni_ra)    # PointerToRawData
            rapor(f'    {ad:10s} RVA {hex(va)}: RSZ 0→{hex(len(coz))}, RA {hex(yeni_ra)}')
    open(cikti_f, 'wb').write(bytes(buf))
    rapor(f'  [REBUILD] {cikti_f} ({len(buf)} bayt)')
    return cikti_f

def oep_kesfi(text, base_rva, rapor):
    """DllMain / CRT başlangıç deseni taraması (32-bit)."""
    # Desen 1: klasik MSVC DllMain — push ebp;mov ebp,esp ... 8b 45 0c (reason) karşılaştırması cmp 0/1/2/3
    adaylar = []
    for i in range(0, min(len(text) - 16, 0x200000)):
        # push ebp; mov ebp,esp
        if text[i:i+3] == b'\x55\x8b\xec':
            # sonraki 40 baytta reason kontrolü: 83 7d 0c 01/02/03 veya 837d0c
            pencere = text[i:i+48]
            if b'\x83\x7d\x0c' in pencere or b'\x83\x7d\x0c\x01' in pencere:
                adaylar.append(base_rva + i)
    rapor(f'  OEP adayları (push ebp;mov ebp,esp + reason-kontrolü): {[hex(a) for a in adaylar[:10]]} ({len(adaylar)} toplam)')
    return adaylar

def vm_profil(vm_data, rapor, ad):
    """F2: VM bytecode opcode dağılımı."""
    b = vm_data[:2_000_000]
    n = len(b)
    sayaclar = collections.Counter(b)
    en_cok = sayaclar.most_common(12)
    rapor(f'  VM bölüm profili {ad} ({len(vm_data)} bayt, ilk 2MB tarandı):')
    rapor(f'    en sık baytlar: {[(hex(k), f"%{100*v/n:.1f}") for k, v in en_cok]}')
    # 2-bayt kısa ALU oranı (V343 yöntemi: ORJ %47 kısa 2-bayt ALU)
    kisalar = sum(v for k, v in sayaclar.items() if k in (0x00, 0x01, 0x02, 0x03, 0x08, 0x09, 0x0a, 0x0b, 0x10, 0x11, 0x28, 0x29, 0x30, 0x31, 0x38, 0x39))
    rapor(f'    kısa-ALU sınıfı bayt oranı: %{100*kisalar/n:.1f}')

def akislari_oku(onek, dst_map):
    akislar = {}
    for dst in dst_map:
        f = f'{BASE}/cozulen/{onek}_dst{dst:x}.bin'
        if os.path.exists(f):
            akislar[dst] = open(f, 'rb').read()
    return akislar

def main():
    log = []
    def R(s): print(s); log.append(s)

    R('=' * 100); R('V365C — REBUILD + OEP + VM PROFİL'); R('=' * 100)

    # SINGULARITY
    R('\n### SINGULARITY_final.dll')
    akislar = akislari_oku('SINGULARITY', [0x1000, 0x86000, 0x159000, 0x1b6000])
    R(f'  akışlar: {[(hex(k), len(v)) for k, v in akislar.items()]}')
    rebuild(f'{BASE}/Singularity_final.dll', akislar, f'{BASE}/cozulen/Singularity_final.UNPACKED.dll', R)
    oep_kesfi(akislar[0x1000], 0x1000, R)
    vm_profil(akislar[0x1b6000], R, '.UzA0')

    # MOBWARE
    R('\n### metin2-mobware-v3.dll')
    akislar = akislari_oku('MOBWARE_V3', [0x1000, 0x10b000, 0x133000, 0x154000])
    R(f'  akışlar: {[(hex(k), len(v)) for k, v in akislar.items()]}')
    rebuild(f'{BASE}/metin2-mobware-v3.dll', akislar, f'{BASE}/cozulen/metin2-mobware-v3.UNPACKED.dll', R)
    oep_kesfi(akislar[0x1000], 0x1000, R)
    vm_profil(akislar[0x154000], R, '.retard0')

    open(f'{BASE}/v365c_rebuild_rapor.txt', 'w').write('\n'.join(log))
    print(f'\n[rapor] {BASE}/v365c_rebuild_rapor.txt')

if __name__ == '__main__':
    main()
