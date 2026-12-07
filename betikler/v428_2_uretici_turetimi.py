#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V428-2: TANIMLAYICI ÜRETİCİ TAM TÜRETİMİ (Y369 derinleştirme).
v428u1 izi #100,2M-100,6M — İKİ tam üretici boşluğu içerir:
  GAP-1: b117 commit #100.248.576 → b118 yürüyüş-başı #100.288.070 (39.494 talimat)
  GAP-2: b118 commit #100.506.091 → b119 yürüyüş-başı #100.545.585 (39.494)
Analiz katmanları:
  1) Boşluk yapısal haritası: eip histogramı, dispatch sayısı, VM faz profili
  2) Y369 sitelerinde değer zinciri: 0x105da89a (taban=RVA|0x10000000 kökeni)
     · 0x1055f45f (taban yazıcı [0x2f7b54]) · 0x105d6303 (boyut yazıcı
     [0x2f7b58]) · 0x1055f44d (okuyucu ←[esp+0x3c]) — yazmaç anlık görüntüleri
  3) ECX ^ anahtar çözümü: b118 taban 0x107763e3, boyut 13.626 — RVA parçası
     ve anahtarın izdeki görünümü
  4) SING kuyruk handler'ları (V428-4 semantiği) GAP içinde koşuyor mu?
     (üretici = kuyruk mekanizması hipotezi)
Çıktı: v428_2_uretici_turetimi.json
"""
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v428u1_tamiz.txt'
t0 = time.time()

GAP1 = (100_248_576, 100_288_070)
GAP2 = (100_506_091, 100_545_585)
SING_KUYRUK = {0x10595ea3, 0x10acfa45, 0x105c8b2a, 0x10b93c5c, 0x105e3520, 0x10ad7031}
Y369_SITELER = {0x105da89a: 'taban_kokeni(|0x10000000)', 0x1055f45f: 'taban_yazici',
                0x105d6303: 'boyut_yazici', 0x1055f44d: 'okuyucu(esp+0x3c)'}
DISPATCH = 0x1053b70b
B118_TABAN, B118_BOYUT = 0x107763e3, 13_626

# boşluk satırlarını topla
gap_satir = {1: [], 2: []}
y369_olaylar = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        insn = int(p[0])
        eip = int(p[1], 16)
        regs = [int(p[k], 16) for k in range(2, 10)]
        if GAP1[0] <= insn < GAP1[1]:
            gap_satir[1].append((insn, eip, regs))
        elif GAP2[0] <= insn < GAP2[1]:
            gap_satir[2].append((insn, eip, regs))
        if eip in Y369_SITELER and (GAP1[0] <= insn < GAP1[1] or GAP2[0] <= insn < GAP2[1]):
            y369_olaylar.append({'insn': insn, 'site': f'0x{eip:08x}',
                                 'ad': Y369_SITELER[eip],
                                 'EAX': f'0x{regs[0]:08x}', 'EBX': f'0x{regs[1]:08x}',
                                 'ECX': f'0x{regs[2]:08x}', 'EDX': f'0x{regs[3]:08x}',
                                 'ESI': f'0x{regs[4]:08x}', 'EDI': f'0x{regs[5]:08x}',
                                 'ESP': f'0x{regs[6]:08x}', 'EBP': f'0x{regs[7]:08x}'})
print(f"boşluk satırları: GAP-1 {len(gap_satir[1]):,} · GAP-2 {len(gap_satir[2]):,} "
      f"({time.time()-t0:.0f} sn)")

SONUC = {'gap1': {}, 'gap2': {}}
for gid, satirlar in gap_satir.items():
    if not satirlar:
        continue
    eip_sayim = Counter(e for _, e, _ in satirlar)
    dispatch_say = sum(1 for _, e, _ in satirlar if e == DISPATCH)
    kuyruk_say = sum(1 for _, e, _ in satirlar if e in SING_KUYRUK)
    faz_hedefleri = Counter()
    for k in range(len(satirlar) - 1):
        if satirlar[k][1] == DISPATCH:
            faz_hedefleri[satirlar[k][2][5]] += 1  # EDI = hedef
    g = {
        'uzunluk': len(satirlar),
        'benzersiz_eip': len(eip_sayim),
        'dispatch': dispatch_say,
        'sing_kuyruk_handler': kuyruk_say,
        'en_sik_eip': {f'0x{e:08x}': c for e, c in eip_sayim.most_common(12)},
    }
    SONUC[f'gap{gid}'] = g
    print(f"\nGAP-{gid}: {len(satirlar):,} talimat · {len(eip_sayim)} benzersiz eip · "
          f"dispatch {dispatch_say} · SING kuyruk {kuyruk_say}")

# Y369 siteleri — değer zinciri
print(f"\nY369 site olayları: {len(y369_olaylar)}")
for o in y369_olaylar[:40]:
    print(f"  @#{o['insn']:,} {o['ad']}: ECX={o['ECX']} EAX={o['EAX']} "
          f"EBX={o['EBX']} EDX={o['EDX']}")
SONUC['y369_olaylar'] = y369_olaylar

# ECX ^ anahtar çözümü: taban kökeninde ECX = RVA parçası
# b118 taban 0x107763e3 → RVA = 0x7763e3 · ECX_beklenen aralığı
rva_olaylar = [o for o in y369_olaylar if o['site'] == '0x105da89a']
if rva_olaylar:
    print(f"\ntaban kökeni (0x105da89a) yürütme sayısı: {len(rva_olaylar)}")
    anahtar_adaylari = []
    for o in rva_olaylar:
        ecx = int(o['ECX'], 16)
        ebx = int(o['EBX'], 16)
        anahtar = ecx ^ 0x7763e3  # b118 RVA
        anahtar_adaylari.append((o['insn'], ecx, ebx, anahtar))
        print(f"  @#{o['insn']:,} ECX={ecx:#010x} ^RVA(b118)={anahtar:#010x} "
              f"EBX={ebx:#010x} {'✓EBX=anahtar' if anahtar == ebx else ''}")
    SONUC['taban_kokeni_ecx'] = [
        {'insn': i, 'ecx': f'0x{c:08x}', 'ebx': f'0x{b:08x}',
         'ecx_xor_rva_b118': f'0x{a:08x}', 'ebx_anahtar': a == b}
        for i, c, b, a in anahtar_adaylari]

json.dump(SONUC, open(f'{W}/v428_2_uretici_turetimi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\nkaydedildi → v428_2_uretici_turetimi.json ({time.time()-t0:.0f} sn)')
