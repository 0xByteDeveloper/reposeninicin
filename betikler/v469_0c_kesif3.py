#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V469-0c: TOHUM KEŞFİ v3 — parametre ızgarası.

Sıkı rejim ayrımı: BORU (dispatch-sonuna dek jcc hep DÜŞÜŞ) / KUYRUK
(dispatch-sonrası kararlanabilir jcc KARARLI, esp-türetilmiş takibiyle).
Izgara: aday genişliği × sahip-sıfırlama genişliği × call davranışı.
Çıktı: hedeflere (MOB 2822 / SING 2106) en yakın kombinasyon.
"""
import struct
import sys
from collections import Counter

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

sys.path.insert(0, '/home/z/my-project/scripts')
from v469_0b_kesif2 import bolumler, rva2off

TUM = ('dword ptr [esi]', 'dword ptr [edi]', 'word ptr [esi]',
       'word ptr [edi]', 'byte ptr [esi]', 'byte ptr [edi]')
DW = ('dword ptr [esi]', 'dword ptr [edi]')
REG32 = {'eax': 'eax', 'ebx': 'ebx', 'ecx': 'ecx', 'edx': 'edx',
         'esi': 'esi', 'edi': 'edi', 'ebp': 'ebp', 'esp': 'esp',
         'ax': 'eax', 'bx': 'ebx', 'cx': 'ecx', 'dx': 'edx',
         'al': 'eax', 'bl': 'ebx', 'cl': 'ecx', 'dl': 'edx',
         'ah': 'eax', 'bh': 'ebx', 'ch': 'ecx', 'dh': 'edx'}


def tara(dosya, sec_adi, aday_kume, sifirla_kume, call_durdur, limit=600):
    D = open(dosya, 'rb').read()
    bol = bolumler(D)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True
    sec = next(b for b in bol if sec_adi == b['ad'])
    veri = D[sec['rp']:sec['rp'] + sec['rsz']]
    adaylar = []
    for ins in md.disasm(veri, sec['va']):
        if ins.mnemonic == 'mov':
            p = [x.strip() for x in ins.op_str.split(',')]
            if len(p) == 2 and p[1] in aday_kume:
                adaylar.append(ins.address)

    def yuruyus(eip0):
        eip, adim = eip0, 0
        evrim_R, evrim_yas = None, 99
        disp_son = None
        esp_turet = set()
        son_cmp = None
        son_yukleme = eip0
        seen = set()
        while adim < limit:
            off = rva2off(bol, eip)
            if off is None or eip in seen:
                return None
            seen.add(eip)
            try:
                ins = next(md.disasm(D[off:off + 16], eip))
            except StopIteration:
                return None
            adim += 1
            m, ops = ins.mnemonic, ins.op_str
            p = [x.strip() for x in ops.split(',')] if ops else []
            if m in ('lea', 'mov') and len(p) == 2 and p[0] in REG32:
                if p[1] == 'esp' or (m == 'lea' and 'esp' in p[1]) \
                        or p[1] in esp_turet \
                        or (m == 'lea' and any(r in p[1] for r in esp_turet)):
                    esp_turet.add(REG32[p[0]])
                else:
                    esp_turet.discard(REG32[p[0]])
            if m == 'mov' and len(p) == 2 and p[1] in sifirla_kume:
                son_yukleme = eip
            if call_durdur and m == 'call':
                return None
            if m == 'xor' and len(p) == 2:
                if p[0] == 'ebx' and p[1] != 'ebx':
                    evrim_R, evrim_yas = p[1], 0
                elif p[1] == 'ebx':
                    evrim_R, evrim_yas = None, 99
            elif evrim_R is not None:
                evrim_yas += 1
                if evrim_yas > 6:
                    evrim_R = None
            if m == 'add' and len(p) == 2 and p[0] == 'ebp' \
                    and p[1] == evrim_R:
                disp_son = eip
            if m == 'cmp' and len(p) == 2:
                son_cmp = (p[0], p[1])
            if m == 'jmp':
                if ops == 'ebp':
                    return ('jmp-ebp', son_yukleme, adim)
                try:
                    eip = int(ops, 16)
                    continue
                except ValueError:
                    return None
            if m.startswith('ret'):
                return None
            if m == 'push' and ops == 'ebp':
                off2 = rva2off(bol, eip + 1)
                if off2 is not None and D[off2] == 0xC3:
                    return ('push-ebp-ret', son_yukleme, adim)
                return None
            if m.startswith('j'):
                if disp_son is not None and son_cmp:
                    a, b = son_cmp
                    aa, ab = a in ('esi', 'edi'), b in ('esi', 'edi')
                    sa, sb = a in esp_turet, b in esp_turet
                    karar = None
                    if aa and sb:
                        karar = m in ('ja', 'jae', 'jne', 'jg', 'jge')
                    elif sa and ab:
                        karar = m in ('jb', 'jbe', 'jne', 'jl', 'jle')
                    if karar is True:
                        try:
                            eip = int(ops, 16)
                            continue
                        except ValueError:
                            return None
                eip = ins.address + ins.size
                continue
            eip = ins.address + ins.size
        return None

    sahipler = {}
    for a in adaylar:
        r = yuruyus(a)
        if r is None:
            continue
        tip, sahip, adim = r
        if sahip not in sahipler:
            sahipler[sahip] = tip
    return len(sahipler), Counter(sahipler.values())


def main():
    dosyalar = [
        ('/home/z/my-project/work/binaries/metin2-mobware-v3.dll',
         '.retard1', 2822),
        ('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll',
         '.UzA0', 2106),
    ]
    for aday_kume, ak_ad in ((TUM, 'aday=tüm'), (DW, 'aday=dw')):
        for sifir_kume, sk_ad in ((TUM, 'sıfır=tüm'), (DW, 'sıfır=dw')):
            for cd, cd_ad in ((False, 'call=geç'), (True, 'call=dur')):
                satir = []
                for dosya, sec, hedef in dosyalar:
                    n, c = tara(dosya, sec, aday_kume, sifir_kume, cd)
                    sapma = 100 * (n - hedef) / hedef
                    satir.append(f'{sec}={n} ({sapma:+.1f}%)')
                print(f'{ak_ad:9s} {sk_ad:9s} {cd_ad:9s} → ' +
                      '  '.join(satir))
    print('hedefler: .retard1=2822  .UzA0=2106')


if __name__ == '__main__':
    main()
