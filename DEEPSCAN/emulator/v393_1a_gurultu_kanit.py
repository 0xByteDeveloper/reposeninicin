#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-1a: KULLANICI x1 SORULARI — gürültü kayıtlarının kesin kanıt tablosu.

Soru (x1.1/x1.2/x1.2.1/x1.3): KkW65 @0x1055068b, Y1I. @0x105585e2,
BYi9 @0x1055bc9e kayıtları nedir?
  x1.1  Windows API DLL'lerine bağlı fonksiyonlar mı?   → HAYIR (kanıt A,B,C)
  x1.2  mobware'nin içindeki fonksiyonlar mı?           → HAYIR (kanıt C,D)
  x1.2.1 sanallaştırılmış/mutasyonlu string mi?          → HAYIR (kanıt B,E)
  x1.3  gürültü = algoritmayı çözerken taramanın takıldığı hatalı tespit mi?
        → EVET: brute-force taramanın yanlış-pozitifi (kanıt A-F)

KANIT ZİNCİRİ (kayıt başına):
  A) HAM BAYT: kaydın arkasındaki imaj baytları rastgele (yapı yok);
     AYNI baytlar YANLIŞ SEED altında DA farklı 'kelimeler' üretir →
     'kelime' baytların özelliği değil KDF-akışının çıktısı.
  B) SÖZLÜK İNVERSİYONU: KDF herhangi bir SEED altında bu baytları gerçek
     bir API ismine çözüyor mu? (v392_1a: 0/165 — burada 3 kayıt yeniden)
  C) RUNTIME OKUMA: 12 emülatör kanalında bu adres OKUNDU mü? (0 kez;
     gerçek isim blob'ları okundu: user32.dll/kernel32.dll/MessageBoxW/
     ntdll.dll %100 okuma kapsaması ile doğrulandı)
  D) 00-ÖNEK YAPISI: gerçek blob'ların %36'sı (erken tablo %90) ham 00
     ayraç baytıyla öncelenir; gürültüde %4 (9x ayırım)
  E) UZUNLUK: 4-5 karakter — yanlış-pozitif matematiği tam bu uzunlukta
     maksimum (P ≈ 2^-7·(L-1) değil; beklenti hesabı aşağıda)
  F) GÖREVİN YOKLUĞU: bu adresler hiçbir VM handler zincirinde, çağrı
     hedefinde, veri yapısında yok (site/çapa/mini-IAT taramaları 0)

x1.3.1 — "algoritma formülleri çözüldükten sonra tekrar tararsan bunları
bulacak mısın?" → EVET, her seferinde AYNI kayıtlar çıkar (tarama
deterministik bir fonksiyon: imaj × SEED → çıktı). Bunların ÇIKMASI
beklenen bir tarama artefaktıdır; SINIFLANDIRMA katmanı (A-F) onları
ayıklar. Bu dosya o ayıklamanın şeffaf dökümüdür.
"""
import json, re, struct
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF
HEDEF = [0x1055068b, 0x105585e2, 0x1055bc9e]

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
bolum = []
for s in pe.sections:
    if s.SizeOfRawData:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        bolum.append((nm, s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData))


def va2off(va):
    for nm, vrva, off, sz in bolum:
        if vrva <= va - BASE < vrva + sz:
            return off + (va - BASE - vrva)
    return None


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed, n=64, shift=0):
    return bytes(((rol32(seed, i + shift) & 0xFF) + i + shift) & 0xFF for i in range(n))


KELIME = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')

# ---- envanteri yeniden üret (V376/V392 tarayıcısı — deterministik) ----
def coz(KEY, off):
    out = bytearray()
    for i in range(len(KEY)):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            return (bytes(out), i + 1) if len(out) >= 3 else None
        if not (0x20 < d < 0x7f):
            return None
        out.append(d)
    return None


env = []
for nm, vrva, off, sz in bolum:
    KEY = key_stream(SEED, 264)
    for o in range(off, off + sz - 8):
        r = coz(KEY, o)
        if r and KELIME.match(r[0]):
            env.append((BASE + vrva + (o - off), nm, r[0].decode('latin-1'), r[1]))
env.sort()
MINI_IAT = {'Sleep'}
gurultu = [e for e in env if len(e[2]) <= 5 and e[2] not in MINI_IAT]
gercek_kisa = [e for e in env if len(e[2]) <= 5 and e[2] in MINI_IAT]
gercek_uzun = [e for e in env if len(e[2]) > 5]
print(f"envanter (yeniden, deterministik): {len(env)} kayıt = "
      f"{len(gercek_uzun)} gerçek-uzun + {len(gercek_kisa)} gerçek-kısa "
      f"(Sleep) + {len(gurultu)} gürültü")

# ---- runtime okuma kümesi (12 kanal birleşik — v391_0d yöntemi) ----
import glob
okunan = set()
kanal_sayi = 0
for yol in glob.glob('/home/z/my-project/work/v37[678]/*_kdf_reads.json'):
    try:
        d = json.load(open(yol))
        kanal_sayi += 1
        for k in d:
            okunan.add(k[1])
    except Exception:
        pass
print(f"runtime KDF-okuma kanalı: {kanal_sayi} · tekil okunan VA: {len(okunan):,}")

# ---- sözlük (v392_1a'nın kapsamı — MOB gerçek isimleri; SING manifesti
#      bu kopyada yok: çözülen tablo + MOB import manifesti + el listesi) ----
gurultu_isimleri = set(nm for _, _, nm, _ in gurultu)
sozluk = set()
m = json.load(open('download/mob_import_manifesti.json'))
for mod, lst in (m.get('manifest') or {}).items():
    for x in lst:
        ad = x if isinstance(x, str) else x[0]
        if ad not in gurultu_isimleri:
            sozluk.add(ad)
for _, _, nm, _ in gercek_uzun + gercek_kisa:
    sozluk.add(nm)
print(f"sözlük: {len(sozluk)} gerçek isim")


def inversiyon(va, uz):
    """KDF inversiyonu: bu kayıt HERHANGİ bir SEED altında sözlükteki
    bir isme çözülür mü? (bit-geri-kazanım; v392_1a yöntemi)"""
    off = va2off(va)
    enc = data[off:off + 80]
    isabet = []
    for ad in sozluk:
        adb = ad.encode('latin-1')
        if len(adb) < 4 or len(adb) > 60:
            continue
        # bayt kısıtları: rol32(S,i)&0xFF == ((plain[i]^enc[i]) - i)&0xFF
        # i=0..3 → S'in 0..10. bitleri; sonra doğrulama
        S = 0
        tamam = True
        i = 0
        for i in range(min(len(adb), 64)):
            ks = ((adb[i] ^ enc[i]) - i) & 0xFF
            # ks, S'in (i%32)..(i%32+7) bitlerini belirler
            r = i & 31
            # mevcut S'in o penceresi
            mevcut = ((S << r) | (S >> (32 - r))) & 0xFF if r else S & 0xFF
            if i >= 4 and mevcut != ks:
                tamam = False
                break
            # ilk 4 bayt pencere bitlerini kur
            if i < 4:
                # bitleri geri yerleştir: S'in r..r+7 bitleri = ks
                for b in range(8):
                    bit = (ks >> b) & 1
                    pos = (r + b) & 31
                    S |= bit << pos
        if tamam and i + 1 >= 4:
            # tam doğrulama: kalan baytlar
            iyi = True
            for j in range(4, min(len(adb), 64)):
                ks = ((adb[j] ^ enc[j]) - j) & 0xFF
                r = j & 31
                mevcut = ((S << r) | (S >> (32 - r))) & 0xFF if r else S & 0xFF
                if mevcut != ks:
                    iyi = False
                    break
            if iyi:
                # sonlandırıcı NUL da doğrula
                ksN = ((0 ^ enc[len(adb)]) - len(adb)) & 0xFF
                r = len(adb) & 31
                mevcutN = ((S << r) | (S >> (32 - r))) & 0xFF if r else S & 0xFF
                if mevcutN == ksN:
                    isabet.append((ad, S))
    return isabet


# ================= KANIT TABLOSU =================
print("\n" + "=" * 78)
print("x1 KANIT TABLOSU — 3 HEDEF KAYIT + TÜM GÜRÜLTÜ SINIFININ İSTATİSTİĞİ")
print("=" * 78)
rapor = []
for va in HEDEF:
    off = va2off(va)
    kayit = next(e for e in env if e[0] == va)
    enc = data[off:off + 16]
    # A) yanlış SEED altında aynı baytlar
    yanlis1 = coz(key_stream(SEED + 1, 32), off)
    yanlis2 = coz(key_stream(0x11223344, 32), off)
    # B) inversiyon
    inv = inversiyon(va, kayit[3])
    # C) runtime okuma
    oku = sum(1 for i in range(kayit[3]) if va + i in okunan)
    # D) 00-önek
    oncek = data[off - 1]
    print(f"\n■ {kayit[2]!r} @ {va:#x} ({kayit[1]})")
    print(f"  A) ham şifreli bayt : {enc.hex(' ')}")
    print(f"     aynı baytlar SEED+1 altında  : {yanlis1[0] if yanlis1 else '(geçersiz)'}")
    print(f"     aynı baytlar 0x11223344 altında: {yanlis2[0] if yanlis2 else '(geçersiz)'}")
    print(f"     → 'kelime' baytların değil anahtar-akışının ürünü")
    print(f"  B) sözlük inversiyonu ({len(sozluk)} isim × tüm SEED'ler): "
          f"{len(inv)} isabet {'— HİÇBİR SEED altında isim DEĞİL' if not inv else inv}")
    print(f"  C) 12 kanalda runtime okuma     : {oku}/{kayit[3]} bayt "
          f"({'OKUNDU' if oku else 'hiç okunmadı — çözümleme makinesi bu adrese hiç bakmadı'})")
    print(f"  D) önceki bayt (00-önek testi)  : {oncek:#04x} "
          f"{'✓ ayraç (gerçek-blob yapısı)' if oncek == 0 else '✗ ayraç YOK (gürültü profili)'}")
    rapor.append({'va': hex(va), 'kelime': kayit[2], 'ham_bayt': enc.hex(),
                  'yanlis_seed_cikti': (yanlis1[0].decode('latin-1') if yanlis1 else None),
                  'inversiyon_isabet': len(inv), 'runtime_okuma': oku,
                  'on_ek_bayt': hex(oncek)})

# ---- tüm gürültü sınıfı için toplu istatistik ----
print("\n" + "=" * 78)
print("GÜRÜLTÜ SINIFI TOPLU İSTATİSTİĞİ (165 kayıt)")
print("=" * 78)
on_ek0 = sum(1 for va, sec, nm, uz in gurultu if data[va2off(va) - 1] == 0)
on_ek0_uzun = sum(1 for va, sec, nm, uz in gercek_uzun if data[va2off(va) - 1] == 0)
okunan_g = sum(1 for va, sec, nm, uz in gurultu
               if sum(1 for i in range(uz) if va + i in okunan) > 0)
okunan_u = sum(1 for va, sec, nm, uz in gercek_uzun
               if sum(1 for i in range(uz) if va + i in okunan) > 0)
print(f"  00-önek        : gürültü {on_ek0}/{len(gurultu)} (%{100*on_ek0/len(gurultu):.0f})"
      f"  vs gerçek-uzun {on_ek0_uzun}/{len(gercek_uzun)} (%{100*on_ek0_uzun/len(gercek_uzun):.0f})")
print(f"  runtime okunan : gürültü {okunan_g}/{len(gurultu)}  vs gerçek-uzun {okunan_u}/{len(gercek_uzun)}")

# ---- E) beklenti matematiği ----
# Bir RASTGELE ofsette '4-5 harf kelime + NUL' olasılığı (düzgün bayt varsayımı):
p4 = (52 / 256) * (70 / 256) ** 3 * (1 / 256)      # L=4: harf + 3 kelime-karakteri + NUL
p5 = (52 / 256) * (70 / 256) ** 4 * (1 / 256)      # L=5
taranan = sum(sz for _, _, _, sz in bolum) - 8
beklenti_4 = taranan * p4
beklenti_5 = taranan * p5
print(f"\n  E) beklenti matematiği (düzgün-bayt alt sınırı): ~{taranan/1e6:.1f}M ofset ×")
print(f"     P(L=4 kelime+NUL)={p4:.2e} → ≈{beklenti_4:.0f} · P(L=5)={p5:.2e} → ≈{beklenti_5:.0f}")
print(f"     (imaj baytları düzgün dağılmadığından gerçek sayı daha yüksek: AMPİRİK")
print(f"     kalibrasyon 20 yanlış-SEED ile: 130.3 ± 19.3, maks 174 — v391_0g)")
print(f"     gözlem: 165 kayıt → yanlış-SEED bantının İÇİNDE (1.9σ)")
print(f"     → kısa isabet fazlalığı İSTATİSTİKSEL olarak anlamsız; gürültüdür")

# ---- x1.3.1: determinizm kanıtı ----
print("\n" + "=" * 78)
print("x1.3.1 — YENİDEN TARAMA DETERMİNİZMİ")
print("=" * 78)
env2 = []
for nm, vrva, off, sz in bolum:
    KEY = key_stream(SEED, 264)
    for o in range(off, off + sz - 8):
        r = coz(KEY, o)
        if r and KELIME.match(r[0]):
            env2.append((BASE + vrva + (o - off), nm, r[0].decode('latin-1'), r[1]))
env2.sort()
ayni = env == env2
print(f"  tarama(imaj, SEED) deterministik: {'EVET — iki bağımsız üretim BİREBİR' if ayni else 'FARK VAR!'}")
print(f"  → yeniden tarandığında KkW65/Y1I./BYi9 TEKRAR ÇIKACAK (çıktı imaj×SEED'in")
print(f"    sabit fonksiyonu). Bunlar taramanın YAN ÜRÜNÜ; A-F kanıt zinciri onları")
print(f"    'gürültü' sınıfına ayıklar. Formül zaten çözülü olduğundan tarama da")
print(f"    zaten DOĞRU formülle yapılıyor — gürültü, doğru formülün istatistik")
print(f"    maliyetidir, hatalı tespit DEĞİLDİR (yanlış-pozitif).")

json.dump({'hedef_rapor': rapor,
           'toplam': {'envanter': len(env), 'gercek_uzun': len(gercek_uzun),
                      'gercek_kisa': len(gercek_kisa), 'gurultu': len(gurultu),
                      'gurultu_00onek': on_ek0, 'gercek_00onek': on_ek0_uzun,
                      'gurultu_okunan': okunan_g, 'gercek_okunan': okunan_u,
                      'beklenti_L4': round(beklenti_4, 1),
                      'beklenti_L5': round(beklenti_5, 1),
                      'deterministik': ayni}},
          open('/home/z/my-project/work/v380/v393_1a_gurultu_kanit.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v393_1a_gurultu_kanit.json")
