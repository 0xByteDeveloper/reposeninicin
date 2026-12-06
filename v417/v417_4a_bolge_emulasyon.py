#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417-4a: BÖLGE-FAZ PARAM ÜRETİMİNİN İZ-GÜDÜMLÜ EMÜLASYONU — v380 motoruyla
#547k→#557k penceresinin saf-Python oynatımı + izle satır-satır birebir
doğrulama (her talimatta 8 yazmaç + EIP).

Hedef (V417 Görev 4): bölge-1 param üretiminin (boyut=0x4559 @#551,260 ·
crc=0xba42e463 @#552,959 · bas=0x105d9984 @#556,432) uçtan-uca üretim
doğrulaması + iki-yuvalı yığın makinesi ISA'sının ([ebp]/[ebp+4] NOR/ADD)
çalıştırma düzeyinde teyidi.

Yöntem:
  1) IV: T1 izi #N0 satırındaki yazmaçlar (N0 = 546.900).
  2) Tohum: [N0, son] okuma olaylarından bayt-bazlı ilk-kapsayan (v380 disiplini).
  3) Oynatım: v380 CPU değerlendiricisi (capstone + tam x86 yorumlayıcı).
  4) ORACLE: her talimat sonrası 8 yazmaç + EIP == izin sonraki satırı.
  5) Param üretim sitelerinde değer kaydı + ISA operasyon günlüğü.

Çıktı: v417_4a_bolge_emulasyon.json
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm   # __main__ korumalı — yalnız motor sınıfları yüklenir

W = '/home/z/my-project/work/v393'
N0 = 546_900
SON = 557_200
M32 = 0xFFFFFFFF

t0 = time.time()
IMG_LO, IMG_HI = 0x10000000, 0x10bf8200     # MOB imaj aralığı (yaklaşık)
PARAM_SITELERI = {551260: ('boyut', 0x4559), 552959: ('crc', 0xba42e463),
                  556432: ('bas', 0x105d9984)}

# ---- 1) iz penceresi ----
iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > SON:
                break
            # sütunlar: insn eip eax ebx ecx edx esi edi esp ebp
            iz[n] = (int(p[1], 16), int(p[2], 16), int(p[3], 16),
                     int(p[4], 16), int(p[5], 16), int(p[6], 16),
                     int(p[7], 16), int(p[8], 16), int(p[9], 16))
print(f'iz penceresi: {len(iz)} satır [#{N0:,}, #{SON:,}] · {time.time()-t0:.0f} sn')

# ---- 2) okuma olayları + tohum ----
yo = json.load(open(f'{W}/v415t1_olay_okuma.json'))
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e in yo
                        if N0 <= int(i) <= SON), key=lambda x: x[0])
print(f'pencere okuma olayı: {len(pencere_okuma)}')
tohum = {}
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF
print(f'tohum: {len(tohum)} bayt · {time.time()-t0:.0f} sn')

# rdtsc siteleri (pencere içi)
rdtsc = {n for n, _ in json.load(open(f'{W}/v415t1_rdtsc.json')) if N0 <= n <= SON}
print(f'pencere içi rdtsc: {len(rdtsc)}')

# ---- 3) CPU kurulumu ----
cpu = vm.CPU()
satir0 = iz[N0]
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = satir0
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
for a, b in tohum.items():
    cpu.mem[a] = b
cpu.eip = eip0
cpu.insn = N0

REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
ISA_GUNLUK = Counter()
PARAM_URETIM = {}
yazilan_adresler = set()
sapma = None
eslesme = 0
toplam_insn = 0
OKUMA_LOG_ORNEK = []

iz_satirlar = [iz[n] for n in sorted(iz)]
idx = {n: k for k, n in enumerate(sorted(iz))}


def isa_isaretle(insn_):
    """İki-yuvalı yığın makinesi operasyonlarını say ([ebp]/[ebp+4] NOR/ADD)."""
    mn, op = insn_.mnemonic, insn_.op_str
    if mn == 'and' and ('dword ptr [ebp]' in op or 'dword ptr [ebp + 4]' in op):
        ISA_GUNLUK['AND-yuva'] += 1
    elif mn == 'not':
        ISA_GUNLUK['NOT'] += 1
    elif mn == 'add' and ('[ebp]' in op or '[ebp + 4]' in op):
        ISA_GUNLUK['ADD-yuva'] += 1
    elif mn == 'mov' and ('[ebp]' in op or '[ebp + 4]' in op):
        ISA_GUNLUK['MOV-yuva'] += 1


for n in sorted(iz):
    if sapma:
        break
    satir = iz[n]
    (eip_b, *_r) = satir
    if cpu.eip != eip_b:
        sapma = {'insn': n, 'tur': 'EIP', 'motor': hex(cpu.eip),
                 'iz': hex(eip_b)}
        break
    ham = vm.img_read(cpu.eip, 16)
    if ham is None:
        sapma = {'insn': n, 'tur': 'KOD-OKUMA', 'adres': hex(cpu.eip)}
        break
    try:
        insn = next(vm.md.disasm(ham, cpu.eip))
    except StopIteration:
        sapma = {'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip)}
        break
    onceki_eip = cpu.eip
    isa_isaretle(insn)
    if insn.mnemonic == 'rdtsc' or n in rdtsc:
        # iz-güdümlü: rdtsc sonucunu izden zorla (belirsiz talimat)
        sonraki = iz.get(n + 1)
        if sonraki and insn.mnemonic == 'rdtsc':
            cpu.R['eax'] = sonraki[1]
            cpu.R['edx'] = sonraki[5]
            cpu.eip = (insn.address + insn.size) & M32
            toplam_insn += 1
            eslesme += 1
            continue
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        sapma = {'insn': n, 'tur': 'CALISTIR-ISTISNA', 'mesaj': str(exc),
                 'talimat': f'{insn.mnemonic} {insn.op_str}'}
        break
    toplam_insn += 1
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # ORACLE: sonraki iz satırıyla karşılaştır
    sonraki_n = n + 1
    if sonraki_n in iz:
        (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s, esp_s, ebp_s) = \
            iz[sonraki_n]
        motor_degerler = [cpu.eip] + [cpu.R[r] for r in REG_SIRA]
        iz_degerler = [eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s,
                       esp_s, ebp_s]
        if motor_degerler != iz_degerler:
            farkli = [(REG_SIRA[i-1] if i else 'eip', hex(a), hex(b))
                      for i, (a, b) in enumerate(zip(motor_degerler, iz_degerler))
                      if a != b]
            sapma = {'insn': n, 'tur': 'YAZMAÇ', 'farklar': farkli[:5],
                     'talimat': f'{insn.mnemonic} {insn.op_str} @0x{onceki_eip:x}'}
            break
        eslesme += 1
    # param üretim siteleri
    if n in PARAM_SITELERI:
        ad, beklenen = PARAM_SITELERI[n]
        PARAM_URETIM[ad] = {'insn': n, 'beklenen': hex(beklenen),
                            'ecx': hex(cpu.R['ecx']), 'eax': hex(cpu.R['eax']),
                            'ebp': hex(cpu.R['ebp']),
                            'yuva_0': hex(cpu.mem_read(cpu.R['ebp'], 4, 0))
                            if cpu.R['ebp'] else None,
                            'yuva_4': hex(cpu.mem_read(cpu.R['ebp'] + 4, 4, 0))
                            if cpu.R['ebp'] else None}

print(f'\noynatım: {toplam_insn} talimat · birebir {eslesme} · '
      f'sapma: {sapma if sapma else "YOK"}')
print(f'ISA günlüğü: {dict(ISA_GUNLUK)}')
print(f'param üretimleri: ')
for ad, v in PARAM_URETIM.items():
    print(f'  {ad}: {v}')

sonuc = {
    'pencere': [N0, SON],
    'oynatilan_insn': toplam_insn,
    'birebir': eslesme,
    'sapma': sapma,
    'isa_gunluk': dict(ISA_GUNLUK),
    'param_uretim': PARAM_URETIM,
    'tohum_bayt': len(tohum),
    'pencere_okuma': len(pencere_okuma),
    'sure_sn': round(time.time() - t0, 1),
}
json.dump(sonuc, open(f'{W}/v417_4a_bolge_emulasyon.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v417_4a_bolge_emulasyon.json')
