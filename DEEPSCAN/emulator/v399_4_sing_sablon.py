#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V399-4: SING ŞİFRELİ ŞABLONUNUN DOSYA-İÇİ KOMŞULUĞU — 0x10ae1000 YAPISAL HARİTASI.

V396-4'ün bulgusu: şifreli şablon 0x10ae1b4a'da 126 u16, statik dosyayla birebir.
V398-1'in bulgusu: aile kapalı formu K[j]=NOT((ROL(SEED,j+1)&0xFFFF)+(j+1)),
pt[j+1]=XNOR(ct[j],K[j]) — SING 125/125, MOB 20/20.

V399 soruları:
  A) Şablon doğrulaması (statik dosyadan, bağımsız kod)
  B) 0x10ae1000 sayfası yapısal haritası — şablon öncesi/sonrası ne var?
     (64B entropi · u16 istatistikleri · blok-sınır işaretleyicileri — uzunluk alanı?)
  C) DEVAM hipotezi (H1): şablondan sonra akış K[126+] ile devam ediyor mu?
  D) YENİDEN-BAŞLARMA taraması (H2): sayfadaki her u16 ofset j0=0'dan çözülünce
     yazdırılabilir koşu verir mi? (aile: her mesaj bloğu K'yi sıfırdan başlatır)
  E) GENİŞ TARAMA: .UzA2 (7 MB) + .UzA0 (3,4 MB) tam bölümler — j0∈0..127
     (derin-ofis: MOB'da mesaj j0=105'teydi) → imajdaki TÜM statik şifreli mesajlar
  F) .UzA0 308 KB gerçek akış-rezervi (V397-4'ün 21 bölgesi) kesişimi:
     bekleyen akışta şifreli mesaj VAR MI? (faz-parametreleri / diğer mesajlar)
  G) Sentez: komşuluk yapısı + aile-geneli statik-şifre envanteri

Yöntem (Y196): BİLGİNEN-DÜZLEM STATİK ŞİFRE-TARAMASI — kapalı form biliniyorsa
şifreli akış aramak için koşu GEREKMEZ; tüm olası blok-başlangıçları × K-ofisleri
taranır, yazdırılabilir-UTF16 koşuları (yüksek bayt=0 ∧ ASCII) aday olarak uzatılır.
"""
import json
import struct

import numpy as np

WORK = '/home/z/my-project/work'
BASE = 0x10000000
SABLON_VA = 0x10ae1b4a
SING_SEED = 0x343c3dc2
MESAJ = ("File corrupted! This program has been manipulated and maybe\n"
         "it's infected by a Virus or cracked. This file won't work anymore.")

# PE bölümleri (Singularity_final.UNPACKED.dll — V399 başında ayrıştırıldı)
BOLUMLER = {
    '.UzA0': (0x101b6000, 0x34e883, 0x8a4c00),
    '.UzA2': (0x10506000, 0x6f01b0, 0xc00),
    '.UzA1': (0x10505000, 0x764, 0x8a4800),
    '.text': (0x10001000, 0x84f64, 0x6f1800),
    '.rdata': (0x10086000, 0xd29c8, 0x776800),
    '.data': (0x10159000, 0x5c23c, 0x849200),
}
DOSYA = f'{WORK}/binaries/Singularity_final.UNPACKED.dll'
F = open(DOSYA, 'rb').read()
DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()

RAP, SONUC = [], {}


def R(s):
    print(s, flush=True)
    RAP.append(s)


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF if n else x


def K_kapali(j, seed):
    return (~((rol32(seed, j + 1) & 0xFFFF) + (j + 1))) & 0xFFFF


def ent(b):
    if not len(b):
        return 0.0
    c = np.bincount(np.frombuffer(b, dtype=np.uint8), minlength=256)
    p = c[c > 0] / len(b)
    return float(-(p * np.log2(p)).sum())


def bolum_u16(ad):
    va, vs, ra = BOLUMLER[ad]
    raw = F[ra:ra + (vs & ~1)]
    return va, np.frombuffer(raw, dtype='<u2').copy()


# ============================== A) DOĞRULAMA =================================
R('A) ŞABLON DOĞRULAMASI (statik dosya, bağımsız kod):')
va, _, ra = BOLUMLER['.UzA2']
off = ra + (SABLON_VA - va)
ct_statik = [struct.unpack_from('<H', F, off + 2 * k)[0] for k in range(126)]
ct_runtime = [struct.unpack_from('<H', DUMP, SABLON_VA - BASE + 2 * k)[0] for k in range(126)]
pt = [None] + [~(ct_statik[j] ^ K_kapali(j, SING_SEED)) & 0xFFFF for j in range(125)]
beklenen = [ord(c) for c in MESAJ[1:126]]
uyum = sum(1 for j in range(1, 126) if (pt[j] & 0xFF) == beklenen[j - 1])
yuksek0 = all((pt[j] >> 8) == 0 for j in range(1, 126))
R(f'   statik==runtime: {ct_statik == ct_runtime} · şifre {uyum}/125 · '
  f'yüksek-bayt=0: {yuksek0}')
R(f'   çözüm: {MESAJ[:20]!r}... (pt[1..125]; pt[0]="F" tohum aşamasından — V398-1)')
SONUC['dogrulama'] = {'statik_runtime_birebir': ct_statik == ct_runtime,
                      'sifre_uyum': f'{uyum}/125', 'yuksek_bayt_sifir': yuksek0}

# ============================== B) SAYFA HARİTASI ============================
R('')
R('B) 0x10ae1000 SAYFASI YAPISAL HARİTASI (4 KB):')
sayfa_va = 0x10ae1000
sayfa = F[ra + (sayfa_va - va): ra + (sayfa_va - va) + 0x1000]
R('   64B-blok entropi profili (satır=+0x000..+0xC00, sütun=+0x00..+0xC0):')
ent_satir = []
for i in range(0, 0x1000, 0x40):
    e = ent(sayfa[i:i + 0x40])
    ent_satir.append(e)
for r_ in range(16):
    R('      ' + ' '.join(f'{ent_satir[r_ * 4 + c]:.2f}' for c in range(4)) +
      f'   (+{r_ * 4 * 0x40:#06x})')
sablon_page_off = SABLON_VA - sayfa_va
once = sayfa[:sablon_page_off]
sonra = sayfa[sablon_page_off + 252:]
for ad, b in (('ŞABLON (252 B)', sayfa[sablon_page_off:sablon_page_off + 252]),
              ('öncesi', once), ('sonrası', sonra)):
    u16 = np.frombuffer(b[:len(b) & ~1], dtype='<u2')
    R(f'   {ad:16s}: ent {ent(b):.3f} · sıfır-bayt %{100 * (np.frombuffer(b, dtype=np.uint8) == 0).mean():.1f}'
      f' · u16 sıfır {int((u16 == 0).sum())}/{len(u16)} · 0xFFFF {int((u16 == 0xFFFF).sum())}')
# blok-sınır işaretleyicileri: şablon öncesi 16 u16 + sonrası 16 u16 ham
R('   şablon öncesi 12 u16: ' + ' '.join(
    f'{struct.unpack_from("<H", sayfa, sablon_page_off - 24 + 2 * k)[0]:04x}' for k in range(12)))
R('   şablon (ilk 6):       ' + ' '.join(f'{x:04x}' for x in ct_statik[:6]))
R('   şablon sonrası 12 u16: ' + ' '.join(
    f'{struct.unpack_from("<H", sayfa, sablon_page_off + 252 + 2 * k)[0]:04x}' for k in range(12)))
# uzunluk alanı araması: 126=0x7e / 0x007e şablon öncesi 64B içinde
uzunluk_aday = [(hex(sayfa_va + i), hex(v)) for i in range(max(0, sablon_page_off - 64), sablon_page_off, 2)
                for v in (struct.unpack_from('<H', sayfa, i)[0],) if v in (126, 125, 127, 0x7e)]
R(f'   uzunluk-alanı adayı (126/125/127 u16, öncesi 64B): {uzunluk_aday or "YOK"}')
SONUC['sayfa'] = {'ent_ort_sablon': float(np.mean(ent_satir[sablon_page_off // 0x40:
                                                        (sablon_page_off + 252) // 0x40 + 1])),
                  'ent_ort_once': float(np.mean(ent_satir[:sablon_page_off // 0x40])),
                  'ent_ort_sonra': float(np.mean(ent_satir[(sablon_page_off + 252) // 0x40:])),
                  'uzunluk_alani': uzunluk_aday}

# ============================== C) DEVAM (H1) ================================
R('')
R('C) DEVAM HİPOTEZİ (H1): şablondan sonra K[126+] ile akış devam ediyor mu?')
ct_dev = [struct.unpack_from('<H', F, off + 252 + 2 * k)[0] for k in range(32)]
pt_dev = [~(ct_dev[m] ^ K_kapali(126 + m, SING_SEED)) & 0xFFFF for m in range(32)]
yaz = sum(1 for x in pt_dev if (x >> 8) == 0 and (0x20 <= (x & 0xFF) <= 0x7E or (x & 0xFF) in (9, 10, 13)))
R(f'   126..157 birimleri: yazdırılabilir {yaz}/32 → {"DEVAM" if yaz >= 26 else "DEVAM YOK — blok şablonda bitiyor"}')
R(f'   ilk 8 çözüm: {[hex(x) for x in pt_dev[:8]]}')
SONUC['devam_h1'] = {'yazdirilabilir': f'{yaz}/32', 'hukum': 'yok' if yaz < 26 else 'var'}

# ============================== D+E) ŞİFRE TARAMASI ==========================
R('')
R('D) YENİDEN-BAŞLARMA TARAMASI (H2) — sayfa (4 KB), j0=0:')


def tara(bol_ismi, j0_set, esik_p=0.8, pencere=16, uzat=192, etiket=''):
    """Bölümü u16 dizisine çevir; her blok-başlangıcı × her j0 için
    pencere-birimi çöz, yazdırılabilir oranını kayan-pencereyle bul."""
    bva, CT = bolum_u16(bol_ismi)
    n = len(CT)
    Kmaks = max(j0_set) + uzat + 1
    Kd = np.array([K_kapali(j, SING_SEED) for j in range(Kmaks)], dtype=np.uint32) & 0xFFFF
    Kd = Kd.astype(np.uint16)
    W = np.lib.stride_tricks.sliding_window_view(CT, pencere)   # (n-15, 16) görünüm
    adaylar = {}
    for j0 in j0_set:
        Kw = Kd[j0:j0 + pencere]
        PT = ~(W ^ Kw) & np.uint16(0xFFFF)                       # (n-15, 16)
        lo = PT & np.uint16(0xFF)
        hi = PT >> np.uint16(8)
        yaz = ((hi == 0) & (((lo >= 0x20) & (lo <= 0x7E)) |
                            (lo == 9) | (lo == 10) | (lo == 13)))
        skor = yaz.sum(axis=1)
        idx = np.nonzero(skor >= int(esik_p * pencere))[0]
        for i in idx:
            adaylar[int(i)] = (int(j0), int(skor[i]))
    # adayları uzat + rapor
    cikti = []
    for i, (j0, sk) in sorted(adaylar.items()):
        m_uz = min(uzat, n - i)
        PTu = ~(CT[i:i + m_uz] ^ Kd[j0:j0 + m_uz]) & np.uint16(0xFFFF)
        yaz_m = (((PTu >> 8) == 0) & (((PTu & 0xFF) >= 0x20) & ((PTu & 0xFF) <= 0x7E) |
                 ((PTu & 0xFF) == 9) | ((PTu & 0xFF) == 10) | ((PTu & 0xFF) == 13)))
        # en uzun yazdırılabilir ÖN-EK koşusu (mesaj blokları baştan yazdırılabilir)
        ko = 0
        while ko < m_uz and yaz_m[ko]:
            ko += 1
        if ko >= 8:
            metin = ''.join(chr(int(PTu[m] & 0xFF)) if yaz_m[m] else '\\x%02x' % (PTu[m] & 0xFF)
                            for m in range(min(ko, 96)))
            cikti.append({'va': hex(bva + 2 * i), 'j0': j0, 'kosu': ko,
                          'metin': metin})
    # iç içe adayları ele (aynı başlangıca yakın, daha kısa koşular)
    cikti.sort(key=lambda x: (-x['kosu'], int(x['va'], 16)))
    temiz, son_va = [], -10 ** 9
    for c in cikti:
        if int(c['va'], 16) - son_va >= 16:
            temiz.append(c)
            son_va = int(c['va'], 16)
    R(f'   {etiket or bol_ismi}: {len(temiz)} aday (pencere {pencere}, eşik %{esik_p * 100:.0f})')
    return temiz, bva


sayfa_aday, _ = tara('.UzA2', range(0, 1), etiket='sayfa j0=0 (tam bölüm taranır, aşağıda filtre)')
# sayfa sınırlı rapor: 0x10ae1000-0x10ae2000 arası adaylar (tam bölüm taramasından)
R('E) GENİŞ TARAMA (.UzA2 + .UzA0 tam, j0=0..127):')
aday_uza2_j0_0, uza2_va = tara('.UzA2', range(0, 1), etiket='.UzA2 j0=0')
sayfa_ici = [c for c in aday_uza2_j0_0 if 0x10ae1000 <= int(c['va'], 16) < 0x10ae2000]
R(f'   .UzA2 j0=0 toplam aday: {len(aday_uza2_j0_0)} · sayfa içi: {len(sayfa_ici)}')
for c in sayfa_ici:
    R(f'      {c["va"]} j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:64]!r}')

# tam j0 taraması — bölüm çifti (hafızayı korumak için bölüm bölüm)
SONUC['tarama'] = {}
for bol in ('.UzA2', '.UzA0'):
    adaylar, _ = tara(bol, range(0, 128), etiket=f'{bol} j0=0..127')
    SONUC['tarama'][bol] = {'aday': len(adaylar)}
    for c in adaylar[:24]:
        R(f'      {c["va"]} j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:72]!r}')
    SONUC['tarama'][bol]['liste'] = adaylar[:48]

# ============================== F) REZERV KESİŞİMİ ===========================
R('')
R('F) .UzA0 GERÇEK AKIŞ-REZERVİ KESİŞİMİ (V397-4 21 bölge):')
rezerv_json = json.load(open(f'{WORK}/v380/v396_rezerv_harita.json'))
bolgeler = [(int(a, 16), int(b, 16)) for a, b in rezerv_json['.UzA0_rezerv_bolgeleri']]
kesisim = []
for c in SONUC['tarama'].get('.UzA0', {}).get('liste', []):
    a = int(c['va'], 16)
    for lo, hi in bolgeler:
        if lo <= a < hi:
            kesisim.append((c, hex(lo), hex(hi)))
            break
R(f'   adaylardan rezerv bölgesine düşen: {len(kesisim)}')
for c, lo, hi in kesisim[:12]:
    R(f'      {c["va"]} (rezerv {lo}-{hi}) j0={c["j0"]} koşu={c["kosu"]}: {c["metin"][:60]!r}')
SONUC['rezerv_kesisim'] = len(kesisim)

# ============================== G) SENTEZ ====================================
R('')
R('G) SENTEZ:')
sablon_var = any(abs(int(c['va'], 16) - SABLON_VA) < 8 for c in aday_uza2_j0_0)
R(f'   - şablon j0=0 taramasında yeniden bulundu mu: {sablon_var} (yöntem sağlaması)')
R(f'   - .UzA2 toplam statik mesaj adayı: {len(SONUC["tarama"][".UzA2"]["liste"])}')
R(f'   - .UzA0 toplam statik mesaj adayı: {len(SONUC["tarama"][".UzA0"]["liste"])}')
R(f'   - H1 devam: {SONUC["devam_h1"]["hukum"]} · sayfa uzunluk-alanı: {uzunluk_aday or "YOK"}')

SONUC['rapor'] = RAP
json.dump(SONUC, open(f'{WORK}/v380/v399_sing_sablon.json', 'w'),
          ensure_ascii=False, indent=1)
R(f'→ work/v380/v399_sing_sablon.json')
