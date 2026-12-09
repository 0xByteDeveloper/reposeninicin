#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-2: VERDİKT ANAHTAR SOY ANALİZİ — EBX evrim ağacı.

V445-3 tabanı: stack-VM fazında 182.867 EBX değişimi · 21.304 tekil değer
· en sık değerler 127'şer tekrar (döngüsel) · son yaklaşım
0xbe46cd03 → 4 → 3 → 2 → 1 → 0 (geri-sayım).

BU BETİK (keylog'dan — 473.583 kayıt):
  1) stack-VM penceresindeki EBX dizisi ve XOR-soy zinciri:
     delta_i = EBX_i ⊕ EBX_{i-1} — her yeni anahtar öncekinin TÜMLEYENİ
     değil, XOR-birikimi (V446-1: xor ebx, eax/ecx güncellemeleri);
  2) DÖNGÜ YAPISI: 127-tekrarlı değerlerin konumları → periyot ölçümü
     (döngü uzunluğu, döngü içi değer kümesi);
  3) SINIF ANALİZİ: değer sınıfları (0xef… ailesi · imaj adresleri ·
     küçük tam sayılar · diğer) ve sınıflar ARASI geçiş matrisi —
     'anahtar mı yoksa imleç mi' ayrımı;
  4) GERİ-SAYIM SOYU: 0xbe46cd03 değerinin atası — son N değişimin
     XOR-geriizlemesi (0xbe46cd07 → 0xbe46cd03: fark 0x4!);
  5) 0xbe46cd03 → 4 geçişi: anahtarın geri-sayım başlatıcısına nasıl
     dönüştüğü (aradaki talimatlar izden).

Çıktı: v446_2_anahtar_soy.json
"""
import json
import time
from collections import Counter, defaultdict

W = '/home/z/my-project/work/v393'
t0 = time.time()

kl = json.load(open(f'{W}/v445u1_keylog.json'))
print(f'keylog: {len(kl):,} kayıt')

# ---- 1) stack-VM penceresi EBX dizisi ----
BAS, SON = 120_400_000, 128_141_570
dizi = [(n, e, v) for (n, e, v, *_r) in kl if BAS <= n <= SON]
print(f'1) pencere [{BAS:,}, {SON:,}]: {len(dizi):,} EBX kaydı')

# ardışık değişim dizisi (her kayıt zaten bir değişim)
ebxs = [v for (_n, _e, v) in dizi]
insnler = [n for (n, _e, v) in dizi]
eipler = [e for (n, e, v) in dizi]

# ---- 2) XOR-soy zinciri ----
deltalar = [ebxs[i] ^ ebxs[i - 1] for i in range(1, len(ebxs))]
delta_sayac = Counter(deltalar)
print(f'2) XOR-soy: {len(deltalar):,} delta · tekil {len(delta_sayac):,} '
      f'· en sık: {[(hex(d), c) for d, c in delta_sayac.most_common(6)]}')

# delta = değişim büyüklüğü dağılımı (Hamming ağırlığı)
def hamming(x):
    return bin(x).count('1')

h_ist = Counter(hamming(d) for d in deltalar)
print(f'   Hamming ağırlık dağılımı (top): {sorted(h_ist.items())[:10]}')

# ---- 3) döngü yapısı: 127-tekrarlı değerler ----
tekrar = Counter(ebxs)
coklu = [(v, c) for v, c in tekrar.most_common(30)]
# en sık değerin konumları → periyot
def periyot_olc(deger):
    konum = [i for i, v in enumerate(ebxs) if v == deger]
    farklar = [konum[i] - konum[i - 1] for i in range(1, len(konum))]
    return konum, farklar

hedef_deger = coklu[0][0]
konum, farklar = periyot_olc(hedef_deger)
periyot_ist = Counter(farklar)
print(f'3) döngü: 0x{hedef_deger:08x} {len(konum)} kez · '
      f'konum farkı top: {periyot_ist.most_common(5)}')

# döngü-içi değer kümesi: ilk periyot diliminde kaç tekil değer
if len(farklar) > 2:
    p = farklar[0]
    dilim = ebxs[konum[0]:konum[0] + p]
    print(f'   ilk periyot ({p} kayıt): {len(set(dilim))} tekil değer')

# ---- 4) değer sınıfları ----
def sinif(v):
    if 0x10000000 <= v < 0x10c00000:
        return 'imaj-adres'
    if 0xef000000 <= v < 0xf0000000:
        return '0xef-ailesi'
    if v < 0x100:
        return 'küçük'
    if v < 0x10000:
        return 'orta'
    return 'diğer'

sinif_ist = Counter(sinif(v) for v in ebxs)
gecis = defaultdict(Counter)
for i in range(1, len(ebxs)):
    gecis[sinif(ebxs[i - 1])][sinif(ebxs[i])] += 1
print(f'4) sınıf dağılımı: {dict(sinif_ist)}')
print('   geçiş matrisi:')
for k, c in gecis.items():
    print(f'     {k:12s} → {dict(c)}')

# ---- 5) geri-sayım soyu ----
# son 40 değerin soyu + 0xbe46cd03'ün ilk görünümü
son40 = dizi[-40:]
be46 = [i for i, v in enumerate(ebxs) if v == 0xbe46cd03]
be46_7 = [i for i, v in enumerate(ebxs) if v == 0xbe46cd07]
print(f'5) geri-sayım soyu:')
print('   son 14 EBX:',
      [f'#{n}:{v:#x}' for (n, _e, v) in son40[-14:]])
print(f'   0xbe46cd03 görülme: {len(be46)} · 0xbe46cd07: {len(be46_7)}')

# 0xbe46cd03'ün DOĞUŞ anı: ilk/son görünümünden önceki 5 değer
if be46:
    i = be46[-1]
    print(f'   son doğum @ kayıt {i} (insn {insnler[i]:,}): önceki 6:')
    for j in range(max(0, i - 6), min(len(ebxs), i + 3)):
        isaret = ' <<<' if j == i else ''
        print(f'     [{j}] insn {insnler[j]:,} · eip 0x{eipler[j]:08x} · '
              f'ebx 0x{ebxs[j]:08x}{isaret}')

# 4 → 3 → 2 → 1 → 0 bölümü: hangi talimatlar
dort = [i for i, v in enumerate(ebxs) if v == 4 and i > len(ebxs) - 60]
if dort:
    i = dort[-1]
    print(f'   EBX=4 @ kayıt {i} (insn {insnler[i]:,}) — geri-sayım talimatları:')
    for j in range(max(0, i - 2), min(len(ebxs), i + 12)):
        print(f'     [{j}] insn {insnler[j]:,} · eip 0x{eipler[j]:08x} · '
              f'ebx 0x{ebxs[j]:08x}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'pencere': [BAS, SON],
    'kayit': len(dizi),
    'degisim': len(deltalar),
    'tekil_deger': len(tekrar),
    'delta_tekil': len(delta_sayac),
    'delta_en_sik': [(hex(d), c) for d, c in delta_sayac.most_common(10)],
    'hamming_dagilimi': {str(k): v for k, v in sorted(h_ist.items())},
    'dongu': {
        'hedef': hex(hedef_deger),
        'tekrar': len(konum),
        'konum_farki_top': [(k, v) for k, v in periyot_ist.most_common(8)],
        'periyot_tekil_deger': (len(set(ebxs[konum[0]:konum[0] + farklar[0]]))
                                if len(farklar) else None),
    },
    'sinif_dagilimi': dict(sinif_ist),
    'gecis_matrisi': {k: dict(v) for k, v in gecis.items()},
    'geri_sayim_sonu': [
        {'insn': n, 'eip': hex(e), 'ebx': hex(v)} for (n, e, v) in son40[-14:]],
    'be46cd03_dogum': {
        'gorulme': len(be46),
        'son_dogum_cevresi': [
            {'insn': insnler[j], 'eip': hex(eipler[j]), 'ebx': hex(ebxs[j])}
            for j in range(max(0, (be46[-1] if be46 else 0) - 6),
                           min(len(ebxs), (be46[-1] if be46 else 0) + 3))],
    },
}
json.dump(SONUC, open(f'{W}/v446_2_anahtar_soy.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v446_2_anahtar_soy.json')
