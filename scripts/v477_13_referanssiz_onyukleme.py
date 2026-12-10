#!/usr/bin/env python3
# -*- coding: utf-8:utf-8
"""V477-13: H4-2b (l) — REFERANSSIZ önyükleme + NİHAİ ölçüm.

  1) Önyükleme (yalnız paketli dosya): .Okv'deki DÜZMETİN CRT grubu
     (GetProcessWindowStation… MessageBoxA — dosyanın KENDİ içeriği)
     + kayıt dizisi blob'ları → K[0..24] çapraz-tutarlılıkla.
  2) İstatistiksel uzatma: K[25+] — uzun isimlerin konum baytlarının
     isim-karakter-kümesi geçerliliğiyle tek çözüm.
  3) DLL grubu başlıkları: dw1 alanı (grup ilk kaydı) → DLL isimleri.
  4) NİHAİ Ö64 ölçümü (düzeltilmiş referansla).
"""
import json
import re
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import iat_slot_tablosu

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)
b9 = [x for x in pak_pe.bolumler if x.ad == '.]9M'][0]
ham = pak_veri[b9.ham:b9.ham + b9.rsz]
OKV_LO, OKV_HI = 0xe8000, 0xe8000 + 0x9e5cdc
B9_LO, B9_HI = b9.va, b9.va + b9.rsz

# ── kayıt dizisi
kayitlar = []
i = 0
while i < len(ham) - 12:
    T = struct.unpack_from('<I', ham, i + 8)[0]
    dw2 = struct.unpack_from('<I', ham, i + 4)[0]
    dw1 = struct.unpack_from('<I', ham, i)[0]
    if OKV_LO <= T < OKV_HI and B9_LO <= dw2 < B9_HI:
        kayitlar.append({'konum': B9_LO + i, 'dw1': dw1, 'dw2': dw2, 'T': T})
        i += 12
    else:
        i += 1
print(f"kayıt: {len(kayitlar)} · tekil T: {len({k['T'] for k in kayitlar})}")

# ── 1) REFERANSSIZ önyükleme: paketli dosyadaki düzmetin isimler
okv = bytes(akislar[0xe8000])
duzmetinler = set()
for m in re.finditer(rb'([A-Za-z_][A-Za-z0-9_@]{5,40})\x00', okv):
    duzmetinler.add(m.group(1))
# .]9M ham: düzmetin DLL adları (yeni import dizini) + hint/name kayıtları
dll_adlari = set()
for m in re.finditer(rb'(?i)([a-z0-9_\-\.]{3,40}\.dll)\x00', ham):
    dll_adlari.add(m.group(1))
for m in re.finditer(rb'\x00\x00([A-Za-z_?@][A-Za-z0-9_@<>\.\?]{4,40})\x00',
                     ham):
    duzmetinler.add(m.group(1))
print(f"paketli düzmetin: {len(duzmetinler)} isim + {len(dll_adlari)} DLL adı")

# aday K'ler: (kayıt, isim) çiftlerinden — dw2×isim VE dw1×dll-adı
K_oy = defaultdict(set)              # önek-12 → {(T, dw2, isim)} destek
for k in kayitlar:
    blob2 = ham[k['dw2'] - B9_LO:k['dw2'] - B9_LO + 32]
    for isim in duzmetinler:
        n = min(len(isim), len(blob2), 25)
        aday_K = bytes(blob2[j] ^ isim[j] for j in range(n))
        K_oy[aday_K[:12]].add((k['T'], k['dw2'], isim))
    if B9_LO <= k['dw1'] < B9_HI:
        blob1 = ham[k['dw1'] - B9_LO:k['dw1'] - B9_LO + 32]
        for dll in dll_adlari:
            n = min(len(dll), len(blob1), 25)
            aday_K = bytes(blob1[j] ^ dll[j] for j in range(n))
            K_oy[aday_K[:12]].add((k['T'], k['dw1'], dll))
# kazanıcı: ≥2 FARKLI isim VE ≥2 FARKLI blob (aynı blob'dan iki isim = sahte)
adaylar = []
for on_12, destek in K_oy.items():
    isimler = {i for _T, _d, i in destek}
    bloblar = {d for _T, d, _i in destek}
    if len(isimler) >= 2 and len(bloblar) >= 2:
        adaylar.append(on_12)
print(f"≥2-farklı-isim aday önek: {len(adaylar)}")


def temiz_sayisi(Kb):
    """Bu K ile toplam geçerli isim KARAKTERİ (min 4 uzunluk şartıyla)."""
    KAR = set(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@?$')
    toplam = 0
    for k in kayitlar:
        blob = ham[k['dw2'] - B9_LO:k['dw2'] - B9_LO + 24]
        n = 0
        ok = True
        for j, eb in enumerate(blob):
            p = eb ^ (Kb[j] if j < len(Kb) else 0)
            if p == 0:
                break
            if p not in KAR:
                ok = False
                break
            n += 1
        if ok and n >= 4:
            toplam += n
    return toplam


puanlar = [(temiz_sayisi(a), a) for a in adaylar]
puanlar.sort(reverse=True)
for p, a in puanlar[:5]:
    print(f"  aday {a.hex()} → {p} temiz çözüm")
en_iyi = puanlar[0][1] if puanlar else None
print(f"çapraz destekli K önek-12: {en_iyi.hex() if en_iyi else 'YOK'} "
      f"· temiz çözüm: {puanlar[0][0] if puanlar else 0}")
if en_iyi:
    for (T, dw2, isim) in list(K_oy[en_iyi])[:8]:
        print(f"   destek: T={hex(T)} blob={hex(dw2)} isim={isim.decode()}")

K = bytearray(en_iyi) if en_iyi else bytearray()

# ── kazananın destek çiftleriyle tam-uzunluk oylaması: K'yı çapa isim
#    uzunluklarına kadar uzat (api-ms-*.dll başlıkları 26-29 karakter!)
if en_iyi:
    from collections import Counter as _C
    destek = K_oy[en_iyi]
    konum_oylama = defaultdict(_C)
    for (T, blob_rva, isim) in destek:
        blob = ham[blob_rva - B9_LO:blob_rva - B9_LO + len(isim)]
        for j in range(min(len(isim), len(blob), 44)):
            konum_oylama[j][blob[j] ^ isim[j]] += 1
    genis = bytearray(K)
    for j in sorted(konum_oylama):
        if j < len(genis):
            continue
        deger, oy = konum_oylama[j].most_common(1)[0]
        if oy >= 2:                      # ≥2 çapa aynı değerde
            genis.append(deger)
        else:
            break
    print(f"çapa oylamasıyla K[{len(genis)}] (önyüklemeden): "
          f"{bytes(genis).hex()}")
    K = genis

# ── K = en yüksek skorlu aday (doğrudan); rafine yalnız UZATMADA
# (kazanıcı adayın konumları kanıtlıdır — yeniden tarama charset-
# eşitliklerinde yanılabilir: 'j'↔'A' gibi).


def coz(rva, Kb, maks=64):
    blob = ham[rva - B9_LO:rva - B9_LO + maks]
    out = bytearray()
    for j, eb in enumerate(blob):
        p = eb ^ (Kb[j] if j < len(Kb) else 0)
        if p == 0:
            return bytes(out), True
        if not (0x20 <= p < 0x7f):
            return bytes(out), False
        out.append(p)
    return bytes(out), False


# ── 2) istatistiksel uzatma (karakter kümesi geçerliliği)
KARAKTER = set(b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_@?$')
tur = 0
while len(K) < 56 and tur < 30:
    tur += 1
    aday_blobs = []
    for k in kayitlar:
        blob = ham[k['dw2'] - B9_LO:k['dw2'] - B9_LO + len(K) + 2]
        # şu anki K ile önek çözülebilir ve konum len(K) henüz NUL değil
        gecerli = True
        for j in range(len(K)):
            p = blob[j] ^ K[j]
            if p == 0:
                gecerli = False
                break
            if p not in KARAKTER:
                gecerli = False
                break
        if gecerli and len(blob) > len(K):
            aday_blobs.append(blob[len(K)])
    if len(aday_blobs) < 3:
        break
    # K[len(K)] = konum baytlarını EN ÇOK geçerli karaktere çeviren değer
    # (sahte kayıtlara dayanıklı: mutlak değil, enyüksek geçerlilik)
    en_iyi_skor, en_iyi_deger = -1, None
    for k_cand in range(256):
        skor = sum(1 for ab in aday_blobs if (ab ^ k_cand) in KARAKTER)
        if skor > en_iyi_skor:
            en_iyi_skor, en_iyi_deger = skor, k_cand
    oran = en_iyi_skor / len(aday_blobs)
    # kuyruk disiplini: TÜM aday baytlar geçerli karakter olmalı (sahte
    # kayıtların gürültüsü kuyruğu sürüklemesin — çapa-oylaması bitince)
    if oran >= 1.0 and len(aday_blobs) >= 2:
        K.append(en_iyi_deger)
    else:
        print(f"  uzatma konum {len(K)}: oran {oran:.2f} "
              f"({en_iyi_skor}/{len(aday_blobs)}) — dur")
        break
print(f"K[{len(K)}] (referanssız türetilmiş): {bytes(K).hex()}")

# ── 3) DLL grubu başlıkları (dw1) çözümü
dll_grup = {}
for k in kayitlar:
    if B9_LO <= k['dw1'] < B9_HI:
        ad, tk = coz(k['dw1'], K, 32)
        if tk and ad.endswith(b'.dll') or tk and ad.endswith(b'.DLL'):
            dll_grup[k['konum']] = ad.decode()
print(f"DLL grup başlığı: {len(dll_grup)}")
for kon, ad in list(dll_grup.items())[:20]:
    print(f"  {hex(kon)}: {ad}")

# ── 4) NİHAİ ölçüm
cozum = {k['T']: coz(k['dw2'], K)[0] for k in kayitlar}
temiz = {t: ad for t, ad in cozum.items() if ad and all(
    c in KARAKTER for c in ad)}

# düzeltilmiş referans
mt = orj_pe.metin_bolumu()
text = orj_veri[mt.ham:mt.ham + mt.rsz]
IAT = iat_slot_tablosu(orj_pe)
IB = 0x400000
hasat = json.load(open(f'{KOK}/out/v477/veri_hasadi.json'))
delta = {s['e8']: s for s in json.load(
    open(f'{KOK}/out/v477/terminal_delta.json'))}
duz_ref = {}
for r in hasat:
    e8 = int(r['e8'], 16)
    off = e8 - 0x1000
    adaylar = []
    for dlt, onc in ((-1, 1), (0, 2)):
        p = off + dlt
        if 0 <= p and p + 6 <= len(text) and text[p:p + 2] in (
                b'\xff\x15', b'\xff\x25'):
            va = struct.unpack_from('<I', text, p + 2)[0]
            if va - IB in IAT:
                adaylar.append((onc, IAT[va - IB]))
    adaylar.sort()
    duz_ref[r['e8']] = adaylar[0][1] if adaylar else r['api']

T_set = set(cozum)
api_T = defaultdict(Counter)
for r in hasat:
    for t, v in r['okv_okuma']:
        api_T[duz_ref[r['e8']]][int(t, 16)] += 1

dogru = yanlis = 0
hatalar = []
for r in hasat:
    if not r['okv_okuma']:
        continue
    s = delta.get(r['e8'])
    T = None
    if s and s.get('T'):
        T = int(s['T'], 16)
    if T is None:
        aday = [int(t, 16) for t, _v in r['okv_okuma'] if int(t, 16) in T_set]
        if len(aday) == 1:
            T = aday[0]
    if T is None:
        for t, _n in api_T[duz_ref[r['e8']]].most_common():
            if t in T_set:
                T = t
                break
    if T is None:
        continue
    a = cozum.get(T, b'').decode('ascii', 'replace')
    b = duz_ref[r['e8']].split('!')[-1]
    if a == b:
        dogru += 1
    else:
        yanlis += 1
        hatalar.append((r['e8'], b, a))
oran = 100 * dogru / max(1, dogru + yanlis)
print(f"\n═══ NİHAİ Ö64: {dogru}/{dogru + yanlis} = %{oran:.1f} ═══")
for e, b, a in hatalar[:8]:
    print(f"  HATA e8={e} {b} → {a!r}")

json.dump({
    'K_referanssiz': bytes(K).hex(),
    'K_boyut': len(K),
    'dll_gruplari': {hex(k): v for k, v in dll_grup.items()},
    'temiz_isim': {hex(t): a.decode() for t, a in temiz.items()},
    'nihai_olcum': {'dogru': dogru, 'yanlis': yanlis, 'oran': round(oran, 1)},
    'hatalar': hatalar,
}, open(f'{KOK}/out/v477/nihai_baglama.json', 'w'), indent=1,
    ensure_ascii=False)
print("JSON → out/v477/nihai_baglama.json")
