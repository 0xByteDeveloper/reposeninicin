#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V486 · 6 — .rdata HWID alan-tablosu crib'leriyle joker araması.
Kilitli F (temiz): e01 a06 m2b N14 :22 ' '26 %35 s11 D33 r32 i16 v1d g3e n3b c17 (+3/./1 deneme)
Yöntem: her crib'in bilinen-bayt kısıtlarını havuzlarda ara; bilinmeyen pozisyonlardan
tekrar-yapısı (A×2, d×2...) doğrulamayla yeni çiftleri çıkar."""
import json, re
from collections import Counter

DL = '/home/z/my-project/download'
data = open(f'{DL}/Singularity.vmp.UNPACKED.dll', 'rb').read()
sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
havuzlar = [bytes.fromhex(s['pool']) for s in sf['sayfalar']]
havuz_meta = [(s['pool_va'], len(bytes.fromhex(s['pool']))) for s in sf['sayfalar']]

F = {0x01:'e', 0x06:'a', 0x2b:'m', 0x14:'N', 0x22:':', 0x26:' ', 0x35:'%',
     0x11:'s', 0x33:'D', 0x32:'r', 0x16:'i', 0x1d:'v', 0x3e:'g', 0x3b:'n', 0x17:'c'}
Fr = {c: b for b, c in F.items()}

def sifrele(kelime):
    """kelime → şifre-bayt listesi; bilinmeyenler None; F ile çelişkiliyse None döndür"""
    out = []
    for ch in kelime:
        if ch in Fr:
            out.append(Fr[ch])
        else:
            out.append(None)
    return out

def joker_ara(kelime, min_bilinen=4):
    pat = sifrele(kelime)
    bilinen_poz = [i for i, b in enumerate(pat) if b is not None]
    if len(bilinen_poz) < min_bilinen:
        return []
    # regex: bilinen baytler sabit, bilinmeyenler .
    rx = b''
    for b in pat:
        rx += re.escape(bytes([b])) if b is not None else b'.'
    rx = re.compile(rx, re.S)
    # kelime-içi tekrar kısıtları: aynı harf → aynı bayt; farklı harf → farklı bayt (en azından eşitlik)
    tekrar = {}
    for i, ch in enumerate(kelime):
        tekrar.setdefault(ch, []).append(i)
    bulanan = []
    for hi, hav in enumerate(havuzlar):
        for m in rx.finditer(hav):
            konum = m.start()
            seq = hav[konum:konum+len(kelime)]
            ok = True
            for ch, pozlar in tekrar.items():
                degerler = [seq[p] for p in pozlar]
                if len(set(degerler)) != 1:
                    ok = False; break
            if not ok:
                continue
            # injectivite: farklı harfler farklı baytlara (yalnız bilinenlerle değil — yeni çiftlerde de)
            gorusulen = {}
            for ch, pozlar in tekrar.items():
                b = seq[pozlar[0]]
                if b in gorusulen and gorusulen[b] != ch:
                    ok = False; break
                gorusulen[b] = ch
            if not ok:
                continue
            bulanan.append((hi, konum, seq, kelime))
    return bulanan

CRIBLER = ['MachineGUID', 'hwid_data.json', 'DriveSerial', 'MACAddress', 'ProcessorID',
           'DriveName', 'PCName', 'Machine GUID: %s', 'Drive Serial: %s', 'MAC Address: %s',
           'generic', 'system', 'metin2_map_c1', 'Name: %s', 'Rank: %d', 'ntdll',
           'DESKTOP-', 'KINGSTON', 'SAMSUNG', 'SEAGATE', 'SKHYNIX', 'Veri', 'DriveName: %s']

print("=== JOKER ARAMA SONUÇLARI ===")
yeni_toplam = {}
for kel in CRIBLER:
    hits = joker_ara(kel)
    if hits:
        print(f"\n{kel!r}: {len(hits)} eşleşme")
        for hi, konum, seq, _ in hits[:4]:
            pva = havuz_meta[hi][0]
            print(f"  havuz+{konum} (VA {hex(pva+konum)}): {seq.hex(' ')}")
            # yeni çiftleri öner
            for j, ch in enumerate(kel):
                if seq[j] not in F and ch not in Fr:
                    anahtar = f'{seq[j]:02x}'
                    yeni_toplam.setdefault(anahtar, Counter())[ch] += 1
    else:
        pass

print("\n=== YENİ ÇİFT ÖNERİLERİ (oy çokluğuyla) ===")
for b, sayac in sorted(yeni_toplam.items(), key=lambda kv: -sum(kv[1].values())):
    (ch, oy), = sayac.most_common(1)[:1]
    print(f"  {b} → {ch!r} ({oy}/{sum(sayac.values())})")
    # oy birliği sağlanırsa kilitle
    if oy >= 2 and len(sayac) == 1:
        F[int(b, 16)] = ch
        Fr[ch] = int(b, 16)
        print(f"    KİLİTLendi")

print("\n=== GÜNCEL F ===")
for b in sorted(F):
    print(f"  {b:02x} → {F[b]!r}")

def coz(hav):
    return ''.join(F.get(b, '·') for b in hav)

print("\n=== SAYFA 0x1017fe38 (DriveName sayfası) — güncel F ile ===")
s = next(x for x in sf['sayfalar'] if x['va'] == 0x1017fe38)
hav = bytes.fromhex(s['pool'])
for i in range(0, 176, 16):
    print(f"  +{i:3d} {coz(hav[i:i+16])!r}")
print("\n=== SAYFA 0x10181664 ===")
s = next(x for x in sf['sayfalar'] if x['va'] == 0x10181664)
hav = bytes.fromhex(s['pool'])
for i in range(0, 128, 16):
    print(f"  +{i:3d} {coz(hav[i:i+16])!r}")
print("\n=== SAYFA 0x1017f3e4 ===")
s = next(x for x in sf['sayfalar'] if x['va'] == 0x1017f3e4)
hav = bytes.fromhex(s['pool'])
for i in range(0, 96, 16):
    print(f"  +{i:3d} {coz(hav[i:i+16])!r}")

json.dump({'F': {f'{b:02x}': c for b, c in F.items()}},
          open('/home/z/my-project/scripts/v486_F3.json', 'w'), indent=1)
print("kaydedildi: v486_F3.json")
