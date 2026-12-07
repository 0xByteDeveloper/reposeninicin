#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-4: SING İÇ-ÇEVRİM FAZ HANDLER SEMANTİĞİ — 6-handler dairesel kuyruk.
Y366: kuyruk A=[0x10595ea3,0x10acfa45,0x105c8b2a,0x10b93c5c,0x105e3520,0x10ad7031]
      B = A'nın -2 dairesel kaydırması. Y370: prolog açıklığı 5 bayt.
Bu betik iki eksen:
  A) STATİK: 6 kuyruk handler'ının TAM bloklarını UNPACKED imajdan çözümle
     (ilk dallanma dek) — talimat sınıflaması: [esi]-okuma · ESI-ilerleme ·
     fetch [ebp] · AL/AX dönüşüm · yazmaç-gürültüsü · dallanma.
  B) AMPİRİK: v427u2 izi (yazmaçlı) — her kuyruk handler geçişi için
     giriş/çıkış yazmaç deltaları + [esi] okunan dword değerleri + fetch
     baytları + kuyruk-koşusu başına EBP/ESI tüketimi.
  C) SENTEZ: kuyruğun işlevi (tur başına ne tüketir, ne üretir).
Çıktı: work/v393/v428_4_faz_semantik.json
"""
import gzip
import json
import struct
import time
from collections import Counter, defaultdict

import capstone

W = '/home/z/my-project/work/v393'
t0 = time.time()

# ============ A) STATİK ============
D = open(f'{W}/../binaries/Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))


def va2off(adres):
    img = adres - 0x10000000
    for va, vsz, rsz, rp in BOL:
        if va <= img < va + max(vsz, rsz):
            d = img - va
            return rp + d if d < rsz else None
    return None


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
KUYRUK = [0x10595ea3, 0x10acfa45, 0x105c8b2a, 0x10b93c5c, 0x105e3520, 0x10ad7031]
DALLANMA = {'jmp', 'call', 'ret', 'retn', 'loop', 'jecxz'}

statik = {}
for h in KUYRUK:
    off = va2off(h)
    kod = D[off:off + 200]
    ins = []
    for i in md.disasm(kod, h):
        ins.append((i.address, i.mnemonic, i.op_str))
        if i.mnemonic in DALLANMA or i.mnemonic.startswith('j'):
            break
    statik[f'0x{h:08x}'] = {
        'blok_uzunluk': len(ins),
        'talimatlar': [f'{m} {o}' for _, m, o in ins],
    }
print('A) statik bloklar:', {k: v['blok_uzunluk'] for k, v in statik.items()},
      f'({time.time()-t0:.0f} sn)')

# ============ B) AMPİRİK ============
DISPATCH = 0x1053b70b
REGS = ['EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'ESP', 'EBP']
KUYRUK_SET = set(KUYRUK)

# izi oku — (insn, eip, regs[8])
satirlar = []
with gzip.open(f'{W}/v427u2_tamiz.txt.gz', 'rt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10:
            satirlar.append((int(p[0]), int(p[1], 16),
                             [int(p[k], 16) for k in range(2, 10)]))
print(f'B) iz: {len(satirlar):,} satır ({time.time()-t0:.0f} sn)')

# dispatch geçişleri: (dispatch_satır_indeksi, hedef=EDI)
gecisler = []
for i, (insn, eip, r) in enumerate(satirlar):
    if eip == DISPATCH:
        gecisler.append((i, r[5]))  # EDI
print(f'   dispatch: {len(gecisler)} geçiş')

# handler geçişi = (hedef, giriş_satır_i, çıkış_satır_j=sonraki dispatch satırı)
# giriş durumu = hedef satırının yazmaçları (talimat ÖNCESİ durum)
# çıkış durumu = sonraki dispatch satırının yazmaçları (handler sonrası)
handler_gecisleri = []
for k in range(len(gecisler) - 1):
    i, hedef = gecisler[k]
    j = gecisler[k + 1][0]
    if hedef in KUYRUK_SET:
        handler_gecisleri.append((hedef, i + 1, j))  # giriş = dispatch sonrası ilk satır
print(f'   kuyruk handler geçişi: {len(handler_gecisleri)}')

# delta istatistikleri
delta_ist = defaultdict(lambda: defaultdict(Counter))
esi_okunan = defaultdict(list)   # handler başına [esi]'den okunan dword'ler
ebp_delta = defaultdict(Counter)
ornek_giris = {}
for hedef, gi, cj in handler_gecisleri:
    g = satirlar[gi][2]
    c = satirlar[cj][2]
    for m, ad in enumerate(REGS):
        d = (c[m] - g[m]) & 0xFFFFFFFF
        delta_ist[f'0x{hedef:08x}'][ad][d] += 1
    # handler içinde ECX'e [esi] yükleniyor: giriş sonrası ilk ECX değişimi ≈ okunan dword
    # (iz satırı = talimat ÖNCESİ durum → mov ecx,[esi] satırından SONRAKİ satırın ECX'i değer)
    ecx_ilk = None
    for k in range(gi, min(gi + 12, cj)):
        if satirlar[k][2][2] != g[2]:
            ecx_ilk = satirlar[k][2][2]
            break
    if ecx_ilk is not None:
        esi_okunan[f'0x{hedef:08x}'].append(ecx_ilk)
    ebp_delta[f'0x{hedef:08x}'][(c[7] - g[7]) & 0xFFFFFFFF] += 1
    if hedef not in ornek_giris:
        ornek_giris[f'0x{hedef:08x}'] = {
            'giris': dict(zip(REGS, [f'0x{x:08x}' for x in g])),
            'cikis': dict(zip(REGS, [f'0x{x:08x}' for x in c])),
            'insn_aralik': [satirlar[gi][0], satirlar[cj][0]],
        }

# özet
ozet = {}
for h in delta_ist:
    ozet[h] = {
        'gecis': sum(delta_ist[h]['EAX'].values()),
        'deltalar': {ad: dict(delta_ist[h][ad].most_common(4))
                     for ad in REGS if any(delta_ist[h][ad])},
        'esi_okunan_ornek': [f'0x{x:08x}' for x in esi_okunan[h][:8]],
        'esi_okunan_adet': len(esi_okunan[h]),
    }
print('C) delta özeti:')
for h, o in ozet.items():
    print(f"   {h}: geçiş={o['gecis']} ESIΔ={o['deltalar'].get('ESI')} "
          f"EBPΔ={dict(ebp_delta[h].most_common(3))}")

SONUC = {
    'statik': statik,
    'ampirik': {
        'toplam_gecis': len(handler_gecisleri),
        'delta_ozeti': ozet,
        'ebp_delta': {h: dict(c.most_common(4)) for h, c in ebp_delta.items()},
        'ornek_giris_cikis': ornek_giris,
    },
}
json.dump(SONUC, open(f'{W}/v428_4_faz_semantik.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'kaydedildi → v428_4_faz_semantik.json ({time.time()-t0:.0f} sn)')
