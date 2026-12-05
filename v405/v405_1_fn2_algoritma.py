#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V405-1 (Görev 1): fn2 İSİM-TABLOSU YÜRÜYÜŞÜNÜN ALGORİTMASI — iz-analizi.

v405b koşusu: fn2-iz (10.591 insn) + fn2-eax-edi-iz (39.294 insn) senaryolarının
TAM EIP dizisi + yazma halkası + yazmaç örnekleri (her 64 insn).

Sorular:
 1) Yürüyüşün makro-yapısı: VM iterasyonları (tekrarlayan EIP desenleri)?
 2) Sıcak chunk'lar (en çok yürütülen EIP'ler) ne yapıyor? (disasm)
 3) Durum yazmaçları: imleç/anahtar/biriktirici hangi registerlarda?
 4) Yazma profili: 0x106e4c6e bağlam-kaydı + başka ne yazılıyor?
 5) fn2-iz vs fn2-eax-edi-iz farkı: işaretçi-verili varyant neyi ekledi?
 6) Sonuç: algoritmanın adım-adım tanımı.
"""
import json
import os
import sys
from collections import Counter

OUT = '/home/z/my-project/work/v382'
W380 = '/home/z/my-project/work/v380'
MOB = open('/home/z/my-project/work/binaries/metin2-mobware-v3.dll', 'rb').read()

try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
except ImportError:
    md = None


def oku(va, n):
    off = 0x400 + (va - 0x10550000)
    return MOB[off:off + n] if 0x400 <= off < 0x6b0800 else None


def dz(va, n=0x40):
    b = oku(va, n)
    if b is None:
        return []
    return [(i.address, i.mnemonic, i.op_str) for i in md.disasm(b, va)]


def yukle(ad):
    yol = f'{OUT}/v405b_trace_{ad}.json'
    if not os.path.exists(yol):
        print(f"  YOK: {yol}")
        return None
    return json.load(open(yol))


for ad in ('fn2-iz', 'fn2-eax-edi-iz'):
    tr = yukle(ad)
    if tr is None:
        continue
    eip_dizisi = [int(a, 16) for (_n, a) in tr['eip']]
    n = len(eip_dizisi)
    yazmalar = tr['wr']
    regs = tr['regs']
    print(f"\n{'='*78}\n### {ad}: {n} eip-adımı · {len(yazmalar)} yazma · "
          f"{len(regs)} yazmaç-örneği · vip={tr['vip']}")

    # ---- 1) makro-yapısı: tekrarlanan ilk-EIP'ler (döngü başları) ----
    # EIP dizisindeki PERİYODİK deseni yakala: en sık tekrar eden 'yapı-taşı' EIP'ler
    say = Counter(eip_dizisi)
    print(f"  tekil EIP: {len(say)}")
    print(f"  en sıcak 15 EIP (adım sayısı):")
    for e, c in say.most_common(15):
        print(f"    0x{e:08x}: {c} adım")

    # ---- 2) yürüyüşün uzun-dönem yapısı: dizide blok-sınırları ----
    # Bir VM iterasyonu muhtemelen aynı EIP alt-dizisini tekrarlar;
    # ilk 400 adımı ve periyot adaylarını göster
    ilk = eip_dizisi[:60]
    print(f"  ilk 30 adım: {' '.join(hex(e)[6:] for e in ilk[:30])}")
    # öz-dizi tekrarı ara (periyot tespiti): 8'li pencere tekrarları
    from collections import defaultdict
    pen = defaultdict(list)
    P = 8
    for i in range(n - P):
        pen[tuple(eip_dizisi[i:i + P])].append(i)
    tekrar = [(k, v) for k, v in pen.items() if len(v) > 1]
    tekrar.sort(key=lambda kv: -len(kv[1]))
    print(f"  8'li tekrarlı pencereler: {len(tekrar)} adet · en sık 3:")
    for k, v in tekrar[:3]:
        print(f"    {len(v)} kez: {' '.join(hex(e)[6:] for e in k)}")

    # ---- 3) yazma profili ----
    print(f"  yazma profili (hedef bölge, ilk 0x2f6f... VM yığını dahil):")
    yaz = Counter()
    for (_ni, a, _sz, _v) in yazmalar:
        ai = int(a, 16)
        if 0x10000000 <= ai < 0x10c03000:
            yaz[('imaj', ai & ~0xFFFF)] += 1
        elif 0x2f6000 <= ai < 0x2f8000:
            yaz[('vm-yığını', ai & ~0xFF)] += 1
        elif ai < 0x3000:
            yaz[('null-sayfa', 0)] += 1
        else:
            yaz[('diğer', ai & ~0xFFFF)] += 1
    for (bolge, base), c in yaz.most_common(10):
        print(f"    {bolge} 0x{base:08x}: {c} yazma")
    # imaj-içi yazmaların tam listesi (bağlam-kaydı?)
    imaj_yaz = [(ni, a, sz, v) for (ni, a, sz, v) in yazmalar
                if 0x10000000 <= int(a, 16) < 0x10c03000]
    print(f"  imaj-içi yazma: {len(imaj_yaz)}")
    for (ni, a, sz, v) in imaj_yaz[:24]:
        print(f"    #{ni} [0x{int(a,16):08x}] = 0x{v} (sz={sz})")

    # ---- 4) yazmaç evrimi (ilk/son örnek + değişenler) ----
    if regs:
        kolon = ['insn', 'EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP']
        print(f"  yazmaç örnekleri ({len(regs)}):")
        for r in regs[:3] + regs[-3:]:
            print(f"    {dict(zip(kolon, r))}")
        # ESI evrimi (imleç hipotezi)
        esi_dizi = [int(r[5], 16) for r in regs]
        esi_artis = [esi_dizi[i+1] - esi_dizi[i] for i in range(len(esi_dizi)-1)]
        artis_say = Counter(esi_artis)
        print(f"    ESI adım-artışları: {dict(list(artis_say.most_common(6)))}")
        edi_dizi = [int(r[6], 16) for r in regs]
        edi_artis = Counter([edi_dizi[i+1] - edi_dizi[i] for i in range(len(edi_dizi)-1)])
        print(f"    EDI adım-artışları: {dict(list(edi_artis.most_common(6)))}")

    # ---- 5) sıcak chunk disasm ----
    if md is not None:
        print(f"  en sıcak 6 chunk disasm:")
        for e, c in say.most_common(6):
            print(f"    -- 0x{e:08x} ({c} adım):")
            for (a, m, o) in dz(e - 0x10, 0x38)[:10]:
                isaret = '→' if a == e else ' '
                print(f"      {isaret} 0x{a:08x}: {m:7s} {o}")

print("\nyazildi: (analiz çıktısı rapora işlenecek)")
