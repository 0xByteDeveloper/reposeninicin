#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V397-1c (v2): GERİ-DİLİMLEME — pt üretim zinciri (VM yığın makinesi çözümü).

v397t izinde (1.05M satır yazmaçlı) mesaj sahneleme talimatından (mov [edi],dx)
geriye değer kökeni izleme. VM yığın makinesi: ebp yığın göstergesi, işlenenler
[ebp]/[esp+reg] yuvalarında — yığın yazıları yaz-pencere kanalından çözülür.

  A) çevrim-dif özeti (v1'den)
  B) dilimleme: (yazmaç, değer16) → üretici talimat → girdiler → iş-listesi
     terminaller: ct-okuma · sabit · iz-dışı · derinlik
  C) zincir + kök raporu
  D) ct↔pt eşleme denetimi (gecikme yapısı)
"""
import bisect
import json
import re
import struct
from collections import Counter

import capstone

WORK = '/home/z/my-project/work'
TAG = 'v397t'
BASE = 0x10000000
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
SABLON_VA = 0x10ae1b4a
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")
CEVRIM = 33934
W0 = 135500249
SAHNELEME_EIP = 0x10b8252a

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


md32 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
REGS = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
RL = {r: i + 1 for i, r in enumerate(REGS)}
SUBREG = {'ax': 'eax', 'al': 'eax', 'ah': 'eax', 'bx': 'ebx', 'bl': 'ebx',
          'bh': 'ebx', 'cx': 'ecx', 'cl': 'ecx', 'ch': 'ecx', 'dx': 'edx',
          'dl': 'edx', 'dh': 'edx', 'si': 'esi', 'di': 'edi', 'bp': 'ebp',
          'sp': 'esp'}

pt = [ord(c) for c in MESAJ]
ct = [struct.unpack('<H', DUMP[SABLON_VA - BASE + 2 * k:
                                SABLON_VA - BASE + 2 * k + 2])[0] for k in range(126)]
ks = [ct[k] ^ pt[k] for k in range(126)]

# ---------- iz ----------
satir = []
with open(f'{WORK}/v379/{TAG}_tamiz.txt') as f:
    for ln in f:
        p = ln.split()
        satir.append([int(x, 16) for x in p[1:]] + [int(p[0])])
A = satir
N = len(A)
TRACE0 = A[0][9]
R(f'İZ: {N:,} satır · TRACE0 = #{TRACE0:,}')


def idx_of(insn_no):
    return insn_no - TRACE0


# ---------- yaz-pencere ----------
yp_raw = json.load(open(f'{WORK}/v379/{TAG}_yaz_pencere.json'))
yp = sorted([(int(n), int(a, 16), s, int(v, 16), int(e, 16)) for n, a, s, v, e in yp_raw])
yp_insn = [y[0] for y in yp]


def son_yazma(addr, size, before_insn):
    """[addr, addr+size) aralığını kapsayan son yazma (before_insn'den önce)."""
    i = bisect.bisect_left(yp_insn, before_insn)
    for j in range(i - 1, -1, -1):
        n, a, s, v, e = yp[j]
        if a <= addr and addr + size <= a + s:
            return (n, v, e)
        if before_insn - n > 400000:
            break
    return None


# ---------- ct okuma anları ----------
import numpy as np
z = np.load(f'{WORK}/v379/{TAG}_img_okuma.npz')
n_, a_, s_ = z['n'], z['a'], z['s']
mm = (a_ >= SABLON_VA) & (a_ < SABLON_VA + 252) & (n_ >= 135000000)
CT_OKUMA = {}
for nn, aa in zip(n_[mm].tolist(), a_[mm].tolist()):
    CT_OKUMA.setdefault(int(nn), int(aa))
R(f'ct-okuma (mesaj-fazı): {len(CT_OKUMA)} talimat')


def coz(eip, uzun=16):
    o = eip - BASE
    if 0 <= o < len(DUMP) - uzun:
        i = next(md32.disasm(DUMP[o:o + uzun], eip), None)
        if i:
            return i
    return None


def deger16(reg, sat):
    return A[sat][RL[reg]] & 0xFFFF


# ============================== DİLİMLEME =====================================
ZINCIR, KOKLER = [], []
ziyaret = set()


def adres_coz(ifade, sat):
    """'[esp + eax]' / '[ebp - 4]' / '[ebp + ecx*2 + 0x10]' → sayısal adres."""
    ic = ifade.strip()[1:-1].replace('dword ptr ', '').replace('word ptr ', '') \
        .replace('byte ptr ', '').strip()
    top = 0
    for parca in re.split(r'(?=[+-])', ic.replace(' ', '')):
        if not parca:
            continue
        isaret = 1
        if parca.startswith('+'):
            parca = parca[1:]
        elif parca.startswith('-'):
            isaret = -1
            parca = parca[1:]
        if '*' in parca:
            r, c = parca.split('*')
            r = SUBREG.get(r, r)
            top += isaret * (A[sat][RL[r]] & 0xFFFFFFFF) * int(c, 0)
        elif parca in REGS:
            top += isaret * (A[sat][RL[parca]] & 0xFFFFFFFF)
        elif parca in SUBREG:
            top += isaret * deger16(SUBREG[parca], sat)
        else:
            try:
                top += isaret * int(parca, 0)
            except ValueError:
                return None
    return top & 0xFFFFFFFF


def uretici(bul_reg, deger, before):
    """son geçiş: satır k'de değer göründü, satır k-1'de yok → üretici k-1.
    döndürür: k (değerin ilk görüldüğü satır)."""
    maske = deger & 0xFFFF
    lo = max(1, before - 120000)
    for k in range(before - 1, lo, -1):
        if (A[k][RL[bul_reg]] & 0xFFFF) == maske and \
           (A[k - 1][RL[bul_reg]] & 0xFFFF) != maske:
            return k
    return None


def kaynak_yazmac(text):
    """'mov [x], reg' → reg (16/32/8-bit); 'mov [x], imm' → None."""
    m = re.match(r'^mov\s+(?:dword|word|byte) ptr \[[^]]+\], (\w+)$', text)
    if m:
        return m.group(1)
    return None


def dilimle(bas_reg, bas_deger, before, etiket, maks=1200):
    kuyruk = [(bas_reg, bas_deger & 0xFFFF, before, etiket, 0)]
    say = 0
    while kuyruk and say < maks:
        reg, deger, bef, etik, der = kuyruk.pop(0)
        if (reg, deger, bef) in ziyaret:
            continue
        ziyaret.add((reg, deger, bef))
        k = uretici(reg, deger, bef)
        if k is None or k <= 1:
            KOKLER.append({'tur': 'iz-dışı', 'reg': reg, 'deger': f'0x{deger:04x}',
                           'etiket': etik, 'derinlik': der})
            continue
        kp = k - 1
        insn_no = A[kp][9]
        eip = A[kp][0]
        ins = coz(eip)
        text = f'{ins.mnemonic} {ins.op_str}' if ins else '?'
        onceki = deger16(reg, kp)
        if insn_no in CT_OKUMA:
            KOKLER.append({'tur': 'CT-OKUMA', 'reg': reg, 'deger': f'0x{deger:04x}',
                           'insn': insn_no, 'adres': hex(CT_OKUMA[insn_no]),
                           'etiket': etik, 'derinlik': der})
            continue
        ZINCIR.append({'insn': insn_no, 'eip': f'0x{eip:08x}', 'op': text,
                       'reg': reg, 'cikti': f'0x{deger:04x}',
                       'onceki': f'0x{onceki:04x}', 'etiket': etik, 'derinlik': der})
        say += 1
        mn = ins.mnemonic if ins else '?'
        ops = ins.op_str if ins else ''
        # operand ayrıştırma
        temiz = ops.replace('dword ptr ', '').replace('word ptr ', '') \
                   .replace('byte ptr ', '')
        if mn in ('xor', 'add', 'sub', 'and', 'or', 'adc', 'sbb', 'cmp', 'test') \
           and ',' in temiz:
            h, kyn = [x.strip() for x in temiz.split(',', 1)]
            kyn_r = SUBREG.get(kyn, kyn)
            if kyn in REGS or kyn in SUBREG:
                kuyruk.append((kyn_r, deger16(kyn_r, kp), kp, f'{mn}-kyn', der + 1))
            if onceki != deger and mn not in ('cmp', 'test'):
                kuyruk.append((reg, onceki, kp, f'{mn}-önce', der + 1))
        elif mn in ('not', 'neg', 'inc', 'dec', 'rol', 'ror'):
            kuyruk.append((reg, onceki, kp, f'{mn}-önce', der + 1))
            if temiz.endswith(', cl'):
                kuyruk.append(('ecx', deger16('ecx', kp), kp, 'cl', der + 1))
        elif mn in ('lea',) and ',' in temiz:
            h, kyn = [x.strip() for x in temiz.split(',', 1)]
            if kyn.startswith('['):
                # lea reg, [taban + ...] — taban yazmacının katkısı
                for rr in REGS:
                    if re.search(rf'(^|\+|-|\s){rr}(\*|\]|$|\+|-)', kyn):
                        kuyruk.append((rr, deger16(rr, kp), kp, 'lea-taban', der + 1))
                        break
        elif mn in ('mov', 'movzx', 'movsx') and ',' in temiz:
            h, kyn = [x.strip() for x in temiz.split(',', 1)]
            if kyn in REGS or kyn in SUBREG:
                kyn_r = SUBREG.get(kyn, kyn)
                kuyruk.append((kyn_r, deger16(kyn_r, kp), kp, 'mov-kyn', der + 1))
            elif kyn.startswith('['):
                adr = adres_coz(kyn, kp)
                if adr is None:
                    KOKLER.append({'tur': 'adres-çözülemedi', 'op': text,
                                   'deger': f'0x{deger:04x}', 'etiket': etik})
                    continue
                sy = son_yazma(adr, 2, insn_no)
                if sy is None:
                    KOKLER.append({'tur': 'yazma-yok', 'adres': hex(adr),
                                   'deger': f'0x{deger:04x}', 'etiket': etik,
                                   'derinlik': der})
                    continue
                wn, wv, we = sy
                wins = coz(we)
                wtext = f'{wins.mnemonic} {wins.op_str}' if wins else '?'
                ZINCIR.append({'insn': wn, 'eip': f'0x{we:08x}', 'op': wtext,
                               'reg': f'[{hex(adr)}]', 'cikti': f'0x{wv & 0xFFFF:04x}',
                               'onceki': '-', 'etiket': 'yığın-yuvası', 'derinlik': der})
                src = kaynak_yazmac(wtext)
                if src:
                    src_r = SUBREG.get(src, src)
                    kuyruk.append((src_r, wv & 0xFFFF, idx_of(wn), 'yığın-kyn', der + 1))
                else:
                    KOKLER.append({'tur': 'yığın-sabit', 'adres': hex(adr),
                                   'deger': f'0x{wv & 0xFFFF:04x}',
                                   'yazan': wtext, 'etiket': etik})
            else:
                KOKLER.append({'tur': 'sabit', 'deger': f'0x{deger:04x}',
                               'op': text, 'etiket': etik, 'derinlik': der})
        elif mn in ('xchg',):
            h, kyn = [x.strip() for x in temiz.split(',', 1)]
            kyn_r = SUBREG.get(kyn, kyn)
            if kyn in REGS or kyn in SUBREG:
                kuyruk.append((kyn_r, deger16(kyn_r, kp), kp, 'xchg', der + 1))
            kuyruk.append((reg, onceki, kp, 'xchg-önce', der + 1))
        else:
            KOKLER.append({'tur': 'diğer-op', 'op': text, 'reg': reg,
                           'deger': f'0x{deger:04x}', 'etiket': etik,
                           'derinlik': der})
    return say


# ============================== ÇALIŞTIR ======================================
# sahneleme talimatı: çevrim 1 içinde EIP == SAHNELEME_EIP (ofset ~33282)
c1 = W0 + CEVRIM
i_sah = None
for idx in range(idx_of(c1 + 33000), idx_of(c1 + CEVRIM)):
    if A[idx][0] == SAHNELEME_EIP:
        i_sah = idx
        break
R(f'SAHNELEME: iz-satır {i_sah} · insn #{A[i_sah][9]:,} · '
  f'EDX=0x{A[i_sah][RL["edx"]] & 0xFFFF:04x}')
say = dilimle('edx', A[i_sah][RL['edx']] & 0xFFFF, i_sah, 'sahneleme')
R(f'DİLİM: {say} düğüm · zincir {len(ZINCIR)} · kök {len(KOKLER)}')
R('KÖK DAĞILIMI: ' + str(dict(Counter(k['tur'] for k in KOKLER).most_common())))
R('CT KÖKLERİ:')
for k in KOKLER:
    if k['tur'] == 'CT-OKUMA':
        R(f'   {k}')
R('DİĞER KÖKLER (ilk 20):')
for k in [x for x in KOKLER if x['tur'] != 'CT-OKUMA'][:20]:
    R(f'   {k}')
R('ZİNCİR (derinlik sırasıyla ilk 40):')
for zz in ZINCIR[:40]:
    R(f'   d{zz['derinlik']:02d} #{zz['insn']:,} {zz['eip']} '
      f'{zz['op'][:40]:40s} {zz['reg']}={zz['cikti']} ← {zz['onceki']} [{zz['etiket']}]')

SONUC['zincir'] = ZINCIR
SONUC['kokler'] = KOKLER
SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v397_geri_dilim.json', 'w'),
          ensure_ascii=False, indent=1)
R('→ work/v380/v397_geri_dilim.json')
