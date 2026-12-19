#!/usr/bin/env python3
"""V499-2 — gerçek CPUID batarya yerlerinin kesinleştirilmesi.
Ayrıştırıcı: PE elle çözülür (VMP bölüm tablosunu bozar), her 0F A2 için
ileride 40 talimat çözülür; şu kanıtlar aranır:
  A) kayıt deseni  : mov [x+0xc],eax + mov [x+8],ebx  (cpuid sonucu saklama)
  B) bit31 testi   : 0x80000000 maskeli test/bt/and  veya 'bt reg, 0x1f'
  C) vendor        : VMwareVMware / KVMKVMKVM / Microsoft Hv / XenVMM / VBoxVBox
Düz string taraması da tüm dosyalara uygulanır.
"""
import re, struct, sys
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

KOK = '/home/z/my-project/download'
DOSYALAR = [
    ('ORIGINAL-loader', f'{KOK}/metin2-mobware-v3-loader.ORIGINAL.exe'),
    ('UNPACKED-loader', f'{KOK}/metin2-mobware-v3-loader.UNPACKED.exe'),
    ('OEP-loader',      f'{KOK}/metin2-mobware-v3-loader.OEP.exe'),
    ('UNPACKED-dll',    f'{KOK}/metin2-mobware-v3.dll.UNPACKED.dll'),
    ('OEP-dll',         f'{KOK}/metin2-mobware-v3.dll.OEP.dll'),
]

md = Cs(CS_ARCH_X86, CS_MODE_32)

VENDORLAR = [b'VMwareVMware', b'KVMKVMKVM', b'Microsoft Hv', b'XenVMMXenVMM',
             b'VBoxVBoxVBox', b'prl hyper', b'vmware', b'VirtualBox', b'VBOX', b'vmtools']

def pe_elle(veri):
    try:
        if veri[:2] != b'MZ': return None
        lf = struct.unpack_from('<I', veri, 0x3c)[0]
        if veri[lf:lf+4] != b'PE\x00\x00': return None
        makine = struct.unpack_from('<H', veri, lf+4)[0]
        nsec = struct.unpack_from('<H', veri, lf+6)[0]
        optsz = struct.unpack_from('<H', veri, lf+20)[0]
        ep = struct.unpack_from('<I', veri, lf+24+16)[0]
        baz = struct.unpack_from('<I', veri, lf+24+28)[0]
        secs = []
        st = lf + 24 + optsz
        for i in range(nsec):
            o = st + i*40
            ad = veri[o:o+8].rstrip(b'\x00').decode('latin1', 'replace')
            vsz, va, rdsz, rptr = struct.unpack_from('<IIII', veri, o+8)
            karak = struct.unpack_from('<I', veri, o+36)[0]
            secs.append((ad, va, vsz, rptr, rdsz, karak))
        return {'ep': ep, 'baz': baz, 'secs': secs, 'mach': makine}
    except Exception:
        return None

def analiz(yol, ad):
    veri = open(yol, 'rb').read()
    pe = pe_elle(veri)
    print(f"\n{'='*76}\n### {ad} ({len(veri)} B)")
    if pe:
        print(f"   EP_rva={hex(pe['ep'])} ImageBase={hex(pe['baz'])} nsec={len(pe['secs'])}")
        for s in pe['secs']:
            print(f"   sec {s[0]:10s} VA={hex(s[1])} VS={hex(s[2])} raw={hex(s[3])}/{hex(s[4])} ch={hex(s[5])}")
        # EP hangi bölümde?
        for s in pe['secs']:
            if s[1] <= pe['ep'] < s[1] + s[2]:
                print(f"   -> EP bunun içinde: {s[0]} (rva-off dosya karsiligi: {hex(s[3] + (pe['ep']-s[1]))})")
    # vendor / string taraması
    print("   -- string taramasi --")
    for v in VENDORLAR:
        for m in re.finditer(re.escape(v), veri, re.IGNORECASE if len(v) < 5 else 0):
            kes = veri[max(0, m.start()-48):m.start()+96]
            txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in kes)
            print(f"   [str @{hex(m.start())}] '{v.decode()}'  …{txt}…")
    for pat in (b'orry', b'irtual', b'can not', b'cannot run'):
        for m in re.finditer(re.escape(pat), veri, re.IGNORECASE):
            kes = veri[max(0, m.start()-64):m.start()+160]
            txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in kes)
            print(f"   [msg @{hex(m.start())}] '{pat.decode()}'  …{txt}…")

    # CPUID batarya analizi
    print("   -- CPUID bataryalari (kayit deseni + bit31 testi) --")
    hits = [m.start() for m in re.finditer(re.escape(b'\x0f\xa2'), veri)]
    gercek = 0
    for off in hits:
        kod = veri[off:off+220]
        ins = list(md.disasm(kod, 0))
        if len(ins) < 4: continue
        metinler = [f"{i.mnemonic} {i.op_str}" for i in ins[:40]]
        kayit = any('mov' in m and ', eax' in m and ('+ 0xc' in m or '+ 12' in m) for m in metinler[:8]) and \
                any('mov' in m and ', ebx' in m for m in metinler[:10])
        bit31 = any(('0x80000000' in m) for m in metinler)
        bt31 = any(m.startswith('bt ') and ('0x1f' in m) for m in metinler)
        if kayit or bit31 or bt31:
            gercek += 1
            print(f"\n   *** BATARYA @dosya-off {hex(off)}  kayit={kayit} bit31={bit31} bt31={bt31}")
            for m in metinler[:16]:
                print(f"      {m}")
    print(f"\n   toplam cpuid={len(hits)}  batarya-adayi={gercek}")

for ad, yol in DOSYALAR:
    try:
        analiz(yol, ad)
    except FileNotFoundError:
        print(f"\n### {ad}: YOK")
