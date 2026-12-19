#!/usr/bin/env python3
"""v497 — loader .dumbass#2 statik kod çözümlemesi:
V496 relay izindeki ret-adresleri çevresinde capstone pencereli disasm.
Amaç: VM-tespit hata yolunun (MessageBoxW zinciri) statik yamalanabilir yapısı.
"""
import struct, sys
from capstone import *

LDR = '/home/z/my-project/work/mob497/mobware-external/metin2-mobware-v3-loader.exe'
BASE = 0x400000

data = open(LDR, 'rb').read()

# --- bölüm tablosu + RVA->dosya çözümü ---
e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
sec_off = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = sec_off + 40*i
    name = data[o:o+8].rstrip(b'\x00').decode('latin1')
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((name, va, vs, rp, rs))
    print(f"{name:<9} VA=0x{va:08x} VS=0x{vs:08x} RAW=0x{rp:08x} RS=0x{rs:08x}")

def rva2off(rva):
    for name, va, vs, rp, rs in secs:
        if va <= rva < va + max(vs, rs):
            if rs == 0:
                return None  # runtime-üretilmiş bölüm
            return rp + (rva - va)
    return None

# ret-adresleri (V496 relay_kesit.txt) — VA cinsinden
RETS = {
    'GetModuleHandleA(NTDLL)':  0x00ca179a,
    'GetModuleHandleA(USER32)': 0x00bb4997,
    'CloseHandle(deadc0de)':     0x00b327ba,
    'VirtualQuery':              0x004d79a8,  # .dumbass#1 — runtime!
    'GetModuleFileNameW':        0x00c1ad75,
    'GetProcessWindowStation':   0x00c71407,
    'GetUserObjectInformationW': 0x00c693e6,
    'LoadLibraryA(user32)':      0x00c6261e,
    'MessageBoxW':               0x00bd9bcb,
}

md = Cs(CS_ARCH_X86, CS_MODE_32)
md.detail = False

WIN_BACK = 220   # ret-adresinden geriye pencere
WIN_FWD  = 40

for etiket, va in sorted(RETS.items(), key=lambda kv: kv[1]):
    rva = va - BASE
    off = rva2off(rva)
    print('=' * 78)
    print(f"[{etiket}] VA=0x{va:08x} RVA=0x{rva:08x} " +
          (f"dosya=0x{off:08x}" if off is not None else
           " RUNTIME-bölüm (dosyada YOK — .dumbass#1)"))
    if off is None:
        continue
    # geriye yürü: en eski hizalı başlangıcı bulmak için ham kaydırmalı tara
    start = off - WIN_BACK
    buf = data[start: off + WIN_FWD]
    # ret-adresine kadar olan talimatları akış olarak çöz (sabit adım taraması değil:
    # geride kalan kısmı 16-byte hizalı çoklu başlangıçtan çözüp ret'e tam düşeni seç)
    best = None
    for delta in range(0, 64, 1):
        s = start - delta if start - delta >= 0 else 0
        ok = False
        addr = BASE + rva - (off - s)
        try:
            insns = list(md.disasm(data[s:off], addr))
            if insns and insns[-1].address + insns[-1].size == va:
                best = insns
                break
        except Exception:
            pass
    insns_pre = best if best else []
    print(f"  (ret'e tam düşen çözüm: {'EVET' if best else 'hayır — kaba pencere'})")
    for ins in insns_pre[-16:]:
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
    # ret sonrası
    print('  --- RET sonrası ---')
    for ins in md.disasm(data[off:off+WIN_FWD], va):
        print(f"  0x{ins.address:08x}: {ins.bytes.hex():<20} {ins.mnemonic} {ins.op_str}")
