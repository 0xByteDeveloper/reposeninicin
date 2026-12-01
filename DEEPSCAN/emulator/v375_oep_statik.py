#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-19: UNPACKED .text statik OEP + IAT çağrı analizi.

Yöntemler:
  1) TLS indeks (0x10152158) referansları — CRT/TLS init kodu OEP bölgesinde
  2) .text içindeki IAT-slot çağrıları (call/jmp [0x105cd0xx]) — uygulamanın import kullanımı
  3) Klasik DllMain/_DllMainCRTStartup desenleri (push ebp; mov ebp,esp + API çağrı zinciri)
  4) .text fonksiyon başlangıçları + ilk çağrılan fonksiyonlar (OEP adayı sıralaması)
"""
import struct
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
pe = pefile.PE(DLL); data = open(DLL, 'rb').read()
md = Cs(CS_ARCH_X86, CS_MODE_32)

def sec(name):
    for s in pe.sections:
        if s.Name.decode().rstrip(chr(0)) == name:
            return s
    return None

st = sec('.text')
text = data[st.PointerToRawData:st.PointerToRawData + st.SizeOfRawData]
TVA = BASE + st.VirtualAddress
print(f".text: VA=0x{TVA:08x} boyut=0x{len(text):x}")

# --- 1) TLS indeks referansları ---
TLS_IDX = 0x10152158
tls_ref = []
for i in range(len(text) - 4):
    if struct.unpack_from('<I', text, i)[0] == TLS_IDX:
        tls_ref.append(TVA + i)
print(f"\nTLS indeks (0x{TLS_IDX:08x}) referansları: {len(tls_ref)}")
for a in tls_ref[:10]:
    print(f"  VA=0x{a:08x} (RVA 0x{a-BASE:08x})")

# --- 2) IAT slot referansları (0x105cd000-0x105cd0a8) ---
iat_ref = {}
for i in range(len(text) - 4):
    v = struct.unpack_from('<I', text, i)[0]
    if 0x105cd000 <= v < 0x105cd0a8:
        iat_ref.setdefault(v, []).append(TVA + i)
print(f"\nIAT slot referansları: {len(iat_ref)} slot, toplam {sum(len(v) for v in iat_ref.values())} referans")
for slot in sorted(iat_ref)[:30]:
    print(f"  slot 0x{slot:08x}: {len(iat_ref[slot])} referans — ilk: 0x{iat_ref[slot][0]:08x}")

# --- 3) call dword ptr [imm32] (IAT çağrıları) —opcode FF 15---
print("\nFF 15 (call [imm32]) — IAT/başka tabloya dolaylı çağrılar:")
ff15 = []
for i in range(len(text) - 6):
    if text[i] == 0xFF and text[i+1] == 0x15:
        tgt = struct.unpack_from('<I', text, i + 2)[0]
        if 0x10000000 <= tgt < 0x10c10000:
            ff15.append((TVA + i, tgt))
print(f"toplam {len(ff15)} (imge içi hedefli)")
from collections import Counter
tgt_say = Counter(t for _, t in ff15)
print("en çok hedeflenen tablo slotları:")
for t, n in tgt_say.most_common(15):
    print(f"  0x{t:08x}: {n}x çağrı")

# --- 4) OEP adayı: TLS referansı çevresindeki fonksiyon + CRT desenleri ---
print("\n--- TLS ref çevresi disasm (varsa) ---")
if tls_ref:
    a = tls_ref[0] & ~0xF
    off = a - TVA
    for i in md.disasm(text[off:off+100], a):
        print(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")
        if i.address > a + 60: break

# --- 5) GetSystemTimeAsFileTime/QueryPerformanceCounter çağrısı OEP'e yakın olur (CRT cookie init)
#    FF15 hedefleri arasında bu API'lerin slotları (IAT listesinde yok — gizli import!)
#    Uygulama importları runtime'da çözülüyor → statik IAT çağrıları tablo-üstü adrese
print("\n--- .text başı (ilk 40 talimat) ---")
for i in md.disasm(text[:120], TVA):
    print(f"  0x{i.address:08x}: {i.mnemonic} {i.op_str}")
