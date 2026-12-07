#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-4c: SING VM-PROGRAM HARİTASI — NİHAİ YAPI (2-FAZLI ÇEVRİM).
4b bulgusu: iç çevrim 21 handler · 12 tur · TAM 2 kalıp SIKI A/B dönüşümlü
(6+6) · B'nin 6-11 alt-bloğu A'nınkiyle 2-pozisyon DÖNDÜRÜLMÜŞ (dairesel
kuyruk). Bu tur nihai harita:
  1. Omurga (7 sabit pozisyon) + 2-faz alt-blokları — ilktalimatlarıyla.
  2. Dönme kanıtı: A alt-bloğu [a,b,c,d,e,f] ↔ B alt-bloğu [e,f,a,b,c,d].
  3. Dış gövde (400-525 olay): uzunluk-sınıfı bazlı kalıp özdeşliği.
  4. VM-program sentezi: tur = 1 bayt-çifti işleme? faz = çift/tek?
Çıktı: v426_4c_sing_vm_nihai_harita.json
"""
import json
import struct
import time
from collections import Counter

import capstone

W = '/home/z/my-project/work/v393'
t0 = time.time()

D = open('/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    ad = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((ad, va, vsz, rsz, rp))
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)


def talimatlar(va, n=6):
    off = va - 0x10000000
    for ad, va0, vsz, rsz, rp in BOL:
        if va0 <= off < va0 + max(vsz, rsz):
            d = off - va0
            if d >= rsz:
                return []
            out = []
            for i in md.disasm(D[rp + d:rp + d + 64], va):
                out.append(f'{i.mnemonic} {i.op_str}'.strip())
                if len(out) >= n:
                    break
            return out
    return []


yy = json.load(open(f'{W}/v421s5_olay_yazma.json'))
akis = sorted((int(e[0]), int(e[3], 16), int(e[4], 16)) for e in yy
              if int(e[1], 16) == 0x2f6de8)
img = [(n, v, y) for n, v, y in akis if 0x10000000 <= v < 0x11000000]
dizi = [v for _, v, _ in img]
N = len(dizi)

GOVDE = [0x1077bdab, 0x10758a52, 0x10519296, 0x105c7477, 0x10566b43]
m = tuple(GOVDE)
konumlar = [i for i in range(N - len(m) + 1) if tuple(dizi[i:i + len(m)]) == m]
turlar = [tuple(dizi[konumlar[i]:konumlar[i + 1]])
          for i in range(len(konumlar) - 1)
          if konumlar[i + 1] - konumlar[i] == 21]
kalip = Counter(turlar)
(A, _), (B, _) = kalip.most_common(2)
SONUC = {'tur_sayisi': len(turlar), 'kalip_sayisi': len(kalip)}

# ---- 1) dönüşüm sırası kanıtı ----
sira = [0 if t == A else 1 for t in turlar]
donusum = all(sira[i] != sira[i + 1] for i in range(len(sira) - 1))
SONUC['donusum'] = {'sira': sira, 'siki_AB': donusum}
print(f"1) DÖNÜŞÜM: {'SIKI A/B' if donusum else 'kırık'} · {sira}")

# ---- 2) omurga + faz blokları ----
omurga = [p for p in range(21) if A[p] == B[p]]
faz_poz = [p for p in range(21) if A[p] != B[p]]
altA = list(A[6:12])
altB = list(B[6:12])
donme = altB == altA[-2:] + altA[:-2]      # 2-pozisyon dairesel dönüş
SONUC['yapi'] = {
    'omurga_pozisyonlari': omurga,
    'faz_pozisyonlari': faz_poz,
    'alt_blok_A': [hex(x) for x in altA],
    'alt_blok_B': [hex(x) for x in altB],
    'donme_2poz_kanit': donme,
    'kuyruk_A': [hex(x) for x in altA],
    'kuyruk_donusu': 'A: [a,b,c,d,e,f] → B: [e,f,a,b,c,d] (dairesel kaydırma -2)'}
print(f"2) OMURGA {omurga} · FAZ {faz_poz} · alt-blok dönme: {donme}")

harita = []
for p in range(21):
    harita.append({
        'poz': p,
        'A': hex(A[p]), 'B': hex(B[p]),
        'sabit': A[p] == B[p],
        'A_talimatlar': talimatlar(A[p], 4),
        'B_talimatlar': talimatlar(B[p], 4) if A[p] != B[p] else None})
SONUC['harita'] = harita
print('   omurga ilk-talimatları:')
for p in omurga:
    print(f"    {p:2d}. {A[p]:#x}: {'; '.join(harita[p]['A_talimatlar'][:2])}")

# ---- 3) dış gövde: uzunluk-sınıfı kalıpları ----
segler = []
for i in range(len(konumlar) - 1):
    ar = konumlar[i + 1] - konumlar[i]
    if ar > 21:
        segler.append((ar, tuple(dizi[konumlar[i] + 5:konumlar[i + 1]])))
sinif = {}
for ar, seg in segler:
    sinif.setdefault(ar, Counter())[seg] += 1
dis_ozet = []
for ar, c in sorted(sinif.items()):
    benzersiz = len(c)
    en, tekrar = c.most_common(1)[0]
    # dış gövde kalıbının ilk 8 hedefi
    dis_ozet.append({'uzunluk': ar, 'segment': sum(c.values()),
                     'benzersiz_kalip': benzersiz,
                     'en_cok_tekrar': tekrar,
                     'ilk8': [hex(x) for x in en[:8]]})
    print(f"3) DIŞ {ar}: {sum(c.values())} segment · {benzersiz} kalıp · "
          f"en çok x{tekrar} · {' '.join(hex(x)[2:] for x in en[:5])}")
SONUC['dis_govde'] = dis_ozet

# dış gövdelerde iç-çevrim tekrarı var mı? (dış gövde = iç çevrimlerin
# farklı veriyle koşması mı?)
ic_kalip = {A, B}
ic_tekrar_dis = 0
for ar, seg in segler:
    for i in range(len(seg) - len(A) + 1):
        if tuple(seg[i:i + len(A)]) in ic_kalip or \
                tuple(seg[i:i + len(B)]) == B:
            ic_tekrar_dis += 1
            break
SONUC['dis_icermesi'] = {'ic_cevrim_iceren_segment': ic_tekrar_dis,
                         'toplam_segment': len(segler)}
print(f"   iç-çevrim bloğu içeren dış segment: {ic_tekrar_dis}/{len(segler)}")

# ---- 4) VM-program sentezi ----
SONUC['sentez'] = {
    'vm_talimat_cekme': 'movzx edx, byte ptr [ebp] — .UzA2 girişlerinin '
                        'fetch başlangıcı',
    'ic_cevrim': '21 handler · 2 faz (A/B sıkı dönüşümlü) · omurga 7 sabit',
    'faz_mekanizması': '6-handler dairesel kuyruk 2-pozisyon kayması — '
                       '3 turda tam tur atan kuyruk (ama 2 faz görünür: '
                       '3. faz A''ya dönüyor)',
    'dis_cevrim': '~400-525 olay · iç çevrim ×~12 tur sonrası · dış gövde '
                  'kalıpları uzunluk-sınıfı içinde özdeş (400: en çok tekrar)',
    'program_yorumu': 'VM programı = iç çevrim (veri işleme) + dış gövde '
                      '(yeni veri bloğu hazırlama / kontrol) katmanlı döngüsü'}
print("4) SENTEZ: 2-fazlı iç çevrim (21h) × ~12 tur → dış gövde (~400-525) → tekrar")

json.dump(SONUC, open(f'{W}/v426_4c_sing_vm_nihai_harita.json', 'w'), indent=1)
print(f'\n→ v426_4c_sing_vm_nihai_harita.json ({time.time()-t0:.0f} sn)')
