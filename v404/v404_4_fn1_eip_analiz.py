#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V404-4: fn1 (0x106c4817) EIP KÜMESİ ANALİZİ — v404b EIPDUMP çıktısı üzerine.
6.175 tekil EIP: bölge kümeleme (4KB sayfa yoğunluğu), .retard1 içi dağılım,
dispatch-site (push ebp;ret / jmp ebp) oranı, isim-envanteri sayfalarıyla
kesişim, doğal yürüyüş bölgeleriyle (0x10b88xxx digest, 0x10615bxx akış)
örtüşme. → fn1 ne yapıyor? çağrı grafiği kabası."""
import json
import os
import struct
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000

yol = f'{WORK}/v378/v404b_host_eips.json'
if not os.path.exists(yol):
    print(f" henüz yok: {yol}")
    raise SystemExit

d = json.load(open(yol))
PACKED = open(f'{WORK}/binaries/metin2-mobware-v3.dll', 'rb').read()
md = None
try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_32
    md = Cs(CS_ARCH_X86, CS_MODE_32)
except ImportError:
    pass


def rva2off(rva):
    if 0x550000 <= rva < 0x550000 + 0x6b0400:
        return 0x400 + (rva - 0x550000)
    return None


for ad, bilgi in d.items():
    eipler = [int(e, 16) for e in bilgi['eipler']]
    print(f"=== SENARYO: {ad} (VIP {bilgi['vip']}, {bilgi['insn']:,} insn, "
          f"{bilgi['adet']} tekil EIP) ===")
    # 1) sayfa kümeleme
    sayfa = Counter(e >> 12 for e in eipler)
    print(f"  sayfa sayısı: {len(sayfa)} — en yoğun 12:")
    for pg, c in sayfa.most_common(12):
        print(f"    0x{pg:08x}: {c} EIP")
    # 2) segment dağılımı (retard1: 0x10550000-0x10c01000; altında/dışında)
    r1 = sum(1 for e in eipler if 0x10550000 <= e < 0x10c01000)
    print(f"  .retard1 içi: {r1}/{len(eipler)} ({100*r1/len(eipler):.1f}%)")
    # 3) dispatch-site oranı: push ebp (0x55) + ret (0xC3) / jmp ebp (0xFF 0xE5)
    push_ret = jmp_ebp = 0
    for e in eipler:
        off = rva2off(e - BASE)
        if off is None:
            continue
        b = PACKED[off:off + 2]
        if b == b'\x55\xc3':
            push_ret += 1
        elif b == b'\xff\xe5':
            jmp_ebp += 1
    print(f"  push ebp;ret girişleri: {push_ret} · jmp ebp: {jmp_ebp} "
          f"· toplam dispatch-site: {push_ret + jmp_ebp}")
    # 4) isim-envanteri sayfalarıyla kesişim
    env = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
    isim_sayfa = {int(a, 16) >> 12 for (a, _, _, _) in env}
    kesisim = sayfa.keys() & isim_sayfa
    print(f"  isim-envanteri sayfalarıyla kesişen sayfa: {len(kesisim)}")
    # 5) bilinen bölgelerle örtüşme
    bolgeler = {
        'digest [0x10b87ebf,0x10b88143)': lambda e: 0x10b87ebf <= e < 0x10b88143,
        'akış [0x10615b52,0x10615fe0)': lambda e: 0x10615b52 <= e < 0x10615fe0,
        '0x106c48xx (fn1 civarı)': lambda e: 0x106c4800 <= e < 0x106c4a00,
        '0x106e4cxx (fn2/yapı)': lambda e: 0x106e4c00 <= e < 0x106e4e00,
        '0x1055xxxx (retard1 başı/isimler)': lambda e: 0x10550000 <= e < 0x10560000,
        '0x10732cxx (iş-listesi okuyucu)': lambda e: 0x10732c00 <= e < 0x10732d00,
        '0x10bb22xx (tohum yazıcısı)': lambda e: 0x10bb2200 <= e < 0x10bb2400,
    }
    for ad2, test in bolgeler.items():
        c = sum(1 for e in eipler if test(e))
        if c:
            print(f"    {ad2}: {c} EIP")
    print()

# fn1 senaryolarının EIP kümeleri arasındaki farklar (EAX etkisi)
fn1_anahtarlar = [k for k in d if 'fn1' in k]
if len(fn1_anahtarlar) >= 2:
    kumeler = [set(d[k]['eipler']) for k in fn1_anahtarlar]
    ortak = set.intersection(*kumeler)
    birlesim = set.union(*kumeler)
    print(f"=== fn1 EAX-VARYANT KARŞILAŞTIRMASI ===")
    print(f"  ortak: {len(ortak)} · birleşim: {len(birlesim)} "
          f"(fark: {len(birlesim) - len(ortak)} — EAX'e bağlı EIP)")
    for k in fn1_anahtarlar:
        farkli = set(d[k]['eipler']) - ortak
        print(f"    {k}: {len(farkli)} özgün EIP")
