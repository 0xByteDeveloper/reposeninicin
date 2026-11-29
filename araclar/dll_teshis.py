#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DLL teşhis: Yontemler.md K) hızlı başvuru sırası — adım 1-2:
bölüm tablosu, RSZ=0 kalıbı, ilk-bayt teşhisi, PACKER_INFO adayı, entropi, imports."""
import sys, math, pefile

def entropy(data):
    if not data:
        return 0
    from collections import Counter
    c = Counter(data)
    n = len(data)
    return -sum((v/n) * math.log2(v/n) for v in c.values())

for yol in sys.argv[1:]:
    print('=' * 100)
    print('DOSYA:', yol)
    pe = pefile.PE(yol, fast_load=True)
    pe.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT'],
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_TLS'],
        pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_BASERELOC'],
    ])
    print(f'Makine: {hex(pe.FILE_HEADER.Machine)} ({"i386/32-bit" if pe.FILE_HEADER.Machine==0x14c else "AMD64/64-bit"})')
    print(f'ImageBase: {hex(pe.OPTIONAL_HEADER.ImageBase)} | EP_RVA: {hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint)} | Sections: {pe.FILE_HEADER.NumberOfSections}')
    print(f'Nitelikler: {hex(pe.FILE_HEADER.Characteristics)} | DLL: {bool(pe.FILE_HEADER.Characteristics & 0x2000)} | ASLR: {bool(pe.OPTIONAL_HEADER.DllCharacteristics & 0x40)}')
    print('-' * 100)
    print(f"{'bölüm':<10} {'VA':>10} {'VSZ':>10} {'RSZ':>10} {'RA':>10} {'bayrak':>10}  durum")
    rsz0 = 0
    for s in pe.sections:
        ad = s.Name.rstrip(b'\x00').decode('ascii', 'replace')
        rsz = s.SizeOfRawData
        durum = ''
        if rsz == 0 and s.Misc_VirtualSize > 0:
            durum = 'SANAL (RSZ=0!)'
            rsz0 += 1
        elif rsz > 0:
            raw = s.get_data()
            e = entropy(raw[:1_000_000])
            durum = f'entropi={e:.2f}' + (' YÜKSEK=şifreli/paket' if e > 7.2 else '')
        print(f"{ad:<10} {s.VirtualAddress:>10x} {s.Misc_VirtualSize:>10x} {rsz:>10x} {s.PointerToRawData:>10x} {s.Characteristics:>10x}  {durum}")
    print(f'RSZ=0 sanal bölüm sayısı: {rsz0}')

    # EP ilk baytları
    ep_rva = pe.OPTIONAL_HEADER.AddressOfEntryPoint
    try:
        ep_data = pe.get_data(ep_rva, 16)
        print(f'EP@{hex(ep_rva)} ilk 16 bayt: {ep_data.hex(" ")}')
        ilk = ep_data[0] if ep_data else 0
        yorum = {0xE9: 'E9=jmp (pack/mutasyon gövdeye)', 0xE8: 'E8=call (VM stub)', 0xCC: 'CC=int3', 0x00: '00=boş', 0xFF: 'FF=indirect'}
        print(f'İlk bayt: {hex(ilk)} → {yorum.get(ilk, "belirsiz")}')
    except Exception as e:
        print('EP okunamadı:', e)

    # imports
    if hasattr(pe, 'DIRECTORY_ENTRY_IMPORT'):
        print(f'IMPORT DLL sayısı: {len(pe.DIRECTORY_ENTRY_IMPORT)}')
        for d in pe.DIRECTORY_ENTRY_IMPORT[:10]:
            print(f'  {d.dll.decode()}: {len(d.imports)} fonksiyon')
    else:
        print('IMPORT dizini YOK (gizli/IAT-koşu-anı)')

    # export
    if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'):
        exp = pe.DIRECTORY_ENTRY_EXPORT
        isim = exp.name.decode() if exp.name else '?'
        print(f'EXPORT: {isim} ({len(exp.symbols)} sembol)')
        for s in exp.symbols[:15]:
            print(f'   {s.ordinal} {s.name.decode() if s.name else "(ordinal)"} @{hex(s.address)}')
    else:
        print('EXPORT dizini yok')

    # TLS
    if hasattr(pe, 'DIRECTORY_ENTRY_TLS'):
        t = pe.DIRECTORY_ENTRY_TLS.struct
        print(f'TLS dizini VAR: CallbacksRVA={hex(t.AddressOfCallBacks)} (gizli TLS olabilir — MVPALGORITHM hedefi)')
    else:
        print('TLS dizini yok')

    # PACKER_INFO adayı: dosyada ardışık {Src,Dst} çiftleri (Dst 0x1000 hizalı RVA)
    data = open(yol, 'rb').read()
    adaylar = []
    import struct
    for off in range(0, len(data) - 8, 4):
        src, dst = struct.unpack_from('<II', data, off)
        if 0x600 <= src < len(data) and dst in (0x1000, 0x2000, 0x3000, 0x4000, 0x5000, 0x6000) and dst != src:
            # ilk kayıt özel: Dst=5 (props sayısı) — onu da yakala
            adaylar.append(off)
            if len(adayarlar) if False else len(adaylar) > 40:
                break
    print(f'PACKER_INFO benzeri çift adayları: {len(adaylar)} (ilk 5: {[hex(a) for a in adaylar[:5]]})')

    # VMProtect imza taraması
    imzalar = {
        b'.vmp0': '.vmp0 bölüm adı (VMP)',
        b'.vmp1': '.vmp1 (VMP)',
        b'VMProtectBegin': 'VMProtect SDK işareti',
        b'.themida': 'Themida',
        b'UPX0': 'UPX',
        b'UPX1': 'UPX1',
    }
    for imza, ad in imzalar.items():
        konum = data.find(imza)
        if konum >= 0:
            print(f'İMZA: {ad} @ dosya-ofset {hex(konum)}')
    print()
