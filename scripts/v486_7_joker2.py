#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 7 — .rdata HWID tablosu joker-kısıt araması (pattern regex + eşitlik kısıtları).
Bilinen F: e01 a06 m2b N14 :22 ' '26 %35 s11 D33 r32 i16 v1d g3e n3b c17 (3/./1 deneme)
Aranan kalıplar (bilinmeyen='.'):
  DriveSerial   : 33 32 16 1d 01 . 01 32 16 06 .        → S,l
  MachineGUID   : . 06 17 . 16 3b 01 . . . 33           → M,h,G,U,I
  MACAddress    : . . . 06 . . 32 01 11 11  (A@[1]==[3], d@[4]==[5])  → M,A,C,d
  ProcessorID   : . 32 . 17 01 11 11 . 32 . 33 (o@[2]==[7])  → P,o,I
  PCName        : . . 14 06 2b 01                        → P,C çifti (frekans)
  Machine GUID: %s : . 06 17 . 16 3b 01 26 . . . 33 22 26 35 11
  Drive Serial: %s : 33 32 16 1d 01 26 . 01 32 16 06 . 22 26 35 11 → S,l
  Drive Name: %s / DriveName: ...
  hwid_data.json: . . 16 . _ . 06 . 06 0d . . . .
"""
import json, re
from collections import Counter

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
pva = [s['pool_va'] for s in sf['sayfalar']]

F = {0x01:'e', 0x06:'a', 0x2b:'m', 0x14:'N', 0x22:':', 0x26:' ', 0x35:'%',
     0x11:'s', 0x33:'D', 0x32:'r', 0x16:'i', 0x1d:'v', 0x3e:'g', 0x3b:'n', 0x17:'c',
     0x13:'3', 0x0d:'.', 0x10:'1'}
Fr = {c: b for b, c in F.items()}
def coz(hav):
    return ''.join(F.get(b, '·') for b in hav)

def ara(kalip_hex, kisitlar=None, etiket=''):
    """kalip: 'aa bb .' biçiminde; kisitlar: [(i,j),...] — pozisyon i ve j eşit bayt olmalı"""
    parca = kalip_hex.replace(' ', '').split('.')
    rx = b''
    for i, p in enumerate(parca):
        if p == '':
            rx += b'.'
        else:
            rx += re.escape(bytes.fromhex(p))
    rxc = re.compile(rx, re.S)
    out = []
    for hi, hav in enumerate(havuzlar):
        for m in rxc.finditer(hav):
            s = m.start()
            seq = hav[s:s+m.end()-s]
            ok = True
            for (i, j) in (kisitlar or []):
                if seq[i] != seq[j]:
                    ok = False; break
            if ok:
                out.append((hi, s, seq))
    if out:
        print(f"[{etiket}] {len(out)} eşleşme:")
        for hi, s, seq in out[:5]:
            print(f"    {hex(pva[hi]+s)}: {seq.hex(' ')} → {coz(seq)!r}")
    return out

print("=== JOKER-KISIT ARAMALARI ===")
# DriveSerial: "Drive" + "erial" — 33 32 16 1d 01 . 01 32 16 06 .
h = ara('33 32 16 1d 01 . 01 32 16 06 .', None, 'DriveSerial (S,l)')
if h:
    for hi, s, seq in h[:3]:
        print(f"    → F(S)={seq[5]:02x} F(l)={seq[10]:02x}")

# MachineGUID: . 06 17 . 16 3b 01 . . . 33
h2 = ara('. 06 17 . 16 3b 01 . . . 33', None, 'MachineGUID (M,h,G,U,I)')
# MACAddress: . . . 06 . . 32 01 11 11 — A@[1]==[3]? hayır: MACAddress: M0 A1 C2 A3 d4 d5 r6 e7 s8 s9
#    yani cipher: ?0 ?1 ?2 ?1(=A tekrar!) ... dur: A pozisyon 1 VE 3 — cipher[1]==cipher[3]; d: cipher[4]==cipher[5]
h3 = ara('. . . . . . 32 01 11 11', [(1, 3), (4, 5)], 'MACAddress (M,A,C,d)')
if h3:
    for hi, s, seq in h3[:3]:
        print(f"    → M={seq[0]:02x} A={seq[1]:02x} C={seq[2]:02x} d={seq[4]:02x}")

# ProcessorID: P0 r1 o2 c3 e4 s5 s6 o7 r8 I9 D10 → . 32 . 17 01 11 11 . 32 . 33 ; o@[2]==[7]
h4 = ara('. 32 . 17 01 11 11 . 32 . 33', [(2, 7)], 'ProcessorID (P,o,I)')
if h4:
    for hi, s, seq in h4[:3]:
        print(f"    → P={seq[0]:02x} o={seq[2]:02x} I={seq[9]:02x}")

# PCName: . . 14 06 2b 01 — çift frekansı
h5 = ara('. . 14 06 2b 01', None, 'PCName adayları (P,C)')
if h5:
    ciftler = Counter()
    for hi, s, seq in h5:
        ciftler[seq[:2]] += 1
    print("    ön-çift dağılımı:", {(a.hex()): n for (a,), n in []} if False else
          {bytes([b1, b2]).hex(): n for (b1, b2), n in ciftler.items()})

# Machine GUID: %s
ara('. 06 17 . 16 3b 01 26 . . . 33 22 26 35 11', None, 'Machine GUID: %s')
# Drive Serial: %s → S,l yeni
h6 = ara('33 32 16 1d 01 26 . 01 32 16 06 . 22 26 35 11', None, 'Drive Serial: %s')
if h6:
    for hi, s, seq in h6[:3]:
        print(f"    → F(S)={seq[6]:02x} F(l)={seq[11]:02x}")
# hwid_data.json: . . 16 . 5f . 06 . 06 0d . . . . ('_'=0x5f sabit ASCII!)
ara('. . 16 . 5f . 06 . 06 0d . . . .', None, 'hwid_data.json')

# "Name" ön-çiftleri genel
h7 = ara('. . . . 14 06 2b 01', None, '????Name (4-önek)')
if h7:
    pre = Counter()
    for hi, s, seq in h7:
        pre[seq[:4]] += 1
    en = pre.most_common(8)
    print("    4-önek dağılımı:")
    for k, n in en:
        print(f"      {k.hex(' ')} ×{n} → {coz(k)!r}")
