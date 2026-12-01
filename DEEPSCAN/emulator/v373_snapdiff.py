#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V373 — snapshot diff: baseline vs flip. Sapma anı + değişen slotlar."""
import json, sys, struct

D = '/home/z/my-project/work/v373'

def snap_yukle(tag):
    idx = json.load(open(f'{D}/{tag}_snap_idx.json'))
    data = open(f'{D}/{tag}_snap.bin', 'rb').read()
    out = {}
    for n, off, ln in idx:
        out[n] = data[off:off + ln]
    return out

def diff(base_tag, flip_tag):
    a = snap_yukle(base_tag)
    b = snap_yukle(flip_tag)
    ortak = sorted(set(a) & set(b))
    print(f'{base_tag}: {len(a)} snapshot, {flip_tag}: {len(b)} snapshot, ortak: {len(ortak)}')
    if not ortak:
        return
    print(f'ortak milestone: {ortak[0]:,} .. {ortak[-1]:,}')
    ilk_sapma = None
    for n in ortak:
        farkli_dword = []
        for off in range(0, min(len(a[n]), len(b[n])) - 3, 4):
            va, vb = a[n][off:off+4], b[n][off:off+4]
            if va != vb:
                farkli_dword.append((0x2f6000 + off, va, vb))
        if farkli_dword:
            if ilk_sapma is None:
                ilk_sapma = n
                print(f'\n### İLK SAPMA: milestone #{n:,} — {len(farkli_dword)} farklı dword')
                for addr, va, vb in farkli_dword[:24]:
                    print(f'  0x{addr:08x}: base=0x{struct.unpack("<I", va)[0]:08x} flip=0x{struct.unpack("<I", vb)[0]:08x}')
            else:
                if n <= ilk_sapma + 3 * 250000:  # ilk sapmadan sonraki 3 milestone detay
                    print(f'  milestone #{n:,}: {len(farkli_dword)} farklı dword')
    if ilk_sapma is None:
        print('HİÇBİR snapshot farklı değil — akış olaydan önce hizalı!')
    else:
        print(f'\nilk sapma insn: #{ilk_sapma:,}')
    # SON ortak milestone'daki tüm farklılıklar (hesaplanan hash zinciri adayları)
    son = ortak[-1]
    farkli = []
    for off in range(0, min(len(a[son]), len(b[son])) - 3, 4):
        if a[son][off:off+4] != b[son][off:off+4]:
            farkli.append((0x2f6000 + off,
                           struct.unpack('<I', a[son][off:off+4])[0],
                           struct.unpack('<I', b[son][off:off+4])[0]))
    print(f'\n### SON ORTAK MILESTONE #{son:,}: {len(farkli)} farklı dword (hesaplanan zincir)')
    for addr, va, vb in farkli[:40]:
        print(f'  0x{addr:08x}: base=0x{va:08x} flip=0x{vb:08x}  (fark: 0x{va ^ vb:08x})')

if __name__ == '__main__':
    diff(sys.argv[1], sys.argv[2])
