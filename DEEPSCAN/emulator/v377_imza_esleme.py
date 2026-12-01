#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V377-5: İmza-tabanlı çağrı-sitesi eşlemesi (MOB).

1) 282 CFG çağrı-sitesini yeniden çıkar (mov ecx,X; call [0x1010b334]; mov ecx,Y; call X deseni)
2) Hedef fonksiyonların ilk talimatlarını disassemble → sınıfla:
   a) VM-girişi (retard bölgesine jmp/call) — sanallaştırılmış import gövdesi
   b) gerçek uygulama kodu
3) API çağrı zaman çizelgesi (api_insn) + isim-blob konumları (manifest) ile korelasyon
4) Çıktı: hedef → sınıf → API adayı tablosu
"""
import json, re, struct
from collections import Counter, defaultdict
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
CFG_SLOT = 0x1010b334

pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off is not None and off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None
md = Cs(CS_ARCH_X86, CS_MODE_32)

# 1) CFG çağrı siteleri: call [0x1010b334] (FF 15 34 B3 10 10) taraması
hedef = CFG_SLOT - BASE
pattern = bytes([0xFF, 0x15]) + struct.pack('<I', CFG_SLOT)
siteler = []
for s in pe.sections:
    sec_data = data[s.PointerToRawData:s.PointerToRawData + s.SizeOfRawData]
    idx = sec_data.find(pattern)
    while idx != -1:
        va = BASE + s.VirtualAddress + idx
        siteler.append(va)
        idx = sec_data.find(pattern, idx + 1)
print(f"call [0x{CFG_SLOT:08x}] sitesi: {len(siteler)} adet")

# her sitenin öncesindeki 'mov ecx, HEDEF' (B9 xx xx xx xx) — hedef çıkar
cfg_cagrilari = []
for va in siteler:
    off = rva2off(va - BASE)
    onceki = data[off-5:off]
    if onceki[0] == 0xB9:  # mov ecx, imm32
        hedef_fn = struct.unpack('<I', onceki[1:5])[0]
        cfg_cagrilari.append((va, hedef_fn))
print(f"mov ecx,X + call deseni: {len(cfg_cagrilari)}")
hedef_sayac = Counter(h for _, h in cfg_cagrilari)
print(f"benzersiz hedef: {len(hedef_sayac)}; en sık 8: {[(hex(a), b) for a, b in hedef_sayac.most_common(8)]}")

# 2) hedef sınıflaması — ilk talimatlar
def siniflandir(fn):
    off = rva2off(fn - BASE)
    if off is None:
        return ('imaj-dışı', [])
    ins = list(md.disasm(data[off:off+24], fn))
    if not ins:
        return ('çözülemedi', [])
    t0 = ins[0]
    # VM bölgeleri: .retard0 0x154000+, .retard1 0x550000+
    def bolge(va):
        rva = va - BASE
        if 0x1000 <= rva < 0x10aa21: return '.text'
        if 0x154000 <= rva < 0x54fe0d: return '.retard0'
        if 0x550000 <= rva < 0xc00320: return '.retard1'
        if 0x10b000 <= rva < 0x132642: return '.rdata'
        return f'?{rva:x}'
    # jmp/call doğrudan VM bölgesine?
    for t in ins[:3]:
        if t.mnemonic in ('jmp', 'call') and t.op_str.startswith('0x'):
            try:
                tgt = int(t.op_str, 16)
                if '.retard' in bolge(tgt):
                    return (f'VM-girişi→{bolge(tgt)}', [(t.mnemonic, t.op_str)])
            except ValueError:
                pass
    return (f'kod({bolge(fn)})', [(t.mnemonic, t.op_str) for t in ins[:2]])

siniflar = defaultdict(list)
for fn, _ in hedef_sayac.items():
    sinif, ilk = siniflandir(fn)
    siniflar[sinif].append((fn, ilk))
print("\n=== HEDEF SINIFLARI ===")
for s, fns in sorted(siniflar.items(), key=lambda x: -len(x[1])):
    print(f"  {s}: {len(fns)} hedef")
    for fn, ilk in fns[:4]:
        print(f"    0x{fn:08x}: {'; '.join(f'{m} {o}' for m, o in ilk)}")

# 3) api_insn zaman çizelgesi + isim konumları korelasyonu
api = json.load(open('/home/z/my-project/work/v376/mpiv2_api_insn.json'))
print(f"\n=== API ÇAĞRI ZAMAN ÇİZELGESİ (mpiv2 pivot penceresi) ===")
for insn, ad, argc, args in api:
    print(f"  #{insn:,} {ad}({argc} arg)")

# 4) VM-girişi hedefleri ↔ handler katalog korelasyonu
katalog = json.load(open('/home/z/my-project/download/mob_handler_katalog.json'))
print(f"\nhandler katalog: {type(katalog).__name__}, {len(katalog)} giriş")
if isinstance(katalog, dict):
    for k in list(katalog)[:5]:
        print(f"  {k}: {str(katalog[k])[:120]}")
elif isinstance(katalog, list) and katalog:
    print(f"  örnek: {str(katalog[0])[:200]}")

json.dump([[hex(va), hex(h)] for va, h in cfg_cagrilari],
          open('/home/z/my-project/work/v377/v377_cfg_cagri_siteleri.json', 'w'))
print(f"\n→ work/v377/v377_cfg_cagri_siteleri.json ({len(cfg_cagrilari)} site)")
