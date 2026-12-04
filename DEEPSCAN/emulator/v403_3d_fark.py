#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V403-3d: ÇEVRE-TESTİ FARK ANALİZİ — v403a (baz) vs v403b (içerik) vs
v403c (uzunluk). Karşılaştırma: keylog (EBX evrimi), REGRING (talimat izi),
olay (fail zamanı) → fark NEREDE başlıyor, ANAHTAR ne kadar kayıyor?"""
import json
import sys

WORK = '/home/z/my-project/work/v378'

def yukle(tag):
    try:
        kl = json.load(open(f'{WORK}/{tag}_keylog.json'))
    except FileNotFoundError:
        kl = None
    try:
        rr = json.load(open(f'{WORK}/{tag}_regring.json'))
    except FileNotFoundError:
        rr = None
    try:
        oz = json.load(open(f'{WORK}/{tag}_ozet.json'))
    except FileNotFoundError:
        oz = None
    return kl, rr, oz

def karsilastir(tag1, tag2):
    kl1, rr1, _ = yukle(tag1)
    kl2, rr2, _ = yukle(tag2)
    if kl1 is None or kl2 is None:
        print(f"{tag1} vs {tag2}: keylog eksik")
        return
    print(f"\n{'='*70}\n=== {tag1} (baz) vs {tag2} ===")
    print(f"keylog: {len(kl1)} vs {len(kl2)} kayıt")

    # 1) İLK FARK noktası (keylog)
    n = min(len(kl1), len(kl2))
    ilk_fark = None
    for i in range(n):
        if kl1[i] != kl2[i]:
            ilk_fark = i
            break
    if ilk_fark is None and len(kl1) == len(kl2):
        print("KEYLOG BİREBİR AYNI — deterministik null-sonuç (fark YOK)")
    else:
        print(f"İLK FARK keylog kaydı #{ilk_fark}:")
        for j in range(max(0, ilk_fark - 2), min(n, ilk_fark + 4)):
            print(f"  {tag1}: #{kl1[j][0]:,} EBX←0x{kl1[j][2]:08x} yazar 0x{kl1[j][1]:08x} ESI=0x{kl1[j][3]:08x}")
            print(f"  {tag2}: #{kl2[j][0]:,} EBX←0x{kl2[j][2]:08x} yazar 0x{kl2[j][1]:08x} ESI=0x{kl2[j][3]:08x}")
        # 2) verdict anahtarları
        v1 = [k for k in kl1 if 128_066_600 <= k[0] <= 128_066_720]
        v2 = [k for k in kl2 if 128_066_600 <= k[0] <= 128_066_720]
        print(f"  doğum penceresi: {tag1} {[hex(k[2]) for k in v1[-3:]]} vs "
              f"{tag2} {[hex(k[2]) for k in v2[-3:]]}")
        if v1 and v2:
            print(f"  ★ Δzehir = 0x{(v1[-1][2] ^ v2[-1][2]) & 0xFFFFFFFF:08x}")

    # 3) REGRING ilk fark
    if rr1 and rr2:
        m = min(len(rr1), len(rr2))
        rf = None
        for i in range(m):
            if rr1[i][0] != rr2[i][0] or rr1[i][1] != rr2[i][1] or rr1[i][3] != rr2[i][3]:
                rf = i
                break
        if rf is None:
            print("REGRING BİREBİR AYNI")
        else:
            n1, n2 = rr1[rf], rr2[rf]
            print(f"REGRING İLK FARK kayıt #{rf} (insn {n1[0]:,} vs {n2[0]:,}):")
            print(f"  {tag1}: {n1[1]} {n1[2]}  regs={[hex(x) for x in n1[3][:4]]}")
            print(f"  {tag2}: {n2[1]} {n2[2]}  regs={[hex(x) for x in n2[3][:4]]}")
            # fark öncesi 2 kayıt
            for j in range(max(0, rf - 2), rf):
                print(f"  ortak #{rr1[j][0]:,} {rr1[j][1]} {rr1[j][2]}")

    # 4) olay/fail zamanı
    for t in (tag1, tag2):
        try:
            with open(f'{WORK}/{t}_olay_ring.txt') as f:
                ilk = f.readline()
                print(f"  {t}: {ilk.strip()[:100]}")
        except FileNotFoundError:
            pass

if __name__ == '__main__':
    karsilastir('v403a', sys.argv[1] if len(sys.argv) > 1 else 'v403b')
