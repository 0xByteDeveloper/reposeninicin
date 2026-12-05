#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V405-2 (Görev 2): SING ÜÇLÜ-ÇÖZÜCÜ HARİTASI — chunk-tabanlı v2.

Önceki bulgu (v1): siteler konvansiyonel fonksiyon DEĞİL — VM chunk'ları;
MOB fn1 girişi '55 [junk] 8b ec' örtülü prologue + '8d a4 24 xx' çerçeve-talebi.
Bu dalga: 6 sitenin hepsinde (3 MOB + 3 SING)
  1) SEED chunk'ının tam disasm'i (gerçek+junk ayrımlı)
  2) geriye '8d a4 24' (lea esp,[esp-imm32]) çerçeve-marker taraması → GİRİŞ chunk'ı
  3) anlamsal imza: SEED→mov cl,dl→rol→lea esi→add al,dl→xor [edi+esi]→jmp yardımcı
  4) çerçeve boyutları karşılaştırması (MOB-1: -0x104=260 = GMFNW nSize)
  5) SING fn1-eşdeğeri argüman sözleşmesi: '8b f8' (mov edi,eax) = EAX-arg
  6) IAT çözümü: SING LoadLibraryA slot 0x105050b8 — chunk'larda dolaylı çağrı avı
"""
import json
import re
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

BIN = '/home/z/my-project/work/binaries'
BASE = 0x10000000
md = Cs(CS_ARCH_X86, CS_MODE_32)

MOB = open(f'{BIN}/metin2-mobware-v3.dll', 'rb').read()
SING = open(f'{BIN}/Singularity_final.dll', 'rb').read()


def oku(dosya, va, n):
    if dosya == 'mob':
        off = 0x400 + (va - 0x10550000)
        return MOB[off:off + n] if 0x400 <= off < 0x6b0800 else None
    if va >= 0x10506000:
        off = 0xc00 + (va - 0x10506000)
        return SING[off:off + n] if 0xc00 <= off < 0x6f0e00 else None
    off = 0x400 + (va - 0x10505000)
    return SING[off:off + n] if 0x400 <= off < 0xc00 else None


def iat_harita(yol):
    p = pefile.PE(yol, fast_load=True)
    p.parse_data_directories(directories=[pefile.DIRECTARY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']]
                             if False else [pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
    m = {}
    for e in p.DIRECTORY_ENTRY_IMPORT:
        for i in e.imports:
            if i.address:
                m[i.address] = f"{e.dll.decode()}!{(i.name or b'ord?').decode()}"
    return m


IAT_MOB = iat_harita(f'{BIN}/metin2-mobware-v3.dll')
IAT_SING = iat_harita(f'{BIN}/Singularity_final.dll')

JUNK = {'stc', 'clc', 'cmc', 'cld', 'std', 'nop', 'das', 'aaas', 'in', 'out', 'wait',
        'sahf', 'lahf', 'int3', 'lock', 'rep', 'repne', 'aam', 'aad', 'xlat'}


def disasm(dosya, va, n):
    buf = oku(dosya, va, n)
    if buf is None:
        return []
    return [(i.address, i.mnemonic, i.op_str, i.bytes) for i in md.disasm(buf, va)]


def gercek(ins):
    """junk-ayrımlı gerçek talimat mı? (eflags/önek-only ve anlam-taşımayanlar dışarı)"""
    m, o = ins[1], ins[2]
    if m in JUNK:
        return False
    if m in ('bts', 'btc', 'btr', 'bt') and ('si' in o.split(',')[0] or o.startswith('si')):
        return False  # si-üzerinde bit-test = klasik junk
    if m in ('rcl', 'rcr') and o.startswith('cl'):
        return False
    return True


SITELER = [
    ('MOB-1 (fn1)',   'mob',  0x106c4840),
    ('MOB-2',         'mob',  0x107180d9),
    ('MOB-3',         'mob',  0x10b7fe35),
    ('SING-1',        'sing', 0x1058ed7e),
    ('SING-2',        'sing', 0x10b459c4),
    ('SING-3',        'sing', 0x10b920ea),
]

import struct


def bayt_tara(dosya, va, pat, n=0x200):
    """va'dan geriye n baytta pat (bytes) ara → [(va, uzaklık)]"""
    buf = oku(dosya, va - n, n + len(pat))
    out = []
    for i in range(len(buf) - len(pat) + 1):
        if buf[i:i + len(pat)] == pat:
            out.append((va - n + i, va - (va - n + i)))
    return out


SONUC = {}
print("=" * 78)
for (ad, dosya, site) in SITELER:
    print(f"\n### {ad} — SEED 0x{site:08x}")
    # 0) HİZALI ileri-disasm: SEED'den itibaren (bilinen iyi sınır)
    print("  --- SEED'den İLERİ (hizalı, 0x60) ---")
    insler = disasm(dosya, site, 0x60)
    imza = []
    yardimci = None
    for ins in insler[:20]:
        a, m, o, b = ins
        print(f"    0x{a:08x}: {m:7s} {o}")
        imza.append((a, m, o))
        if m == 'jmp' and o.startswith('0x'):
            yardimci = int(o, 16)
    # 1) bayt-pattern taramaları (desync'siz):
    print("  --- bayt-pattern (geriye 0x200) ---")
    for pat_ad, pat in (
            ('8d a4 24 (lea esp,[esp±imm32])', b'\x8d\xa4\x24'),
            ('81 ec 04 01 (sub esp,0x104)', b'\x81\xec\x04\x01'),
            ('8b f8 (mov edi,eax)', b'\x8b\xf8'),
            ('8d 85 (lea eax,[ebp-imm32])', b'\x8d\x85'),
            ('55 (push ebp)', b'\x55')):
        hits = bayt_tara(dosya, site, pat)
        if hits and pat_ad.startswith(('8d a4', '81 ec')):
            for (hva, uz) in hits:
                imm = struct.unpack('<i', oku(dosya, hva + 3, 4) or b'\0\0\0\0')[0] \
                    if pat == b'\x8d\xa4\x24' else 0x104
                print(f"    {pat_ad} @ 0x{hva:08x} (site-{uz:#x}) → çerçeve {abs(imm)} bayt")
        elif hits:
            print(f"    {pat_ad}: {len(hits)} yerde — en yakın 0x{hits[0][0]:08x} (site-{hits[0][1]:#x})")
    # 2) yardımcı chunk'ı çözümle (SEED-chunk'un jmp hedefi)
    if yardimci:
        print(f"  --- YARDIMCI chunk 0x{yardimci:08x} (döngünün devamı) ---")
        for ins in disasm(dosya, yardimci, 0x50)[:16]:
            a, m, o, b = ins
            print(f"    0x{a:08x}: {m:7s} {o}")
    SONUC[ad] = dict(site=hex(site), imza=[(hex(a), m, o) for (a, m, o) in imza],
                     yardimci=hex(yardimci) if yardimci else None)

print("\n" + "=" * 78)
print("### SEED-CHUNK İMZASI (hizalı, ilk 10 gerçek talimat)")
for (ad, v) in SONUC.items():
    dizi = ' → '.join(f"{m} {o}" for (_, m, o) in v['imza'][:10])
    print(f"  {ad:14s}: {dizi}")

print("\n### İKİLİ ÖZDEŞLİK (hizalı imza, normalize)")
def norm(imza):
    out = []
    for (_, m, o) in imza[:10]:
        o2 = re.sub(r'0x[0-9a-f]+', '#', o)
        out.append(f"{m} {o2}")
    return out

anas = list(SONUC.keys())
for i in range(len(anas)):
    for j in range(i + 1, len(anas)):
        a, b = norm(SONUC[anas[i]]['imza']), norm(SONUC[anas[j]]['imza'])
        n = min(len(a), len(b))
        if n == 0:
            continue
        ortak = sum(1 for k in range(n) if a[k] == b[k])
        print(f"  {anas[i]:14s} vs {anas[j]:14s}: {ortak}/{n} (%{100*ortak/n:.0f})")

json.dump(dict(siteler=SONUC, iat_sing_lla=hex(0x105050b8)),
          open('/home/z/my-project/work/v380/v405_sing_cozucu.json', 'w'), indent=1)
print("\nyazildi: work/v380/v405_sing_cozucu.json")
