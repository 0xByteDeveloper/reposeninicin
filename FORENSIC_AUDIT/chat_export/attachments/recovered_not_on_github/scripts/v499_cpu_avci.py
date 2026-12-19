#!/usr/bin/env python3
"""V499 — VMProtect CPUID anti-VM avcısı.
Orijinal loader / unpacked / OEP eserlerinde:
  1) '0F A2' (CPUID) bayt desenleri
  2) CPUID sonrası hypervisor-bit testleri (ecx/eax bit31 / bt / shr)
  3) düz string: 'Sorry', 'Virtual Machine', 'VMware', 'VBox', 'cpuid'
Çıktı: hit listesi + capstone disasm bağlamı.
"""
import sys, re, json
import pefile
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
md.detail = False

BAGLAM_ONCU = 8     # CPUID'den sonra taranacak talimat sayısı
PENCERE     = 72    # CPUID'den sonraki bayt penceresi

def pe_bilgi(veri):
    try:
        pe = pefile.PE(data=veri, fast_load=True)
        ep = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        baz = pe.OPTIONAL_HEADER.ImageBase
        sec = [(s.Name.rstrip(b'\x00').decode('latin1'), hex(baz + s.VirtualAddress),
                s.VirtualSize, s.PointerToRawData, s.SizeOfRawData)
               for s in pe.sections]
        return ep, baz, sec
    except Exception as e:
        return None, None, [f'PE-ERR {e}']

def deseni_bul(veri, desen):
    return [m.start() for m in re.finditer(re.escape(desen), veri)]

def disasm_pencere(veri, off, uzun=PENCERE):
    kod = veri[off:off+uzun]
    satirlar = []
    for i in md.disasm(kod, 0):
        satirlar.append(f"{i.bytes.hex()}  {i.mnemonic} {i.op_str}")
        if len(satirlar) >= 14:
            break
    return satirlar

def talimat_analiz(satirlar):
    """CPUID'den sonra hypervisor-bit testi var mı? (ecx/eax bit31)"""
    bulgular = []
    for s in satirlar[:BAGLAM_ONCU]:
        t = s.split(None, 2)
        mn = t[1] if len(t) > 1 else ''
        ops = t[2] if len(t) > 2 else ''
        if mn in ('test', 'bt', 'shr', 'sar', 'and') :
            if ('ecx' in ops or 'eax' in ops) and ('0x80000000' in ops or '0x1f' in ops or '31' in ops):
                bulgular.append(s)
    return bulgular

def string_ara(veri):
    bul = []
    for pat in (b'orry', b'irtual', b'Mware', b'VBox', b'VirtualBox', b'QEMU', b'cpuid', b'CPUID'):
        for m in re.finditer(re.escape(pat), veri, re.IGNORECASE):
            kesit = veri[max(0, m.start()-40):m.start()+80]
            # sadece yazdırılabilir çevre tut
            txt = ''.join(chr(c) if 32 <= c < 127 else '.' for c in kesit)
            bul.append((m.start(), pat.decode(), txt))
    return bul

for ad, yol in DOSYALAR:
    try:
        veri = open(yol, 'rb').read()
    except FileNotFoundError:
        print(f"\n### {ad}: DOSYA YOK"); continue
    ep, baz, sec = pe_bilgi(veri)
    print(f"\n{'='*72}\n### {ad}  ({len(veri)} B)  EP={ep and hex(ep)} ImageBase={baz and hex(baz)}")
    for s in sec: print('   sec:', s)
    # CPUID desenleri
    hits = deseni_bul(veri, b'\x0f\xa2')
    print(f"   CPUID(0F A2) sayisi: {len(hits)}")
    ilgi = []
    for off in hits:
        sat = disasm_pencere(veri, off)
        tests = talimat_analiz(sat)
        if tests or True:  # hepsini tut, testi olanları işaretle
            ilgi.append((off, sat[:6], tests))
    for off, sat, tests in ilgi[:40]:
        isaret = ' <== HYPERVISOR-TEST' if tests else ''
        print(f"   @off {hex(off)}:{isaret}")
        for s in sat: print(f"      {s}")
        for t in tests: print(f"      TEST: {t}")
    # stringler
    st = string_ara(veri)
    print(f"   string adaylari: {len(st)}")
    for off, pat, txt in st[:12]:
        print(f"   [str @{hex(off)} / '{pat}'] {txt[:110]}")
