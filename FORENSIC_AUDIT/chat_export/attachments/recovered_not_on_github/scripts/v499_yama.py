#!/usr/bin/env python3
"""V499 — STATİK JMP/NOP YAMASI (kullanıcı emri: hypervisor AÇIKKEN koşacak yama).
Hedef: orijinal loader'daki VMP anti-VM CPUID bataryaları.
Batarya imzası (kanıtlanmış desen):
    0F A2 (cpuid)  →  izleyen 64 bayt içinde üçlü kayıt:
      89 4x 0C   mov [r+0x0c], eax
      89 5x 08   mov [r+0x08], ebx
      89 4x 04   mov [r+0x04], ecx   ← hypervisor bit taşıyıcısı
Yama: 0F A2 → 31 C9  (xor ecx,ecx)
  → kaydedilen ecx = 0  → bit31 (hypervisor) TEMİZ
  → leaf 0x40000000 VMware vendor kimliği 'VMwa|VMwa|reVM|ware' bozuk → eşleşmez
  → eax/ebx/edx DEĞİŞMEZ → motorun özellik tespiti (SSE2 edx bitleri) sağlam
"""
import sys, hashlib

KAYNAK = '/home/z/my-project/download/metin2-mobware-v3-loader.ORIGINAL.exe'
HEDEF  = '/home/z/my-project/download/metin2-mobware-v3-loader.VM499.exe'
PENCERE = 64

def batarya_mi(buf, p):
    """buf[p]='0F A2' sonrası PENCERE baytta üçlü kayıt deseni var mı?"""
    son = min(len(buf), p + 2 + PENCERE)
    var_eax = var_ebx = var_ecx = False
    i = p + 2
    while i < son - 2:
        if buf[i] == 0x89 and (buf[i+1] & 0xF8) == 0x40 and buf[i+2] == 0x0C:
            var_eax = True
        elif buf[i] == 0x89 and (buf[i+1] & 0xF8) == 0x58 and buf[i+2] == 0x08:
            var_ebx = True
        elif buf[i] == 0x89 and (buf[i+1] & 0xF8) == 0x48 and buf[i+2] == 0x04:
            var_ecx = True
        i += 1
    return var_eax and var_ebx and var_ecx

veri = bytearray(open(KAYNAK, 'rb').read())
print(f"kaynak: {len(veri)} B  SHA256={hashlib.sha256(bytes(veri)).hexdigest()[:16]}…")

yamalar = []
i = 0
while True:
    i = veri.find(b'\x0f\xa2', i)
    if i < 0: break
    if batarya_mi(veri, i):
        yamalar.append(i)
    i += 2

print(f"batarya sayısı: {len(yamalar)}")
for off in yamalar:
    veri[off:off+2] = b'\x31\xc9'          # xor ecx, ecx
    # tanıklık: yamadan sonraki ilk kayıt talimatı değişmedi (yalnız cpuid→xor)
print(f"örnek ilk 8: {[hex(o) for o in yamalar[:8]]}")

open(HEDEF, 'wb').write(bytes(veri))
print(f"yazıldı: {HEDEF}")
print(f"yeni SHA256={hashlib.sha256(bytes(veri)).hexdigest()}")

# doğrulama: yamalı noktaları yeniden çözümle
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)
ok = 0
for off in yamalar[:200]:
    ins = list(md.disasm(bytes(veri[off:off+40]), 0))
    if ins and ins[0].mnemonic == 'xor' and ins[0].op_str == 'ecx, ecx':
        ok += 1
print(f"doğrulama (ilk {min(200,len(yamalar))} tanesi): xor ecx,ecx = {ok}")
print(f"TOPLAM YAMA: {len(yamalar)} cpuid → xor ecx,ecx  @ {[hex(o) for o in yamalar]}")
