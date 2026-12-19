#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 7 — SINGULARITY STRING DURUM DOSYASI (dürüst, kanıt karakterli).

V489 hataları V490'da düzeltildi:
  1) YANLIŞ DOSYA: V489 work/binaries/Singularity_final.UNPACKED.dll üzerinde taradı
     (farklı restorasyon); doğru dosya download/Singularity.vmp.UNPACKED.dll.
  2) YANLIŞ ÇIPA KOPYASI: V489 S'lerinde ,=20 ' '=21 .=0A yazılmıştı; v488_S8 kanıtı:
     ,=0x32 ' '=0x33 .=0x10. (Bu yüzden V489'un %33.6 kapsaması sanaldı.)
Yeniden kanıtlanan model: cipher[VA] = S(plain) ⊕ CYCLE[VA%8], kanıt string
'%s, %.0fpx' 3 slot'ta birebir çözüldü (tablo 0x101be264).
"""
import struct, json
from collections import Counter

data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
CYCLE = [0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36]
DATA_VA, DATA_RAW = 0x1017a000, 0xaade00
dd = data[DATA_RAW:DATA_RAW + 0x600000]

tablo = []; i = 0
while i < len(dd) - 8:
    if dd[i] == 0x01 and dd[i + 2] == 0x00 and 0x40 <= dd[i + 1]:
        j = i + 3; offs = []; ok = True
        while True:
            if j + 2 > len(dd): ok = False; break
            v = struct.unpack_from('<H', dd, j)[0]
            if v == 0: break
            if not (0 < v < 0x800) or (offs and not (offs[-1] < v)): ok = False; break
            offs.append(v); j += 2
            if len(offs) > 100: ok = False; break
        if ok and len(offs) >= 2:
            tablo.append({'va': DATA_VA + i, 'xx': dd[i + 1], 'pool': DATA_VA + j + 2, 'offs': offs})
            i = j + 2 + offs[-1]; continue
    i += 1

Sinv = {0x16: '%', 0x34: 's', 0x32: ',', 0x33: ' ', 0x10: '.', 0x0B: '0',
        0x37: 'f', 0x24: 'p', 0x03: 'x'}

kayitlar = []
for t in tablo:
    sinir = [0] + t['offs']
    for k in range(len(sinir) - 1):
        va_b = t['pool'] + sinir[k]; va_s = t['pool'] + sinir[k + 1]; n = va_s - va_b
        if n <= 0 or va_b - DATA_VA + n > len(dd): continue
        sv = [dd[va_b - DATA_VA + q] ^ CYCLE[(va_b + q) % 8] for q in range(n)]
        pos = 0
        for e in range(len(sv) + 1):
            if e == len(sv) or sv[e] == 0:
                if e - pos >= 3:
                    kayitlar.append({'va': va_b + pos, 'sv': sv[pos:e], 'tablo': t['va']})
                pos = e + 1

rap = []
rap.append('# ÇÖZÜLMÜŞ STRINGLER — SINGULARITY V490 (2026-12-13) · DÜRÜST DURUM\n')
rap.append('## V490 model-düzeltmeleri (V489 hataları telafi edildi)')
rap.append('1. **Doğru dosya:** analizler `download/Singularity.vmp.UNPACKED.dll` üzerinde '
           '(.data VA=0x1017a000). V489 yanlışlıkla `work/binaries/Singularity_final.UNPACKED.dll` '
           'kullanmıştı (farklı restorasyon, .data 0x159000) — VA etiketleri 0x21000 kayıktı.')
rap.append('2. **Doğru S çıpaları:** v488_S8.json kanıtı `%=16 s=34 ,=32 \' \'=33 .=10 0=0b f=37 p=24 x=03`. '
           'V489 transcription hatası (,=20 \' \'=21 .=0A) yüzünden kapsama sanaldı.')
rap.append('3. **Yeniden doğrulama:** `%s, %.0fpx` → 0x101be281/0x101be2c0 (tablo 0x101be264) '
           'ÜÇ slot birebir çözüldü. Model kesin: `cipher[VA]=S(plain)⊕CYCLE[VA%8]`.\n')
rap.append(f'## Havuz yapısı: {len(tablo)} tablo · {len(kayitlar)} kayıt · '
           f'{sum(len(r["sv"]) for r in kayitlar)} karakter')
rap.append('- Kayıtların doğası (kanıt-tablo analizi): **format şablonları** (`%s, %.0fpx` ×3), '
           'sayı listeleri (15-periyotlu `%s0.%` blokları — VA 0x10242cf4), kısa etiketler; '
           'İngilizce cümle .rdata\'da açıkta (şifresiz).')
rap.append('- **Neden %100 statik çözüm yok:** mono-S istatistik kırımı 4 farklı yöntemle denendi '
           '(4-gram, 2-gram+SA, sözlük+desen 300K kelime, tablo-bazlı faz); X entropisi 5.85 bit '
           '— dil değil, şifreli format/kod verisi. S\'in kalan 208 girişi decryptor\'dadır '
           '(VMP VM\'i), menü inşasında yazılır → A13 havuz dökümcüsü (kurulu) menü anında alacak.\n')
rap.append('## Kanıt karakterleriyle kısmi çözüm (9 kanıt + S(0)=0; · = henüz kanıtlanmamış)')
rap.append('Model: kayıt VA\'larının %8 fazıyla X = cipher⊕CYCLE; S^-1 bilinenler.\n')

turlu = 0
for r in kayitlar:
    sv = r['sv']
    metin = ''.join(Sinv.get(x, '·') if x != 0 else '' for x in sv)
    bilinen = sum(1 for x in sv if x in Sinv)
    turlu += bilinen
    oran = 100 * bilinen / max(1, len(sv))
    rap.append(f'- `0x{r["va"]:X}` tablo `0x{r["tablo"]:X}` ({len(sv)} b, {oran:.0f}% kanıt): `{metin}`')
rap.append(f'\n**Kanıt-karakter görünürlüğü:** {turlu}/{sum(len(r["sv"]) for r in kayitlar)} pozisyon '
           '(%{:.1f})'.format(100 * turlu / sum(len(r["sv"]) for r in kayitlar)))
rap.append('\n## Kullanıcı örneği 0x10186F6F')
rap.append('V489 bu VA\'yı yanlış dosyadan üretmişti. Doğru dosyada 0x10186F6F = .data+0xCF6F '
           '— V490 taranan aile penceresi dışında; kayıt listesindeki tablo pool\'arının dışında yer alır '
           '(aile penceresi 0xD000, bu adres 0xCF6F = pencere içi son bölge). Doğru karşılığı '
           'yukarıdaki `0x1018xxxx` kayıtlarında aranmalıdır (etiket tabanlı değil, veri tabanlı).')

open('/home/z/my-project/download/COZULMUS_STRINGLER_SINGULARITY_V490.md', 'w').write('\n'.join(rap))
print(f'yazıldı: {len(kayitlar)} kayıt · kanıt-karakter oranı %{100*turlu/sum(len(r["sv"]) for r in kayitlar):.1f}')
json.dump([{'va': r['va'], 'tablo': r['tablo'], 'sv': r['sv']} for r in kayitlar],
          open('/home/z/my-project/scripts/v490_kayitlar.json', 'w'))
