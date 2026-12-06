#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V418-4d: 0x10be804f çalışma-zamanı baytının izle pini (anlık-görüntü hızlandırıcılı).
Sapma: #850.341 `rcr ah, 0xc8` (statik) — iz AH'yi değiştirmiyor.
Teori: çalışma zamanında 3. bayt (imm) farklı. Yöntem: #850.341 girişine
kadar bir kez oynat, durum anlık görüntüsünü al; her aday bayt için anlık
görüntüden geri yükle + 200 talimat; hayatta kalanları #855.000'e kadar sına."""
import json
import sys
import time

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
N0 = 546_900
M32 = 0xFFFFFFFF
SAPMA_INSN = 850_341
HEDEF_SON = 855_000

t0 = time.time()
iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > HEDEF_SON + 5:
                break
            iz[n] = (int(p[1], 16), int(p[2], 16), int(p[3], 16),
                     int(p[4], 16), int(p[5], 16), int(p[6], 16),
                     int(p[7], 16), int(p[8], 16), int(p[9], 16))
print(f'iz: {len(iz)} satır · {time.time()-t0:.0f} sn', flush=True)

yo = json.load(open(f'{W}/v415t1_olay_okuma.json'))
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                        if N0 <= int(i) <= HEDEF_SON), key=lambda x: x[0])
tohum = {}
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF
print(f'tohum: {len(tohum)} bayt', flush=True)


def kur():
    cpu = vm.CPU()
    (eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
    cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
                 esp=esp, ebp=ebp)
    for a, b_ in tohum.items():
        cpu.mem[a] = b_
    cpu.eip = eip0
    return cpu


def anlik(cpu):
    return {'R': dict(cpu.R), 'mem': dict(cpu.mem), 'eip': cpu.eip,
            'cf': cpu.cf, 'zf': cpu.zf, 'sf': cpu.sf, 'of': cpu.of,
            'pf': cpu.pf, 'af': cpu.af, 'df': cpu.df, 'tsc': cpu.tsc}


def geri_yukle(snap):
    cpu = vm.CPU()
    cpu.R = dict(snap['R'])
    cpu.mem = dict(snap['mem'])
    cpu.eip = snap['eip']
    cpu.cf, cpu.zf, cpu.sf = snap['cf'], snap['zf'], snap['sf']
    cpu.of, cpu.pf, cpu.af = snap['of'], snap['pf'], snap['af']
    cpu.df, cpu.tsc = snap['df'], snap['tsc']
    return cpu


def oynat(cpu, son, yama_bayt=None, yama_insn=None, basla=N0):
    """basla..son arası; yama_bayt yama_insn'den önce uygulanır."""
    eslesen = basla - 1
    for n in sorted(iz):
        if n < basla:
            continue
        if n > son:
            break
        satir = iz[n]
        if cpu.eip != satir[0]:
            return eslesen, {'insn': n, 'tur': 'EIP'}
        if yama_bayt is not None and n == (yama_insn or SAPMA_INSN):
            cpu.mem[0x10be804f] = yama_bayt
        ham = vm.img_read(cpu.eip, 16)
        if ham is None:
            return eslesen, {'insn': n, 'tur': 'KOD'}
        try:
            insn = next(vm.md.disasm(ham, cpu.eip))
        except StopIteration:
            return eslesen, {'insn': n, 'tur': 'DISASM'}
        try:
            devam = vm.calistir(cpu, insn)
        except Exception as exc:
            return eslesen, {'insn': n, 'tur': 'ISTISNA', 'msj': str(exc)}
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
        sonraki = iz.get(n + 1)
        if sonraki:
            gercek = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                      cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                      cpu.R['ebp'])
            if gercek != sonraki:
                return n, {'insn': n + 1, 'tur': 'YAZMAÇ',
                           'fark': [i for i in range(9)
                                    if gercek[i] != sonraki[i]]}
        eslesen = n
    return eslesen, None


# ---- 1) SAPMA_INSN girişine kadar oynat + anlık görüntü ----
cpu = kur()
n_son, sapma0 = oynat(cpu, SAPMA_INSN - 1)
print(f'ön oynatım: #{n_son:,} temiz · sapma {sapma0} · {time.time()-t0:.0f} sn',
      flush=True)
assert sapma0 is None and n_son == SAPMA_INSN - 1
snap = anlik(cpu)

# ---- 2) referans: yamasız sapma teyidi ----
cpu = geri_yukle(snap)
ref_n, ref_sapma = oynat(cpu, SAPMA_INSN + 50, basla=SAPMA_INSN)
print(f'referans (yamasız): #{ref_n:,} · sapma {ref_sapma}')

# ---- 3) aday baytlar — 200 talimat eleme ----
hayatta = []
for aday in range(256):
    cpu = geri_yukle(snap)
    n2, sapma2 = oynat(cpu, SAPMA_INSN + 200, yama_bayt=aday,
                       basla=SAPMA_INSN)
    if sapma2 is None:
        hayatta.append(aday)
print(f'200 talimatı temiz geçen adaylar: {[hex(a) for a in hayatta]} '
      f'({time.time()-t0:.0f} sn)', flush=True)

# ---- 4) hayatta kalanları HEDEF_SON'a kadar sına ----
kanit = []
for aday in hayatta:
    cpu = geri_yukle(snap)
    n2, sapma2 = oynat(cpu, HEDEF_SON, yama_bayt=aday, basla=SAPMA_INSN)
    kanit.append({'bayt': hex(aday), 'eslesen_son': n2,
                  'temiz': sapma2 is None, 'sapma': sapma2})
    print(f'  aday 0x{aday:02x}: #{n2:,} '
          f'{"TEMİZ" if sapma2 is None else sapma2}', flush=True)

json.dump({'on_oynatim': n_son, 'referans_sapma': ref_sapma,
           'aday_200': [hex(a) for a in hayatta], 'kanit': kanit},
          open(f'{W}/v418_4d_kod_bayt_pini.json', 'w'), indent=1)
print(f'→ v418_4d_kod_bayt_pini.json · {time.time()-t0:.0f} sn')
