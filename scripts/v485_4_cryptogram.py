#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V485 · İş-1b — CRYPTOGRAM ÇÖZÜCÜ (monoalfabetik ikame F, pozisyon-bağımsız).
Kanıt: tekrarlanan düzmetin parçaları (0x10181664 +180/+200, 0x101817b8 +0/+194)
farklı CYCLE hizalarında BİREBİR aynı baytlar → dönen-XOR ölür, sabit ikame kalır.
Yöntem:
  1) desen-imzası (pattern signature) ile güçlü çapalar: tekrar-zengin sözlük
     kelimeleri bölgede eş-imza pencere araması
  2) F oylama/konsensüs + injektivite
  3) kısmi-F ile zayıf kelimelerin eşleşmesi → sabit nokta
  4) tam bölge çözümü + kullanıcı 15 + okunabilirlik doğrulaması
"""
import re, json
from collections import defaultdict, Counter

DLL = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
data = open(DLL, 'rb').read()
DVA, DRAW = 0x1017a000, 0xaade00
BOLGE = data[DRAW:DRAW+0xd000]          # aile bölgesi (VA 0x1017a000-0x10187000)

SOZ_HAM = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]
SOZ = sorted(set(SOZ_HAM))

def imza(seq):
    """ilk-geçiş indeks imzası: 'ntdll' -> (0,1,2,3,3)"""
    goster, sonuc = {}, []
    for x in seq:
        if x not in goster: goster[x] = len(goster)
        sonuc.append(goster[x])
    return tuple(sonuc)

def imza_eslesme(pencere_bas, w, w_sig):
    """region[bas:bas+len(w)] imzası w_sig ile birebir mi (erken kırılmalı)"""
    goster = {}
    for j, c in enumerate(w):
        b = BOLGE[pencere_bas+j]
        if b in goster:
            if goster[b] != w_sig[j]: return False
        else:
            goster[b] = w_sig[j]
        # ters yön: aynı imza indeksi iki farklı bayta değil
    # imza eşitliği çift yönlü: w içindeki aynı harf aynı bayt, farklı harf farklı bayt
    return True

def desen_tara(w):
    """desen-imzası birebir uyan tüm konumlar (F'den bağımsız, kendi-içi bijeksiyon)"""
    w_sig = imza(w)
    L = len(w)
    yerler = []
    for i in range(len(BOLGE) - L + 1):
        goster = {}
        ok = True
        for j in range(L):
            b = BOLGE[i+j]
            if b in goster:
                if goster[b] != w_sig[j]: ok = False; break
            else:
                goster[b] = w_sig[j]
        if ok:
            # ters bijeksiyon: w'de aynı harf → aynı bayt (üstte); farklı harf → farklı bayt:
            # w_sig aynı indeksli iki harf aynı bayta düşmemeli — kontrol:
            bayt2harf = {}
            for j, c in enumerate(w):
                b = BOLGE[i+j]
                if b in bayt2harf:
                    if bayt2harf[b] != c: ok = False; break
                else:
                    bayt2harf[b] = c
                if w_sig.count(w_sig[j]) > 1 and BOLGE[i:i+L].count(b) > 1:
                    pass
            if ok: yerler.append(i)
    return yerler

# --- 1) güçlü çapalar: tekrar-zengin + uzun kelimeler ---
guv_tablo = []
for w in SOZ:
    tekrar = len(w) - len(set(w))
    guv = tekrar*3 + len(w)
    guv_tablo.append((guv, w))
guv_tablo.sort(reverse=True)
print("[1] en güçlü 25 desen adayı (tekrar×3+uzunluk):")
for g, w in guv_tablo[:25]: print(f"    {g:3d}  {w!r}")

# --- 2) desen taraması: tekrar>=4 veya (tekrar>=2 ve uzunluk>=10) veya uzunluk>=24 ---
F = {}          # bayt -> harf
Fr = {}         # harf -> bayt
aday_ciftler = defaultdict(Counter)   # (bayt, harf) -> destek
kabul_tablo = []
taranan = 0
for guv, w in guv_tablo:
    tekrar = len(w) - len(set(w))
    if not (tekrar >= 4 or (tekrar >= 2 and len(w) >= 10) or len(w) >= 24):
        continue
    yerler = desen_tara(w)
    taranan += 1
    if yerler:
        print(f"    → {w!r}: {len(yerler)} yer ({[hex(DVA+i) for i in yerler[:5]]})")
    for i in yerler:
        for j, c in enumerate(w):
            aday_ciftler[BOLGE[i+j]][c] += 1

# konsensüs: her bayt için en çok desteklenen harf; çelişki → destek sırasıyla
print(f"\n[2] taranan kelime: {taranan} · aday bayt: {len(aday_ciftler)}")
for b, sayac in sorted(aday_ciftler.items(), key=lambda kv: -sum(kv[1].values())):
    eniyi, oy = sayac.most_common(1)[0]
    toplam = sum(sayac.values())
    print(f"    bayt {b:02x}: {eniyi!r} ({oy}/{toplam})")
    if oy >= 2 or (oy == 1 and toplam == 1):
        if b in F and F[b] != eniyi:
            print(f"      ÇELİŞKİ: {b:02x} önce {F[b]!r} şimdi {eniyi!r}")
        else:
            F[b] = eniyi; Fr[eniyi] = b

print(f"\n[3] F (desen-konsensüs): {len(F)} giriş")
for b in sorted(F): print(f"    {b:02x} → {F[b]!r}")
json.dump({'F': {f'{b:02x}': c for b, c in F.items()},
           'aday_ciftler': {f'{b:02x}': dict(s) for b, s in aday_ciftler.items()}},
          open('/home/z/my-project/scripts/v485_4_F_aday.json', 'w'), indent=1)
print("kaydedildi: v485_4_F_aday.json")
