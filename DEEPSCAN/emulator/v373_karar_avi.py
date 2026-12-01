#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — KARAR DALI AVI:
1. olay_yazma'dan string'in İLK bayt yazmasını ve yazan EIP'leri bul
2. tam izde bu EIP'lerin ilk görünüşünden 200 talimat geriye disasm et
3. koşullu dalları listele → karar dalı = mesaj fazına giren
"""
import json, sys, struct

D = '/home/z/my-project/work/v373'
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
md = Cs(CS_ARCH_X86, CS_MODE_32)

def pe_rva2off(secs, rva):
    for lo, hi, off in secs:
        if lo <= rva < hi:
            return off + (rva - lo)
    return None

def analize(tag, dll_path, secs):
    print(f'{"=" * 72}\n### {tag}')
    yaz = json.load(open(f'{D}/{tag}_olay_yazma.json'))       # [insn, addr, size, value, eip]
    yigin = open(f'{D}/{tag}_olay_yigin.bin', 'rb').read()
    dll = open(dll_path, 'rb').read()

    hedef = 'File corrupted'.encode('utf-16-le')
    i = yigin.find(hedef)
    assert i >= 0, 'string yığında yok'
    str_adr = 0x2f6000 + i
    print(f'string @0x{str_adr:08x} (yığın dökümü ofseti {i:#x})')

    # string'in İLK 8 baytının yazılmaları (her boyut)
    ilk_yaz = None
    for n, a, s, v, e in yaz:
        ai = int(a, 16)
        if str_adr <= ai < str_adr + 8:
            if ilk_yaz is None:
                ilk_yaz = (int(n), ai, s, v, e)
                break
    print(f'string ilk yazma: @insn#{ilk_yaz[0]:,} [0x{ilk_yaz[1]:08x}] sz={ilk_yaz[2]} '
          f'v=0x{ilk_yaz[3]} yazan EIP=0x{ilk_yaz[4]}')

    # string bölgesine yazan TÜM EIP'ler (son 3M pencere)
    olay_insn = int(json.load(open(f'{D}/{tag}_ozet.json'))['olay_insn'])
    yazarlar = {}
    for n, a, s, v, e in yaz:
        if int(n) >= olay_insn - 3_000_000 and str_adr - 0x20 <= int(a, 16) < str_adr + 0xA0:
            yazarlar.setdefault(e, []).append(int(n))
    print(f'string bölgesi yazar EIP\'ler: {len(yazarlar)} — '
          f'{[(e, len(v)) for e, v in sorted(yazarlar.items(), key=lambda kv: min(kv[1]))[:8]]}')
    yazar_eip = {int(e, 16) for e in yazarlar}

    # tam iz tara: bu EIP'lerin olay öncesi İLK görünüşü
    tamiz = f'{D}/{tag}_tamiz.txt'
    hit_idx = None
    hit_insn = None
    pencere = []          # (insn, eip) — hepsi RAM'e sığar mı? 5-20M satır... akış tara
    with open(tamiz) as f:
        for idx, line in enumerate(f):
            parts = line.split()
            if len(parts) != 2:
                continue
            n, a = int(parts[0]), int(parts[1], 16)
            pencere.append((n, a))
            if a in yazar_eip and n >= ilk_yaz[0] - 2_000_000:
                hit_idx = idx
                hit_insn = n
                break
            if len(pencere) > 400000:
                del pencere[:200000]
    print(f'iz içinde string-yazar ilk görünüş: satır {hit_idx:,} @insn#{hit_insn:,}')
    if hit_idx is None:
        print('BULUNAMADI — iz penceresi dar?')
        return

    # görünüşten 300 talimat geriye + 20 ileriye disasm
    bas = max(0, len(pencere) - 300)
    alt = pencere[bas:]
    print(f'\n=== KARAR BÖLGESİ (ilk yazar görünüşünden 300 talimat öncesi) ===')
    for n, a in alt:
        rva = a - 0x10000000
        off = pe_rva2off(secs, rva)
        if off is None:
            print(f'  #{n:,} 0x{a:08x}: (imaj dışı)')
            continue
        code = dll[off:off + 16]
        try:
            insn = next(md.disasm(code, a))
            isaret = ' <<<< STRING YAZAR' if a in yazar_eip else ''
            print(f'  #{n:,} 0x{a:08x}: {insn.mnemonic} {insn.op_str}{isaret}')
        except StopIteration:
            print(f'  #{n:,} 0x{a:08x}: ?')

if __name__ == '__main__':
    SING = [(0x506000, 0xbf7000, 0x5fa200)]     # .UzA2: rva aralığı → dosya ofseti (RSZ bölgesi)
    # doğru ofseti pefile'dan alalım
    import pefile
    def bolumler(p):
        pe = pefile.PE(p)
        return [(s.VirtualAddress, s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData),
                 s.PointerToRawData) for s in pe.sections if s.SizeOfRawData]
    analize('sbase3', '/home/z/my-project/work/binaries/Singularity_final.dll',
            bolumler('/home/z/my-project/work/binaries/Singularity_final.dll'))
