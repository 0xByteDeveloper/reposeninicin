#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-3g: 0x106ea6aa akışının ÇEVRİMDIŞI DEŞİFRESİ.
Okuyucu zincirleri (v407_3f):
  dword: mov ecx,[edi]; add edi,4; xor ecx,ebx; ror ecx,1; sub ecx,0x31b03663; …
  bayt:  movzx eax,[edi]; lea edi,[edi+1]; …; xor al,bl; ror al,1; …
OKPREG kayıtlarındaki canlı EBX ile dword'ları deşifre et:
  dword' = ror(dword ^ ebx, 1) − 0x31b03663   → adres/parametre mi?
"""
import json

okpreg = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere_reg.json'))
# (insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp) — hepsi hex-string


def rol32(x, n):
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def ror32(x, n):
    return ((x >> n) | (x << (32 - n))) & 0xFFFFFFFF


kayitlar = [r for r in okpreg if r[1] != '0x10721d6d']
print(f"okuyucu kayıtları: {len(kayitlar)}")
print("ilk 30 kayıt — canlı yazmaçlar + dword deşifre denemesi:")
for r in kayitlar[:30]:
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = r
    i_eax, i_ebx, i_ecx, i_edi = (int(x, 16) for x in (eax, ebx, ecx, edi))
    print(f"  #{int(insn):,} EIP={eip} EAX=0x{i_eax:08x} EBX=0x{i_ebx:08x} "
          f"ECX=0x{i_ecx:08x} EDI=0x{i_edi:08x} ESI={esi} EBP={ebp}")

# dword okuyucu kayıtları (s4 okumalar): ECX öncesi = değil; değer OKP'ten gerekli
okp = json.load(open('/home/z/my-project/work/v385/v407k2_oku_pencere.json'))
okp_d = {int(r[0]): (r[1], int(r[2]), int(r[3], 16), r[4]) for r in okp
         if r[4] != '0x10721d6d'}
print("\ndword deşifresi (ror(d^ebx,1) − 0x31b03663):")
for r in kayitlar[:40]:
    insn_i = int(r[0])
    if insn_i in okp_d and okp_d[insn_i][1] == 4:
        addr, sz, val, eip = okp_d[insn_i]
        ebx = int(r[3], 16)
        dec = (ror32(val ^ ebx, 1) - 0x31b03663) & 0xFFFFFFFF
        isaret = ''
        if 0x10000000 <= dec < 0x10c03000:
            isaret = ' ← İMAJ ADRESİ!'
        elif dec < 0x10000:
            isaret = f' ← küçük (boyut?)'
        print(f"  #{insn_i:,} [{addr}] 0x{val:08x} ^EBX=0x{ebx:08x} → 0x{dec:08x}{isaret}")
