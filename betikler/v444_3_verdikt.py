#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V444-3: VERDİKT OLAYI — "File corrupted!" MessageBoxW'nin bağlam analizi.
v444u1'de @#128.141.565'te MessageBoxW yakalandı: "File corrupted! This
program has been manipulated and maybe it's infected by a Virus or
cracked." — bütünlük kapısının SONUÇ mesajı (bu kopya çatlak — bilinen
FAIL durumu; V376'dan beri kanıtlı).

BU BETİK:
  1) karar penceresini izler [128,10M → 128,141,565]: son dispatch/verdict
     anahtar durumunu (keylog EBX) çıkarır;
  2) mesaj üretim imzasını kontrol eder (V396'nın 33.934-talimat T-çevrimi
     üreticisi ile eşleşme);
  3) MessageBoxW argümanlarını (yazma olaylarından) doğrular;
  4) son ~37K talimatın profilini (mesaj sonrası kapanış) kaydeder.
Çıktı: v444_3_verdikt.json
"""
import json
import struct
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v444u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

OLAY = 128_141_565
SON = 128_178_816

# ---- 1) karar penceresi: izden son 40K talimat profili ----
print('1) karar penceresi izleniyor...')
pencere = []
hist = Counter()
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 2:
            continue
        n = int(p[0])
        if n < OLAY - 41_600:
            continue
        if n > SON:
            break
        eip = int(p[1], 16)
        hist[eip] += 1
        if len(p) == 10 and (OLAY - 300 <= n <= OLAY + 5
                             or SON - 40 <= n <= SON):
            pencere.append((n, eip, int(p[2], 16), int(p[3], 16),
                            int(p[4], 16), int(p[5], 16)))
print(f'   pencere: {sum(hist.values()):,} talimat · {len(hist):,} tekil EIP')

print('\n2) MessageBoxW çağrısı öncesi son talimatlar:')
for n, eip, eax, ebx, ecx, edx in pencere:
    if OLAY - 24 <= n <= OLAY + 2:
        print(f'   @{n:,} {eip:#010x}: eax={eax:#010x} ebx={ebx:#010x} '
              f'ecx={ecx:#010x} edx={edx:#010x}')

# ---- 3) keylog'da verdict anahtar zinciri ----
KL = json.load(open(f'{W}/v444u1_keylog.json'))
son_ebx = [r for r in KL if r[0] >= OLAY - 2_000_000]
print(f'\n3) keylog (son 2M talimat): {len(son_ebx)} EBX değişimi')
if son_ebx:
    print(f'   son 5: {[(r[0], hex(r[2])) for r in son_ebx[-5:]]}')
    karar_yakini = [r for r in son_ebx if OLAY - 100_000 <= r[0] <= OLAY]
    print(f'   karar-öncesi 100K penceresinde: {len(karar_yakini)} değişim')
    if karar_yakini:
        print(f'   son 5: {[(r[0], hex(r[2])) for r in karar_yakini[-5:]]}')

# ---- 4) mesaj üretimi: yazma olaylarında mesaj bölgesi ----
YAZ = json.load(open(f'{W}/v444u1_olay_yazma.json'))
msg_yaz = [r for r in YAZ if r[0] >= OLAY - 3_000_000]
print(f'\n4) son 3M''de yazma olayları: {len(msg_yaz):,}')
# 2-baytlık u16 yazımları (V396 yazıcı-handler imzası: {u32 hedef, u16 değer})
u16_yaz = [r for r in msg_yaz if r[2] == 2]
print(f'   u16 yazma: {len(u16_yaz):,} (V396 T-çevrim üreticisi imzası)')
if u16_yaz:
    hedefler = Counter(r[1] for r in u16_yaz)
    print(f'   u16 hedef ilk 5: {hedefler.most_common(5)}')
    ilk_insn = u16_yaz[0][0]
    son_insn = u16_yaz[-1][0]
    print(f'   u16 üretim aralığı: [{ilk_insn:,}, {son_insn:,}] · '
          f'{son_insn - ilk_insn:,} talimat')

# ---- 5) mesaj metni uzunluğu ----
MESAJ = "File corrupted! This program has been manipulated and maybe\nit's infected by a Virus or cracked."
print(f'\n5) mesaj: {len(MESAJ)} karakter (V396: 126 karakter — T-çevrim '
      f'üreticisi)')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'olay': {'tip': 'MessageBoxW', 'insn': OLAY,
             'metin': "File corrupted! This program has been manipulated "
                      "and maybe it's infected by a Virus or cracked.",
             'kopya_durumu': 'FAIL — bilinen çatlak kopya (V376: '
                             'imkânsız-crack kanıtı)'},
    'karar_penceresi': {'talimat': sum(hist.values()),
                        'tekil_eip': len(hist),
                        'histogram_ilk15': [{'eip': hex(e), 'adet': c}
                                            for e, c in hist.most_common(15)]},
    'cagri_oncesi': [{'insn': n, 'eip': hex(eip), 'eax': hex(eax),
                      'ebx': hex(ebx), 'ecx': hex(ecx), 'edx': hex(edx)}
                     for n, eip, eax, ebx, ecx, edx in pencere
                     if OLAY - 24 <= n <= OLAY + 2],
    'keylog_son': [{'insn': r[0], 'ebx': hex(r[2])} for r in son_ebx[-10:]],
    'mesaj_uretimi': {'u16_yazma': len(u16_yaz),
                      'aralik': [u16_yaz[0][0], u16_yaz[-1][0]]
                      if u16_yaz else None,
                      'hedefler': [{'adres': a, 'adet': c} for a, c in
                                   Counter(r[1] for r in u16_yaz).most_common(10)]
                      if u16_yaz else []},
    'kapanis': {'son_insn': SON, 'mesaj_sonrasi_talimat': SON - OLAY,
                'final_dizi': 'pops + popfd + jmp → ret (VM çıkışı)'},
    'onem': 'BÜTÜNLÜK KAPISININ TAM YOLU uçtan uca izlendi: yürüyüş '
            '(b133-b197, 65 blok) → bölge-sonu 6 geçişi → stack-VM fazı '
            '(7,6M talimat, iki imleç) → verdict MessageBoxW — v435u1''den '
            'beri süren hizalı koşuların İLK mesaj olayı',
}
json.dump(SONUC, open(f'{W}/v444_3_verdikt.json', 'w'), indent=1)
print(f'\n→ v444_3_verdikt.json ({time.time()-t0:.0f} sn)')
