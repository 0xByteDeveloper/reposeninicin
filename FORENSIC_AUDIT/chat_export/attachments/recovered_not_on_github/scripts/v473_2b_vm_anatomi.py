#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V473-2b: VM giriş stub'larının anatomisi — 411 benzersiz giriş.

Sorular:
  a) VM giriş baytları: ortak desen (push imm / doğrudan handler)?
  b) VIP = RETADDR+1 (Y34-Y35): koçan sonu baytları VM bayt-kodu mu?
  c) Girişler .Okv içinde kümeleniyor mu (dağılım)?
  d) Giriş kodunda gömülü API-ipucu (string/hash) var mı?
"""
import json
import struct
import sys

sys.path.insert(0, '/home/z/my-project')
from vmp394 import pe32

KOK = '/home/z/my-project'
ENV = json.load(open(f'{KOK}/work/v473/v473_2_kocan_envanteri.json'))
PAK = f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe'
pak = pe32.PE32(open(PAK, 'rb').read())


def rva_ham(pe, rva):
    for b in pe.bolumler:
        if b.va <= rva < b.va + max(b.vsz, b.rsz):
            return b.ham + (rva - b.va)
    return None


D = pak.veri

# VM girişlerinin .Okv içindeki dağılımı
vm_rvalar = sorted(int(k, 16) for k in ENV['vm_giris_kumesi'])
okv = [b for b in pak.bolumler if b.vsz >= 0x100000][0]
print(f'.Okv: va={okv.va:#x} vsz={okv.vsz:#x} · VM girişleri: {len(vm_rvalar)}')
print(f'aralık: {vm_rvalar[0]:#x} - {vm_rvalar[-1]:#x} '
      f'(Okv başından ofsetler: {vm_rvalar[0]-okv.va:#x} - {vm_rvalar[-1]-okv.va:#x})')

# İlk 12 VM girişinin ilk-24 baytı
print('\n== ilk 12 VM girişi (ilk-24 bayt) ==')
for vm in vm_rvalar[:12]:
    h = rva_ham(pak, vm)
    print(f'{vm:#x}: {D[h:h+24].hex()}')

# Bayt frekansı: ilk bayt dağılımı (desen tespiti)
from collections import Counter
ilk = Counter()
for vm in vm_rvalar:
    h = rva_ham(pak, vm)
    ilk[D[h]] += 1
print('\nilk-bayt dağılımı:', dict(ilk.most_common(8)))

# İlk-2-bayt deseni
iki = Counter()
for vm in vm_rvalar:
    h = rva_ham(pak, vm)
    iki[D[h:h+2]] += 1
print('ilk-2-bayt en sık:', [(b.hex(), c) for b, c in iki.most_common(6)])

# e8 rel32'nin KOÇAN tarafındaki baytlar (VIP başlangıcı — RETADDR+1)
# 408 VM-yönelen koçandan ilk 8'inin koçan-sonu baytları
print('\n== koçan sonu (VIP adayı) örnekleri ==')
say = 0
for s in ENV['kocanlar']:
    if s['vm_girisleri'] and not s['paketli_ayni'] and say < 8:
        rva = int(s['rva'], 16)
        h = rva_ham(pak, rva)
        # paketli DECODE .text — burada paketli dosyanın ham baytları değil!
        # decode .text'i lzma'dan almak gerekir; bu hızlı bakışta vm_girisleri kayma kullan
        print(f"koçan {s['rva']} api={s['api']} · e8@{s['vm_girisleri'][0]['e8_rva']} "
              f"kayma={s['vm_girisleri'][0]['kayma']}")
        say += 1

# VM girişlerinde gömülü string (API ismi?) taraması — ilk 64 bayt
print('\n== VM girişi yakınında ASCII (ilk 64B) ==')
import re
bulunan = 0
for vm in vm_rvalar[:80]:
    h = rva_ham(pak, vm)
    parca = D[h:h + 64]
    for m in re.finditer(rb'[A-Za-z][A-Za-z0-9_@]{5,}', parca):
        print(f'{vm:#x} +{m.start()}: {m.group().decode()!r}')
        bulunan += 1
        if bulunan > 15:
            break
    if bulunan > 15:
        break
if not bulunan:
    print('  (yok — gömülü API adı bulunmadı; çözücü hash/index tabanlı)')
