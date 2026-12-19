#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V487 · 8 — Çözüm MD'sini AKILLI TERSİNE ÇEVİRİCİDEN üret (string_asamasi).
Bu, v0.9.0 mono-F entegrasyonunun uçtan uca kanıtıdır: MD elle değil,
aracın aşama çıktısından üretilir."""
import sys, os, json
sys.path.insert(0, '/home/z/my-project/download/TEK_PROJE')
from vmp394.pe32 import PE32
from vmp394.string_sifre import string_asamasi, F_KANITLI, HWID_TABLO_VA, HWID_ALANLAR

DOSYA = '/home/z/my-project/download/Singularity.vmp.UNPACKED.dll'
CIKTI = '/home/z/my-project/download/TEK_PROJE/download/COZULMUS_STRINGLER_SINGULARITY_V487.md'

veri = open(DOSYA, 'rb').read()
sonuc = string_asamasi(PE32(veri), veri)

satir = []
satir.append('# ÇÖZÜLMÜŞ STRING HALLERİ — SINGULARITY (V487, ARAÇ ÜRETİMİ)\n')
satir.append('**Bu dosya vmp394 v0.9.0 `--stage strings` çıktısından üretilmiştir**'
             ' (scripts/v487_8_md_arac.py) — mono-F modeli artık akıllı tersine')
satir.append('çeviricinin KAYNAK KODUNDA (vmp394/string_sifre.py v2). Çözümler'
             ' **yalnızca kanıtlanmış çiftlerle** üretilir (· = bilinmeyen).\n')
satir.append(f"- Model: {sonuc['model']} · F: {sonuc['f_giris_sayisi']} kanıtlı çift")
satir.append(f"- Sayfa: {sonuc['sayfa_sayisi']} · Tohum-A 'Name: %s': {sonuc['tohum_a_konum']} konum")
st = sonuc['satir_tekrar']
satir.append(f"- Tekrar satır: {st['tekrarli_grup']} grup (aralıklar değişken — V486'daki "
             'sabit 26-bayt iddiası düzeltildi)')
satir.append(f"- HWID alan-tablosu: VA {sonuc['hwid_tablo']['va']} → "
             + ', '.join(sonuc['hwid_tablo']['alanlar']))
satir.append('\n## KULLANICININ 15 STRİNGİ\n')
for i, k in enumerate(sonuc['kullanici_stringleri']):
    satir.append(f"**#{i+1}** `{k['va']}` · {k['havuz']}")
    satir.append('```')
    satir.append(k['cozum'])
    satir.append('```')
satir.append('\n## F TABLOSU (18 kanıtlı çift)\n')
satir.append('| şifreli | düzmetin | kanıt |')
satir.append('|---|---|---|')
kanitlar = {'N': "Tohum-A 'Name: %s'", 'a': "Tohum-A", 'm': "Tohum-A", 'e': "Tohum-A",
            ':': "Tohum-A", ' ': "Tohum-A", '%': "Tohum-A", 's': "Tohum-A",
            'D': "'DriveName'", 'r': "'DriveName' (generic çapraz)", 'i': "'DriveName' (generic çapraz)",
            'v': "'DriveName'", 'g': "'generic'", 'n': "'generic'", 'c': "'generic'",
            '3': "'3.11.3'", '.': "'3.11.3'", '1': "'3.11.3'"}
for b in sorted(F_KANITLI):
    ch = F_KANITLI[b]
    satir.append(f'| {b:02X} | {ch} | {kanitlar.get(ch, "")} |')
satir.append('\n---\n*Dürüst kalan: F ~20 giriş; ?sName×16 / ??e :?ea?s×6 çok-dil satırları; '
             'oyun-içi döküm F\'yi tek geçişte tamamlar (V487 panel zinciri hedefi).*')

open(CIKTI, 'w', encoding='utf-8').write('\n'.join(satir) + '\n')
print('yazıldı:', CIKTI)
print('F:', sonuc['f_giris_sayisi'], '| sayfa:', sonuc['sayfa_sayisi'],
      '| tohum-A:', sonuc['tohum_a_konum'], '| tekrar:', st['tekrarli_grup'])
