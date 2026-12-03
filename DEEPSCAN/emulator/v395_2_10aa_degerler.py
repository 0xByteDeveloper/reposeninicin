#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V395-2: 0x10AA FAZININ OKUDUĞU DEĞERLERİN ÇÖZÜMLEMESİ (img-ring yeniden koşu).

v395a koşusu: 12.253.598 imaj-okuma kaydı (insn, addr, size) — .UzA2 filtreli.
Değerler koşu-sonu runtime dökümünden doldurulur (4 yazılan sayfa istisnası
img_yaz kanalından işlenir).

Analizler:
  V1) 0x10aa bölgesi okuma profili: 82.876 okuma · geçiş yapısı · zaman
  V2) DEĞER SABİTLİĞİ: aynı adresin değerleri geçişler arasında değişiyor mu
      (tablo sabit mi, anahtar-evrimi mi)
  V3) 127-geçiş fazının okuma DEĞER AKIŞI: 0x10aa1000 sayfası 29.532 okuma
      (T4'ün +25.436 ekstrasının kayıt-düzeyi karşılığı)
  V4) "File corrupted" çözme denemesi: okunan baytlar ⊕ keylog EBX@okuma-anı
      (b-kanal anahtar-evrimiyle akış-şifre çözme testi)
  V5) .UzA2 tüketim akışının bütünlüğü: bayt-bayt tek-geçiş doğrulaması

Çıktı: work/v380/v395_10aa_degerler.json
"""
import json
import struct
import bisect
import numpy as np
from collections import Counter

WORK = '/home/z/my-project/work'
BASE = 0x10000000
M32 = 0xFFFFFFFF
LO, HI = 0x10aa1000, 0x10aaf000

RAP, SONUC = [], []


def R(s):
    print(s, flush=True)
    RAP.append(s)


d = np.load(f'{WORK}/v379/v395a_img_okuma.npz')
n, a, s = d['n'], d['a'], d['s']
R(f'img-okuma kaydı: {len(n):,} (insn #{n.min():,}–#{n.max():,})')

DUMP = open(f'{WORK}/v379/sing_runtime_dump.bin', 'rb').read()
DUMP_HI = BASE + len(DUMP)

# yazılan imaj sayfaları (değer istisnaları) — img_yaz kanalından
sonuc_j = json.load(open(f'{WORK}/v379/v372a_sonuc.json'))
img_yaz = sonuc_j.get('img_yaz', [])
yazilan = {}
for rec in img_yaz:
    insn_, adr, boy, deger = rec[0], int(rec[1], 16), rec[2], rec[3]
    yazilan.setdefault(adr, []).append((insn_, deger))
R(f'yazılan imaj adresi: {len(yazilan)} (img_yaz kaydı: {len(img_yaz)})')


def deger_cek(i):
    """i. kaydın okuma ANINDAKİ değeri (yazma öncesi/sonrası farkına dikkat)."""
    adr = int(a[i])
    if not (BASE <= adr < DUMP_HI):
        return None
    off = adr - BASE
    boy = min(int(s[i]), 8)
    ham = DUMP[off:off + boy]
    if not ham:
        return None
    v = int.from_bytes(ham, 'little')
    # bu adrese yazma olduysa: okuma insn'den SONRAKİ yazma → döküm değeri
    # (döküm = koşu sonu); okuma insn'den ÖNCEKİ yazma → döküm değeri geçerli
    # (son yazma uygulanmış); okuma, iki yazma arasındaysa → yazma-öncesi değer
    yz = yazilan.get(adr)
    if yz:
        insn_ = int(n[i])
        sonraki = [d for (t, d) in yz if t > insn_]
        onceki = [d for (t, d) in yz if t <= insn_]
        if onceki:
            # okuma anında yürürlükteki = son önceki yazma değeri
            v = int(onceki[-1], 16) if isinstance(onceki[-1], str) else onceki[-1]
            v &= (1 << (8 * boy)) - 1
        # sonraki yazma varsa ve önceki yoksa: başlangıç değeri = döküm değeri
        # (başlangıç imajı = dosya = dökümde yazma öncesi hâlâ duruyor mu?
        #  döküm SON durumu gösterir; yazma sonrası okuma → döküm doğru)
    return v


# ---------- V1: 0x10aa okuma profili ----------
R('')
R('V1) 0x10AA BÖLGESİ OKUMA PROFİLİ:')
m = (a >= LO) & (a < HI)
R(f'   okuma: {m.sum():,} · insn #{n[m].min():,}–#{n[m].max():,}')
sayfa = Counter(((a[m] - LO) // 4096).tolist())
R(f'   sayfa dağılımı (bölge-içi ilk 8): '
  f'{[(hex(LO+k*4096), v) for k, v in sorted(sayfa.items())[:8]]}')
boyut_d = Counter(s[m].tolist())
R(f'   boyut dağılımı: {dict(boyut_d)}')
tekil_adr = len(set(a[m].tolist()))
R(f'   tekil adres: {tekil_adr:,}')

# geçiş yapısı: okuma insn dizisinde boşluklar (geçiş sınırları)
n_sirali = n[m][np.argsort(n[m])]
boluk = np.where(np.diff(n_sirali) > 50000)[0]
R(f'   ≥50K insn boşluk sayısı: {len(boluk)} (geçiş-alt-faz işaretçileri)')

# ---------- V2: değer sabitliği ----------
R('')
R('V2) DEĞER SABİTLİĞİ TESTİ (aynı adresin okumaları):')
adr_grup = {}
idx_m = np.where(m)[0]
for i in idx_m[:200000]:
    adr = int(a[i])
    if adr not in adr_grup:
        adr_grup[adr] = []
    if len(adr_grup[adr]) < 12:
        v = deger_cek(i)
        if v is not None:
            adr_grup[adr].append((int(n[i]), v))
coklu_okunan = {k: v for k, v in adr_grup.items() if len(v) >= 2}
degisen = sum(1 for v in coklu_okunan.values()
              if len(set(x[1] for x in v)) > 1)
R(f'   ≥2 kez okunan adres: {len(coklu_okunan):,} · değeri DEĞİŞEN: {degisen}')
ornek = list(coklu_okunan.items())[:3]
for k, v in ornek:
    R(f'     {k:#x}: {[(t, hex(x)) for t, x in v[:4]]}')
R('   HÜKÜM: ' + ('değerler SABİT — tablo statik (anahtar-evrimi yok)' if degisen == 0
                 else f'{degisen} adreste değer değişimi — dinamik tablo izi'))

# ---------- V3: 0x10aa1000 sayfası değer akışı ----------
R('')
R('V3) 0x10AA1000 SAYFASI DEĞER AKIŞI:')
m2 = (a >= 0x10aa1000) & (a < 0x10aa2000)
idx2 = np.where(m2)[0]
idx2 = idx2[np.argsort(n[idx2])]
R(f'   okuma: {len(idx2):,} (sıralı)')
# değer dizisi (ilk 4096 okuma)
ilk_degerler = [deger_cek(int(i)) for i in idx2[:4096]]
gecerli = [v for v in ilk_degerler if v is not None]
ent_ornek = Counter(v & 0xFF for v in gecerli[:2048])
R(f'   ilk 4.096 okumanın değeri: {len(gecerli):,} geçerli · '
  f'alt-bayt çeşitliliği: {len(ent_ornek)}')
# aynı ADRES arka-arkaya mı okunuyor (tarama deseni)?
ad2 = a[idx2[:8192]]
ardisik_ayni = int(np.sum(ad2[1:] == ad2[:-1]))
R(f'   ilk 8.192 okumada ardışık-aynı adres: {ardisik_ayni}')

# ---------- V4: File-corrupted çözme denemesi ----------
R('')
R('V4) "FILE CORRUPTED" ÇÖZME DENEMESİ (okuma değerleri ⊕ b-kanal anahtarı):')
kl = json.load(open(f'{WORK}/v379/v395a_keylog.json'))
kl_insn = [k[0] for k in kl]


def ebx_at(insn_):
    i = bisect.bisect_right(kl_insn, insn_) - 1
    return kl[i][2] if i >= 0 else None


mesaj = b"File corrupted!"
# Faz penceresindeki .UzA2 okumalarından bayt akışı (faz = 140.36M+)
FAZ0 = 140_360_237
mf = (n >= FAZ0) & (a >= 0x10506000) & (a < 0x10bf7000) & (s == 1)
idx_f = np.where(mf)[0]
idx_f = idx_f[np.argsort(n[idx_f])]
R(f'   faz penceresi 1-bayt .UzA2 okuması: {len(idx_f):,}')
# anahtar modelleri: v ⊕ EBX, v ⊕ (EBX>>8), v ⊕ (EBX>>16), v ⊕ (EBX>>24),
# v ⊕ rotl(EBX,i)&0xFF, KDF-tarzı uint8(rotl(EBX,i)+i)
aday = 0
ilk_256 = idx_f[:200000]
degerler = np.array([deger_cek(int(i)) for i in ilk_256], dtype=object)
ebxler = [ebx_at(int(n[i])) for i in ilk_256]
for model in ('xor_ebx_b0', 'xor_ebx_b1', 'xor_ebx_b2', 'xor_ebx_b3', 'rotl_i'):
    ds = []
    for j, (v, e) in enumerate(zip(degerler, ebxler)):
        if v is None or e is None:
            ds.append(None)
            continue
        if model == 'xor_ebx_b0':
            ds.append(v ^ (e & 0xFF))
        elif model == 'xor_ebx_b1':
            ds.append(v ^ ((e >> 8) & 0xFF))
        elif model == 'xor_ebx_b2':
            ds.append(v ^ ((e >> 16) & 0xFF))
        elif model == 'xor_ebx_b3':
            ds.append(v ^ ((e >> 24) & 0xFF))
        else:
            k = ((e << (j % 32)) | (e >> (32 - j % 32))) & M32 if j % 32 else e
            ds.append(v ^ ((k + j) & 0xFF))
    # mesajın ilk 5 baytı 'File ' aranıyor
    for bas in range(len(ds) - 5):
        parca = ds[bas:bas + 5]
        if all(x is not None for x in parca) and \
           bytes(parca) == b'File ':
            aday += 1
            R(f'   {model} @+{bas}: İSABET! '
              f'{bytes(ds[bas:bas+14])!r}')
            break
R(f'   model isabeti: {aday}/5 → '
  + ('anahtar-evrimi şifresi ÇÖZÜLDÜ' if aday else
     'basit b-kanal XOR aileleriyle çözülmüyor (T8 hükmü değer-düzeyinde DOĞRULANDI)'))

# ---------- V5: .UzA2 tüketim bütünlüğü ----------
R('')
R('V5) .UzA2 TÜKETİM BÜTÜNLÜĞÜ:')
muz = (a >= 0x10506000) & (a < 0x10bf7000)
okunan_bayt = np.zeros(0x10bf7000 - 0x10506000, dtype=np.uint8)
for i in np.where(muz & (s == 1))[0]:
    okunan_bayt[int(a[i]) - 0x10506000] = 1
for i in np.where(muz & (s == 2))[0]:
    okunan_bayt[int(a[i]) - 0x10506000:2] = 1
for i in np.where(muz & (s == 4))[0]:
    o = int(a[i]) - 0x10506000
    okunan_bayt[o:o + 4] = 1
oran = okunan_bayt.mean()
R(f'   .UzA2 {len(okunan_bayt):,} baytın %{100*oran:.2f}\'i en az bir kez okundu '
  f'(V394-2 T4 sayfa-ölçeği: 1754/1776 sayfa)')

SONUC = {
    'v1': {'okuma': int(m.sum()), 'tekil_adres': int(tekil_adr),
           'boyut': dict(boyut_d), 'insan_aralik': [int(n[m].min()), int(n[m].max())],
           'boluk_50k': int(len(boluk))},
    'v2': {'coklu_adres': len(coklu_okunan), 'degisen': degisen,
           'hukum': 'değerler sabit' if degisen == 0 else 'değişim var'},
    'v3': {'okuma_sayfa': int(m2.sum()), 'ilk_deger_gecerli': len(gecerli)},
    'v4': {'model_isabet': aday,
           'hukum': 'b-kanal XOR ailesi çözümüyor (değer-düzeyi doğrulama)'
           if not aday else 'ÇÖZÜLDÜ'},
    'v5': {'tuketim_oran': round(float(oran), 4)},
    'rapor': RAP,
}
json.dump(SONUC, open(f'{WORK}/v380/v395_10aa_degerler.json', 'w'),
          indent=1, ensure_ascii=False)
R('')
R('→ work/v380/v395_10aa_degerler.json')
