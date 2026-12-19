#!/usr/bin/env python3
"""V499-3 — bit31/vendor testlerinin GLOBAL bayt avcısı (orijinal loader).
Aranan somut kanıtlar (.dumbass#2 bölgesi + tüm dosya):
  - test/bt/shr ile 0x80000000 maskesi (ecx/eax/[mem])  → hypervisor bit testi
  - bt reg, 0x1f / shr reg, 0x1f
  - vendor karşılaştırma sabitleri: cmp ebx/ecx/edx, 'VMwa'/'reVM'/'ware'/'Micr'/'KVMK'/'XenV'/'VBox'
  - her batarya cpuid'inden GERİYE 160B: eax'a leaf yüklendiği yer (b8 imm / 6a imm)
Her isabet için capstone ile bağlam + en yakın batarya cpuid'i eşleştirilir.
"""
import re, struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

YOL = '/home/z/my-project/download/metin2-mobware-v3-loader.ORIGINAL.exe'
veri = open(YOL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def baglam(off, oncu=64, sonraki=48):
    bas = max(0, off - oncu)
    kod = veri[bas:off + sonraki]
    sat = []
    for i in md.disasm(kod, bas):
        isaret = '  <<<<' if i.address <= off < i.address + i.size else ''
        if abs(i.address - off) < oncu + sonraki:
            sat.append(f"{hex(i.address)}  {i.bytes.hex():20s} {i.mnemonic} {i.op_str}{isaret}")
    return sat

print("=" * 76)
print("### MASK/BIT31 aramaları")
maskeler = [
    (b'\xf7\xc1\x00\x00\x00\x80', 'test ecx,0x80000000'),
    (b'\xa9\x00\x00\x00\x80',     'test eax,0x80000000'),
    (b'\xf7\xc2\x00\x00\x00\x80', 'test edx,0x80000000'),
    (b'\xf7\xc3\x00\x00\x00\x80', 'test ebx,0x80000000'),
    (b'\x0f\xba\xe1\x1f',         'bt ecx,0x1f'),
    (b'\x0f\xba\xe0\x1f',         'bt eax,0x1f'),
    (b'\xc1\xe9\x1f',             'shr ecx,0x1f'),
    (b'\xc1\xe8\x1f',             'shr eax,0x1f'),
    (b'\x0f\xba\x21',             'bt [ecx],imm8(1f?)'),
]
for desen, ad in maskeler:
    for m in re.finditer(re.escape(desen), veri):
        off = m.start()
        print(f"\n*** {ad}  @dosya {hex(off)}")
        for s in baglam(off): print('   ', s)

print("\n" + "=" * 76)
print("### VENDOR karşılaştırma sabitleri (cmp reg, imm32)")
vendorlar = [
    (b'\x81\xfb\x56\x4d\x77\x61', "cmp ebx,'VMwa'"),
    (b'\x81\xfb\x72\x65\x4d\x56', "cmp ebx,'reVM'"),
    (b'\x81\xfb\x65\x77\x61\x72', "cmp ebx,'ware'"),
    (b'\x81\xf9\x69\x63\x72\x6f', "cmp ecx,'icro'"),
    (b'\x81\xfb\x4d\x69\x63\x72', "cmp ebx,'Micr'"),
    (b'\x81\xfb\x4b\x56\x4d\x4b', "cmp ebx,'KVMK'"),
    (b'\x81\xfb\x58\x65\x6e\x56', "cmp ebx,'XenV'"),
    (b'\x81\xfb\x42\x6f\x78\x56', "cmp ebx,'VBox'"),
    (b'\x81\xf8\x56\x4d\x77\x61', "cmp eax,'VMwa'"),
    (b'\x81\xfe\x56\x4d\x77\x61', "cmp esi,'VMwa'"),
    (b'\x81\xff\x56\x4d\x77\x61', "cmp edi,'VMwa'"),
]
for desen, ad in vendorlar:
    for m in re.finditer(re.escape(desen), veri):
        off = m.start()
        print(f"\n*** {ad}  @dosya {hex(off)}")
        for s in baglam(off): print('   ', s)

# ek: 'VMwa' 4'lüsü string olarak düz geçiyorsa
for m in re.finditer(re.escape(b'VMwa'), veri):
    print(f"[düz 'VMwa' string @{hex(m.start())}]")

print("\n" + "=" * 76)
print("### BATARYA CPUID'lerinden GERİYE leaf yükleme taraması")
hits = [m.start() for m in re.finditer(re.escape(b'\x0f\xa2'), veri)]
for off in hits:
    ger = veri[max(0, off-160):off]
    ins = list(md.disasm(ger, 0))
    # son 'mov eax, imm' / 'push imm; pop eax' bul
    yaprak = None
    for i in reversed(ins):
        if i.mnemonic == 'mov' and i.op_str.startswith('eax, 0x'):
            yaprak = i.op_str.split(', ')[1]; break
        if i.mnemonic == 'push' and i.op_str.startswith('0x') and len(i.op_str) <= 12:
            yaprak = f'push {i.op_str}'; break
    kod = veri[off:off+40]
    sonr = [f"{x.mnemonic} {x.op_str}" for x in md.disasm(kod, 0)][:5]
    kayit = any('mov' in m2 and ', eax' in m2 and ('+ 0xc' in m2) for m2 in sonr)
    if kayit:
        print(f"cpuid @{hex(off)}  leaf~{yaprak}  sonrası: {'; '.join(sonr[:3])}")
