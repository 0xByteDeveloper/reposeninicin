#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-0b: SHA DOĞRULAMA DÜZELTMESİ.

Arşiv kaydı (v44?_iz_sha.json) .gz DOSYA baytlarının değil, gz AÇILIMININ
(decompressed metin akışının) sha256'sını tutuyor ('sha256_gz_acilim' alanı).
V446-0'daki karşılaştırma yanlış eksenliydi — doğru eksen: açılım sha'sı.
Burada dört izin açılım sha'sı hesaplanıp kayıtlarla karşılaştırılır.
Beklenen: v442u1 → 63406cfc…, v443u1 → 6e0ed5c5…,
v444u1+v445u1 → 9db0edf9… (V445: iki koşu iz sha'ları ÖZDEŞ).
"""
import gzip
import hashlib
import json

W = '/home/z/my-project/work/v393'
BEKLENEN = {
    'v442u1': '63406cfc7c5ce96f21fa27980c4b12190f87d77ec1c5677ec7b2c595c81f0a47',
    'v443u1': '6e0ed5c591e05117ece9a041e6a4b33d93be2a211722aab87e8b1bc7d208f272',
    'v444u1': '9db0edf9716186a92f679d2d6c1f46010dad1966c3f425ceb51b52b06bb83f4f',
    'v445u1': '9db0edf9716186a92f679d2d6c1f46010dad1966c3f425ceb51b52b06bb83f4f',
}
SONUC = {}
for tag, bek in BEKLENEN.items():
    h = hashlib.sha256()
    n = 0
    with gzip.open(f'{W}/{tag}_tamiz.txt.gz', 'rb') as f:
        for parc in iter(lambda: f.read(1 << 20), b''):
            h.update(parc)
            n += parc.count(b'\n')
    sha = h.hexdigest()
    SONUC[tag] = {'acilim_sha256': sha, 'beklenen': bek, 'dogru': sha == bek,
                  'satir': n}
    print(f'{tag}: açılım sha {sha[:16]}… · beklenen {bek[:16]}… · '
          f'{"TAM BİREBİR" if sha == bek else "FARKLI"} · satır {n:,}')

json.dump(SONUC, open(f'{W}/v446_0b_sha_dogrulama.json', 'w'), indent=1)
hepsi = all(v['dogru'] for v in SONUC.values())
print(f'\nSONUÇ: {"4/4 TAM — izler arşiv kaydıyla birebir geri kurtarıldı" if hepsi else "UYUŞMAZLIK VAR"}')
