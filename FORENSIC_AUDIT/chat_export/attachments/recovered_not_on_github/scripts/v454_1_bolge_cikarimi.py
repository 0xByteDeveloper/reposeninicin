#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V454-1: BÖLGE ÇIKARIMI — [0,+5901) mikro-emülatör girdileri.

V453 teoremi: bölge EIP-dizisi 126 tur özdeş, ebx/esi/edi/esp/ebp sabit,
tek girdi-kanalı [0x2f705c]=t. V454 hedefi: bölgeyi BAĞIMSIZ emüle edip
char[t] = F(başlangıç_durumu(t), sabit_kod) üretmek.

Bu betik:
  1) izden tur-0'ın [0,+5901) satırları (emülatör ORACLE'ı — adım adım
     beklenen yazmaç durumları);
  2) yazma-olay yeniden-oynatımıyla insn=TUR anındaki yığın görüntüsü
     (0x2f6xxx-0x2f8xxx, bayt-granüler);
  3) imgdump'tan bölge talimatlarının çözümlemesi + mnemonic envanteri.
Çıktı: v454_1_bolge_girdileri.json (+ v454_1_oracle_tur0.json.gz)
"""
import gzip
import json
import time
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
TUR, ADIM, N, SON = 123231316, 33488, 126, 5901
t0 = time.time()

# ---------- 1) tur-0 oracle satırları ----------
oracle = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        bo = line.index(' ')
        n = int(line[:bo])
        if n < TUR:
            continue
        if n >= TUR + SON:
            break
        oracle.append(line.split())
print(f'oracle satırları: {len(oracle)} ({time.time()-t0:.0f} sn)')
ilk = oracle[0]
print(f'başlangıç yazmaçları: insn {ilk[0]} eip {ilk[1]} · '
      f'eax={ilk[2]} ebx={ilk[3]} ecx={ilk[4]} edx={ilk[5]} '
      f'esi={ilk[6]} edi={ilk[7]} esp={ilk[8]} ebp={ilk[9]}')

with gzip.open(f'{W}/v454_1_oracle_tur0.json.gz', 'wt') as f:
    json.dump(oracle, f)

# ---------- 2) başlangıç yığın görüntüsü (yazma yeniden-oynatımı) ----------
yz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
mem = {}
adet = 0
for e in yz:
    if e[0] > TUR:
        break
    a, boy, v = int(e[1], 16), e[2], int(e[3], 16)
    for k in range(boy):
        mem[a + k] = (v >> (8 * k)) & 0xff
    adet += 1
print(f'başlangıç yığın görüntüsü: {adet:,} yazma olayı → '
      f'{len(mem):,} bayt ({time.time()-t0:.0f} sn)')
bolge = sorted(a for a in mem if 0x2f6000 <= a <= 0x2f8000)
print(f'0x2f6-0x2f8 bölgesi: {len(bolge)} bayt · '
      f'aralık {hex(bolge[0])}..{hex(bolge[-1])}' if bolge else 'bölge boş')
print(f't-hücresi [0x2f705c] başlangıç: {mem.get(0x2f705c, 0):#04x}')

# ---------- 3) talimat çözümlemesi + mnemonic envanteri ----------
kod = open(f'{W}/v450s1_imgdump_123253345.bin', 'rb').read()
BASE, DUMP_LO = 0x10000000, 0x154000
md = Cs(CS_ARCH_X86, CS_MODE_32)
mn = Counter()
talimatlar = []
for i, r in enumerate(oracle):
    eip = int(r[1], 16)
    sonraki = int(oracle[i + 1][1], 16) if i + 1 < len(oracle) else eip + 2
    uz = max(1, min(15, sonraki - eip))
    off = eip - BASE - DUMP_LO
    try:
        insn = next(md.disasm(kod[off:off + uz + 6], eip, count=1))
        tal = f'{insn.mnemonic} {insn.op_str}'
        mn[insn.mnemonic] += 1
    except StopIteration:
        tal = f'? ({uz}B)'
        mn['?'] += 1
    talimatlar.append({'eip': hex(eip), 'talimat': tal})
print(f'\ntalimat sayısı: {len(talimatlar)} · tekil mnemonic: {len(mn)}')
for m, c in mn.most_common():
    print(f'  {m:10s} {c:5d}')

json.dump({
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'tur_bas': TUR, 'bolge_uzunluk': SON,
    'baslangic_yazmaclar': {'eax': ilk[2], 'ebx': ilk[3], 'ecx': ilk[4],
                            'edx': ilk[5], 'esi': ilk[6], 'edi': ilk[7],
                            'esp': ilk[8], 'ebp': ilk[9]},
    'baslangic_yigin': {hex(a): v for a, v in sorted(mem.items())},
    't_hucresi_baslangic': mem.get(0x2f705c, 0),
    'mnemonic_envanter': dict(mn),
    'talimatlar': talimatlar,
}, open(f'{W}/v454_1_bolge_girdileri.json', 'w'), indent=0)
print(f'\nv454_1_bolge_girdileri.json + oracle yazıldı ({time.time()-t0:.0f} sn)')
