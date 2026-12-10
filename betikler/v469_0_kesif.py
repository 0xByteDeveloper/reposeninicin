#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V469-0: DEVİRT TOHUM KEŞFİ — Y158 statik site envanterinin yeniden türetilmesi.

Hedef: MOB .retard1 → 2.822 site (1.373 push-ebp-ret + 816 jmp-ebp +
633 uzak-zincir); SING .UzA0(unpacked) → 2.106 site (uzak-zincir 316).
Yöntem (Y158): doğrusal süpürme (skipdata) → tüm [esi/edi] yükleme
adayları → her adaydan hizalı yürüyüş → kuyruğa ulaşanlar = site.

Yürüyüş kuralları (Y158):
  - koşulsuz jmp TAKİP; jcc DÜŞÜŞ (fall-through)
  - xor R,ebx (anahtar-karışımı) ATLA
  - xor ebx,R + add ebp,R = dispatch SONU
  - pencere: dispatch sonundan sonraki 40 talimat içinde kuyruk:
    jmp ebp → 'jmp-ebp'; push ebp;ret → 'push-ebp-ret';
    yoksa → 'uzak-zincir'
"""
import struct
import sys
import time
from collections import Counter

from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from capstone.x86_const import X86_OP_MEM, X86_REG_ESI, X86_REG_EDI

BIN = '/home/z/my-project/work/binaries'


def bolumler(D):
    pe = struct.unpack_from('<I', D, 0x3c)[0]
    nsec = struct.unpack_from('<H', D, pe + 6)[0]
    opt = struct.unpack_from('<H', D, pe + 20)[0]
    out = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        isim = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
        vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
        out.append({'ad': isim, 'vsz': vsz, 'va': va, 'rsz': rsz, 'rp': rp})
    return out


def rva2off(bol, rva):
    for b in bol:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz']):
            if rva - b['va'] < b['rsz']:
                return b['rp'] + (rva - b['va'])
    return None


def tara(D, bol, sec_adi, sinir_adim=400, kuyruk_pencere=40):
    """Y158 süpürme+yürüyüş; dönüş: (siteler, aday_sayısı, istatistik)."""
    sec = next(b for b in bol if b['ad'] == sec_adi)
    taban = sec['va']
    veri = D[sec['rp']:sec['rp'] + sec['rsz']]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True

    # --- 1) süpürme: [esi/edi] yükleme adayları ---
    adaylar = []
    for ins in md.disasm(veri, taban):
        if ins.mnemonic != 'mov':
            continue
        # 'mov reg, [esi]' / 'mov reg, [edi]' (+disp formları)
        parca = ins.op_str.split(', ')
        if len(parca) != 2:
            continue
        src = parca[1]
        if src in ('dword ptr [esi]', 'dword ptr [edi]') or \
           (src.startswith('dword ptr [esi') or src.startswith('dword ptr [edi')):
            adaylar.append(ins.address)
    print(f'  süpürme: {len(adaylar):,} [esi/edi] yükleme adayı')

    # --- 2) hizalı yürüyüş her adaydan ---
    siteler = []
    sinif = Counter()
    hata = Counter()
    cozumlenemeyen = 0
    for eip0 in adaylar:
        sinif_bul, adim, eip = None, 0, eip0
        gorulen = set()
        while adim < sinir_adim:
            if eip in gorulen:
                hata['dongu'] += 1
                break
            gorulen.add(eip)
            off = rva2off(bol, eip)
            if off is None:
                hata['bolum-disi'] += 1
                break
            try:
                ins = next(md.disasm(D[off:off + 16], eip))
            except StopIteration:
                hata['cozulmedi'] += 1
                break
            adim += 1
            m, ops = ins.mnemonic, ins.op_str
            if m == 'jmp':
                if ops == 'ebp':
                    sinif_bul = 'jmp-ebp'
                    break
                # koşulsuz jmp — TAKİP
                try:
                    eip = int(ops, 16)
                except ValueError:
                    hata['jmp-islenen'] += 1
                    break
                continue
            if m in ('ret', 'retd') or m.startswith('ret'):
                # push ebp;ret deseni bir sonraki adımda yakalanır;
                # çıplak ret = yürüyüş sonu (başarısız)
                hata['ret'] += 1
                break
            if m == 'push' and ops == 'ebp':
                # push ebp sonrası ret gelmeli → push-ebp-ret kuyruğu
                off2 = rva2off(bol, eip + 1)
                if off2 is not None and D[off2] == 0xC3:
                    sinif_bul = 'push-ebp-ret'
                    break
                hata['push-ebp-ret-degil'] += 1
                break
            if m.startswith('j'):      # jcc — DÜŞÜŞ (fall-through)
                continue
            eip = ins.address + ins.size
        if sinif_bul:
            sinif[sinif_bul] += 1
            siteler.append((eip0, sinif_bul))
        else:
            cozumlenemeyen += 1
    return siteler, len(adaylar), sinif, cozumlenemeyen, hata


def main():
    t0 = time.time()
    hedefler = [
        ('metin2-mobware-v3.dll', '.retard1', 2822,
         {'push-ebp-ret': 1373, 'jmp-ebp': 816, 'uzak-zincir': 633}),
        ('Singularity_final.UNPACKED.dll', '.UzA0', 2106,
         {'uzak-zincir': 316}),
    ]
    for dosya, sec, hedef_top, hedef_sinif in hedefler:
        D = open(f'{BIN}/{dosya}', 'rb').read()
        bol = bolumler(D)
        print(f'\n=== {dosya} · {sec} (hedef {hedef_top}) ===')
        siteler, n_aday, sinif, coz, hata = tara(D, bol, sec)
        print(f'  SONUÇ: {len(siteler):,} site (hedef {hedef_top}, '
              f'sapma %{100*(len(siteler)-hedef_top)/hedef_top:+.1f})')
        print(f'  sınıflar: {dict(sinif)}  hedef: {hedef_sinif}')
        print(f'  çözülemeyen aday: {coz:,}/{n_aday:,}  hatalar: {dict(hata)}')
    print(f'\nsüre: {time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
