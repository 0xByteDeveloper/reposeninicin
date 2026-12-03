#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-2a: SEED AVI — "kalan ~516 tembel isim başka bir anahtarla mı şifreli?"

Hipotez (SING app-check dersinden — hash-as-key tasarımı): MOB'un OK-yolu,
el-sıkışma hash'ini sonraki aşamanın anahtarına karıştırıyor olabilir. Eğer
tembel-isim tablosu DLL içinde ama FARKLI bir SEED ile duruyorsa, o SEED
el-sıkışma sözleşme değerlerinden TÜRETİLEBİLİR olmalı.

Yöntem: aday-SEED uzayı (sözleşme değerlerinin kapalı-form bileşimleri:
xor/add/sub çiftleri, rol32, not, bswap, SBOX-CRC bölge-hash'leri) × tam
.retard1 taraması → ≥8 karakterlik kelime-benzeri çözülmeler.
DOĞRU SEED testi ~300+ isim üretir; yanlış SEED beklentisi küçük
(kalibrasyonla ölçülür). Kontrol: gerçek SEED ve SEED+1 ile kalibrasyon.

Sonuç iki yönlü: (a) isabet → ikinci tablo BULUNDU (yapısal sınır kırılır);
(b) sıfır isabet → 'tek tablo' modeli (Y95: isim listesi = 521 kayıtlık tek
tablo; tembel çözümleme OK-yolunda AYNI tablodan talep-üzerine) NİCEL
kanıtla kapanır.

V2 (vektörel hızlandırma): Aşama A tamamen numpy zincir-AND (8-bayt
yazdırılabilir önsüzgeç, uint8 güvenli karşılaştırma), Aşama B yalnızca
Aşama A'yı geçen ofsetlerde (~%0.033) saf-Python tam çözümleme.
"""
import json, re, itertools, struct, time
import numpy as np
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
KS = 84          # KDF akış uzunluğu (en uzun isim + pay)
KELIME = re.compile(r'^[A-Za-z][A-Za-z0-9_@.$#-]{7,}$')  # ≥8 karakter

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
for s in pe.sections:
    nm = s.Name.decode(errors='replace').rstrip('\x00')
    if nm == '.retard1':
        r1_rva, r1_off, r1_sz = s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData
IMG = np.frombuffer(data[r1_off:r1_off + r1_sz], dtype=np.uint8)
IMGB = data[r1_off:r1_off + r1_sz]        # Aşama B için bytes
N = len(IMG) - KS                          # geçerli pencere ofset sayısı
print(f".retard1: {r1_sz:,} bayt · VA {BASE + r1_rva:#x}+ · tarama penceresi {N:,}")

SBOX_OFF = r1_off + (0x10572628 - BASE - r1_rva)
SBOX = struct.unpack('<256I', data[SBOX_OFF:SBOX_OFF + 1024])


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


# ---------- KDF akışı: ks[j] = ((rol32(seed, j&31) & 0xFF) + j) & 0xFF ----------
_J = np.arange(KS)
_R = _J & 31
_ROL_BASE = ((SEED << _R) | (SEED >> ((32 - _R) & 31))) & M32  # kalibrasyon içi kullanılır


def key_stream(seed):
    rol = ((seed << _R) | (seed >> ((32 - _R) & 31))) & M32
    return (((rol & 0xFF) + _J) & 0xFF).astype(np.uint8)


# r=0 kenar durumu denetimi: seed>>0 = seed → x|x = x (doğru)
assert key_stream(SEED)[0] == (rol32(SEED, 0) & 0xFF)
assert key_stream(SEED)[33] == ((rol32(SEED, 1) & 0xFF) + 33) & 0xFF  # 33&31=1

# ---------- aday-SEED uzayı ----------
ATOM = {
    'hash_el_sikisma': 0xd7c7e520, 'hash_tilde': 0x28381adf,
    'ebx_hs': 0x8ab6b572, 'delta_ecx': 0xf36f0eea, 'k_keymix': 0x79d9bb98,
    'SEED_mob': 0x37a93a62, 'SEED_sing': 0x343c3dc2,
    'verdict_sabit': 0x5c454bb9, 'k_verdict': 0xf3faa6e0,
    'sbox_k3': 0xd3406c50, 'sbox_k2': 0xf974f27c, 'sbox_k_sing': 0x71847985,
    'tsc_depo': 0xffba7cda, 'akis_hs': 0x10615b63, 'akis_fail': 0x10b87f42,
    'vip_fail': 0x106da258, 'vip_host': 0x042bb869, 'hash_slot': 0x2f7104,
    'hash2_bolge': 0x10719ff1, 'ebp_hs': 0x10bca97f,
    'trampolin1': 0x1070aab2, 'trampolin2': 0x10bc5cd8,
    'mini_iat': 0x105cd000, 'anchor1': 0x1061a316, 'anchor4': 0x10bd0c74,
    'hash_run2': 0x08a768e0, 'hash_run3': 0x48adbcc6,
    'cmp_sing': 0x6a8864dd, 'hesaplanan_sing': 0x621019f2,
}


# SBOX-CRC bölge-hash'leri (el-sıkışma algoritması — v391_2 formülü)
def sbox_crc(bolge_bytes):
    h = 0
    s0 = SBOX[0]
    for bayt in bolge_bytes:
        h = (((h >> 8) ^ SBOX[(bayt ^ h) & 0xFF]) ^ s0) & 0xFFFFFFFF
    return h


def va2off_r1(va):
    return r1_off + (va - BASE - r1_rva)


bolgeler = {
    'crc_hash2_1653': sbox_crc(data[va2off_r1(0x10719ff1):va2off_r1(0x10719ff1) + 1653]),
    'crc_fail_akis_512': sbox_crc(data[va2off_r1(0x10b87f42):va2off_r1(0x10b87f42) + 512]),
    'crc_hs_akis_512': sbox_crc(data[va2off_r1(0x10615b63):va2off_r1(0x10615b63) + 512]),
    'crc_rezerv_bas_512': sbox_crc(data[va2off_r1(0x10782736):va2off_r1(0x10782736) + 512]),
    'crc_term_ciftlik_512': sbox_crc(data[va2off_r1(0x10bf9709):va2off_r1(0x10bf9709) + 512]),
}
ATOM.update(bolgeler)
print(f"atom değerler: {len(ATOM)} (5'i bölge-SBOX-CRC hash'i)")

adaylar = {}
for ad, v in ATOM.items():
    adaylar[f'{ad}'] = v
    adaylar[f'~{ad}'] = (~v) & M32
    adaylar[f'bswap({ad})'] = struct.unpack('<I', struct.pack('>I', v))[0]
    for r in range(1, 32):
        adaylar[f'rol{r}({ad})'] = rol32(v, r)
for (a1, v1), (a2, v2) in itertools.combinations(ATOM.items(), 2):
    adaylar[f'{a1}^{a2}'] = v1 ^ v2
    adaylar[f'{a1}+{a2}'] = (v1 + v2) & M32
    adaylar[f'{a1}-{a2}'] = (v1 - v2) & M32
adaylar = {k: v for k, v in adaylar.items() if v != 0}
print(f"aday-SEED uzayı: {len(adaylar):,} aday")


# ---------- vektörel süzgeç ----------
def stage_a(ks, k=8):
    """İlk k=8 baytın tamamı yazdırılabilir (0x21..0x7E) ofsetler — numpy AND."""
    x = IMG[0:N] ^ ks[0]
    m = (x >= 0x21) & (x <= 0x7E)
    for j in range(1, k):
        x = IMG[j:N + j] ^ ks[j]
        m &= (x >= 0x21)
        m &= (x <= 0x7E)
    return m


def stage_b(idx, ksb, min_uzunluk=8):
    """Aşama A'yı geçen ofsetlerde tam çözümleme: NUL-biter + kelime-regex."""
    out = []
    for i in idx:
        i = int(i)
        dl = bytearray()
        for j in range(KS):
            d = ksb[j] ^ IMGB[i + j]
            if d == 0:
                if len(dl) >= min_uzunluk:
                    s = dl.decode('latin-1')
                    if KELIME.match(s):
                        out.append((i, s))
                break
            if not (0x20 < d < 0x7f):
                break
            dl.append(d)
    return out


def kelime_say(seed):
    ks = key_stream(seed)
    ksb = bytes(ks)
    idx = np.nonzero(stage_a(ks))[0]
    return stage_b(idx, ksb)


# ---------- kalibrasyon ----------
print("\nKALİBRASYON:")
t0 = time.time()
kal = {}
for etiket, s in (('DOĞRU SEED', SEED), ('SEED+1', SEED + 1),
                  ('SEED^0x55', SEED ^ 0x55), ('sifir', 0), ('bir', 1)):
    r = kelime_say(s)
    kal[etiket] = len(r)
    print(f"  {etiket:12s} {s:#010x}: {len(r):4d} kelime-benzeri ≥8 · örnek: {r[:3]}")
print(f"  (süre {time.time()-t0:.1f} sn)")

# ---------- tarama ----------
print(f"\nTARAMA: {len(adaylar):,} aday × .retard1 ({r1_sz/1e6:.1f}MB)...")
t0 = time.time()
guclu, zayif = [], []
for i, (ad, s) in enumerate(adaylar.items()):
    r = kelime_say(s)
    if len(r) >= 5:
        guclu.append((ad, s, len(r), [x[1] for x in r[:8]]))
    elif len(r) >= 2:
        zayif.append((ad, s, len(r), [x[1] for x in r[:4]]))
    if (i + 1) % 500 == 0:
        print(f"  ...{i+1:,}/{len(adaylar):,} · güçlü(≥5): {len(guclu)} · zayıf(2-4): {len(zayif)} · {time.time()-t0:.0f} sn")

print(f"\nSONUÇ ({time.time()-t0:.0f} sn): {len(adaylar):,} aday tarandı")
print(f"  GÜÇLÜ isabet (≥5 kelime): {len(guclu)}")
for ad, s, n, ornek in guclu[:20]:
    print(f"    {ad} = {s:#010x}: {n} adet → {ornek[:5]}")
print(f"  ZAYIF isabet (2-4 kelime): {len(zayif)}")
for ad, s, n, ornek in zayif[:10]:
    print(f"    {ad} = {s:#010x}: {n} adet → {ornek}")

json.dump({'aday_sayisi': len(adaylar),
           'kalibrasyon': kal,
           'esik': {'guclu': 5, 'zayif': 2},
           'guclu_isabetler': [{'aday': ad, 'seed': hex(s), 'sayi': n, 'ornek': o}
                               for ad, s, n, o in guclu],
           'zayif_isabetler': [{'aday': ad, 'seed': hex(s), 'sayi': n, 'ornek': o}
                               for ad, s, n, o in zayif]},
          open('/home/z/my-project/work/v380/v393_2a_seed_avi.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v393_2a_seed_avi.json")
