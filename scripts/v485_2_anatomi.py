#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V485 · ham-havuz anatomisi: sayfa 0x10181664 + 0x101817b8 + 0x1017ef64 tam döküm.
Dikkat: kullanıcı stringleri, offs işaretleri, ham-00'lar, CYCLE-literal koşuları."""
import json

CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))
S = {'-':0x75,'D':0x25,'E':0x24,'K':0x2d,'M':0x09,'N':0x26,'O':0x4e,'P':0x41,
     'S':0x30,'T':0x22,'a':0x10,'b':0x13,'d':0x23,'e':0x07,'l':0x20,'m':0x3f,
     'n':0x19,'o':0x37,'s':0x03,'t':0x33}
Sr = {v: k for k, v in S.items()}

for hedef in (0x10181664, 0x101817b8, 0x1017ef64, 0x1017f3e4):
    s = next(x for x in sf['sayfalar'] if x['va'] == hedef)
    pool = bytes.fromhex(s['pool'])
    offs = s['offs']
    kullanici_rels = {}
    for k in kull:
        rel = k['va'] - s['pool_va']
        if 0 <= rel < len(pool): kullanici_rels[rel] = k['uzunluk']
    print(f"\n=== sayfa {hex(hedef)} xx={s['xx']:02x} pool={len(pool)}B offs={offs} ===")
    for i in range(0, len(pool), 16):
        satir = pool[i:i+16]
        isaret = []
        for j, bayt in enumerate(satir):
            pos = i + j
            etiket = ''
            if pos in offs: etiket += '<OFF'
            if pos in kullanici_rels: etiket += '<USR%d' % kullanici_rels[pos]
            if bayt == 0: etiket += '·00'
            isaret.append(f"{bayt:02x}{etiket}")
        print(f"  +{i:3d}: {' '.join(isaret)}")
    # CYCLE-literal koşuları (8+ bayt) ve 00-koşuları
    runs = []
    k = 0
    while k < len(pool):
        if pool[k] == 0:
            r = k
            while r < len(pool) and pool[r] == 0: r += 1
            if r-k >= 1: runs.append(('00', k, r-k))
            k = r
        else:
            # CYCLE hizalı mı? (herhangi bir fazla)
            for f in range(8):
                n = 0
                while k+n < len(pool) and n < 8 and pool[k+n] == CYCLE[(k+n+f)%8]:
                    n += 1
                if n >= 4:
                    runs.append((f'CYCf{f}', k, n)); k += n; break
            else:
                k += 1
    print("  koşular:", runs[:20])
