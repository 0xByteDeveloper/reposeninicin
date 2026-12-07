#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V427-4a: SING PROLOG STATİK SEMANTİK — handler başına tam çözümleme.
Y366 haritasındaki 21 pozisyondan sabit prolog (poz 0-4) + poz 5'i
UNPACKED imajdan tam çöz (capstone) ve her talimatı sınıfla:
  - CANLI: fetch (movzx edx/eax,[ebp]) · EBP ilerletme (lea/add ebp,1) ·
    deşifre (xor dl,bl) · veri akışı (mov eax/ecx,[esi] · add/lea esi,4)
  - ÖLÜ: yazmaç gürültüsü (sp/bp/flag oyunları — sonucu kullanan yok)
Ek: kaydırma sayısı maskeleme (x86 &0x1f) ile ölü talimatların gerçek
etkisi · handler bitiş deseni (dispatch'e dönüş).
Çıktı: v427_4a_prolog_statik.json
"""
import json
import struct
import time

import capstone

W = '/home/z/my-project/work/v393'
D = open(f'{W}/../binaries/Singularity_final.UNPACKED.dll', 'rb').read()
t0 = time.time()

# bölüm haritası
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def va2off(adres):
    img = adres - 0x10000000
    for va, vsz, rsz, rp in BOL:
        if va <= img < va + max(vsz, rsz):
            d = img - va
            return rp + d if d < rsz else None
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
md.detail = False

HANDLERLER = {
    0: 0x1077bdab, 1: 0x10758a52, 2: 0x10519296, 3: 0x105c7477,
    4: 0x10566b43, 5: 0x1063fc4a,
}


def coz(eip, n=16):
    off = va2off(eip)
    if off is None:
        return None
    kod = D[off:off + 64]
    return [(i.address, i.mnemonic, i.op_str) for i in md.disasm(kod, eip)][:n]


SONUC = {}
for poz, eip in HANDLERLER.items():
    insnler = coz(eip)
    if insnler is None:
        print(f'poz{poz}: {hex(eip)} ÇÖZÜLEMEDİ')
        continue
    satirlar = []
    for adr, mn, ops in insnler:
        tam = f'{mn} {ops}'.strip()
        # sınıflama
        if 'edx, byte ptr [ebp]' in tam or 'eax, byte ptr [ebp]' in tam:
            cls = 'CANLI-FETCH'
        elif mn in ('lea',) and 'ebp + 1' in ops:
            cls = 'CANLI-EBP++'
        elif mn == 'add' and ops.startswith('ebp, 1'):
            cls = 'CANLI-EBP++'
        elif mn == 'add' and ops.startswith('ebp,'):
            cls = 'CANLI-EBP+=const'
        elif 'dl, bl' in tam or ('dl' in ops.split(', ') and mn == 'xor'):
            cls = 'CANLI-DEŞİFRE (dl ^= bl)'
        elif mn == 'mov' and ('[esi]' in ops and ('eax' in ops or 'ecx' in ops)):
            cls = 'CANLI-VERİ-OKU [esi]'
        elif mn in ('add', 'lea') and ops.startswith('esi'):
            cls = 'CANLI-ESI+=4'
        elif mn in ('ret', 'jmp') or (mn == 'jmp' and '0x1053b' in ops):
            cls = 'DÖNGÜ/DİSPATCH-DÖNÜŞ'
        else:
            # kaydırma maskeleme notu
            not_ = ''
            for par in ops.split(', '):
                if par.startswith('0x') and int(par, 16) > 0x1f and mn in (
                        'shr', 'shl', 'sar', 'sal', 'ror', 'rol', 'rcr', 'rcl'):
                    not_ = f' (sayı {int(par,16):#x} & 0x1f = {int(par,16) & 0x1f})'
            cls = 'ÖLÜ-gürültü' + not_
        satirlar.append({'adres': hex(adr), 'talimat': tam, 'sinif': cls})
        if len(satirlar) >= 12:
            break
    SONUC[f'poz{poz}'] = {'eip': hex(eip), 'talimatlar': satirlar}
    print(f'\npoz{poz} @ {hex(eip)}:')
    for s in satirlar[:10]:
        print(f"  {s['adres']}: {s['talimat']:42s} [{s['sinif']}]")

json.dump(SONUC, open(f'{W}/v427_4a_prolog_statik.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"\n→ v427_4a_prolog_statik.json ({time.time()-t0:.0f} sn)")
