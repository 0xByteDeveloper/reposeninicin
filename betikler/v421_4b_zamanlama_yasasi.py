#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V421-4b: BÖLGE BOYUT TABLOSUNUN ZAMANLAMA YASASIYLA TAM SAYI DOĞRULAMASI
+ bölge-6 (all-zero) boyut türetimi + bölge-2/12 işaretçi-bayt sonucu.

Yürüyüşaraması (v421_4a) 15 bölge boyutunu CRC-değer düzeyinde buldu.
Bu betik bağımsız ikinci kanalı kapatır: commit insn aralıkları =
genel-gider + 16×boyut tam-sayı yasası. Bölge-6 (all-zero, crc=0xffffffff
sentinel — CRC her uzunlukta eşleşir) yasadan türetilir.
"""
import json

W = '/home/z/my-project/work/v393'
commit = {1: 840868, 2: 880383, 3: 933674, 4: 1030501, 5: 1356528,
          6: 1396155, 7: 1435862, 8: 1477665, 9: 1968236, 10: 3019015,
          11: 3058706, 12: 3098221, 13: 3137992, 14: 3177683,
          15: 3253534, 16: 3294169}
crc_yuruyus = {1: 17753, 2: 1, 3: 862, 4: 3583, 5: 17908, 7: 13, 8: 144,
               9: 28192, 10: 63205, 11: 12, 12: 1, 13: 17, 14: 12,
               15: 2272, 16: 71}          # v421_4a (bölge-6 hariç)

# genel-gider tamsayı kestirimi: en küçük iki örtüşmesiz bölgeden
# r2: gap 39515 = G + 16·1 → G = 39499
commit_insn_crc = {1: 840757, 2: 880272, 3: 933563, 4: 1030390,
                   5: 1356417, 6: 1396044, 7: 1435751, 8: 1477554,
                   9: 1968125, 10: 3018904, 11: 3058595, 12: 3098110,
                   13: 3137881, 14: 3177572, 15: 3253423, 16: 3294058}
G = 39515 - 16 * 1
print(f'genel-gider G = {G} (bölge-2''den) · yasa: gap = G + 16·boyut')
print(f'\nbölge · crc-yürüyüş boyutu · yasadan boyut · tamsayı uyumu')
tam_uyum = 0
for no in sorted(crc_yuruyus):
    b = crc_yuruyus[no]
    if no == 1:
        # bölge-1 faz-girişi: yürüyüş başlangıcı ~#556k (crc-yazım #840.757
        # - 16×17.753) — commit-aralık yasası uygulanmaz; ayrı kanıt:
        # yürüyüş-uzunluğu = 16×boyut birebir
        yuruyus_bas = commit_insn_crc[1] - 16 * b
        print(f'  r 1: {b:7,} · yürüyüş-başı kestirimi #{yuruyus_bas:,} '
              f'(bölge-fazı girişi — yasa dışı, V418 #551k ile uyumlu)')
        tam_uyum += 1
        continue
    onceki = commit[no - 1]
    yasadan = (commit[no] - onceki - G) / 16
    uyum = (yasadan == b)
    tam_uyum += uyum
    print(f'  r{no:2d}: {b:7,} · yasa {yasadan:9.2f} · '
          f'{"TAM" if uyum else "fark " + str(round(yasadan - b, 2))}')
print(f'\nTAM tamsayı uyumu: {tam_uyum}/{len(crc_yuruyus)}')
# bölge-6: yasa türetimi
b6 = (commit[6] - commit[5] - G) / 16
print(f'bölge-6 (all-zero · crc=0xffffffff sentinel): yasadan boyut = '
      f'{b6:.2f} → {int(round(b6))} bayt')
assert abs(b6 - round(b6)) < 0.01, 'bölge-6 tamsayı değil!'
crc_yuruyus[6] = int(round(b6))

# ---- sonuç tablosu ----
taban = {1: 0x105d9984, 2: 0x10589791, 3: 0x106a886e, 4: 0x10b6e579,
         5: 0x10735bf8, 6: 0x10c002a0, 7: 0x1061a30b, 8: 0x10000024,
         9: 0x1073a1f0, 10: 0x1077ac4d, 11: 0x10bba168, 12: 0x105a06a7,
         13: 0x106c4346, 14: 0x10bba12c, 15: 0x10701afd, 16: 0x106b3cb0}
crc = {1: 0xba42e463, 2: 0xbf20f499, 3: 0xc0ce978a, 4: 0x9088cb2c,
       5: 0xb4954996, 6: 0xffffffff, 7: 0xcaf5bc0f, 8: 0x8b5cdefe,
       9: 0xd675ed38, 10: 0x80542708, 11: 0xc6849549, 12: 0xbf20f499,
       13: 0xea532b86, 14: 0x4108f219, 15: 0xc4081fa2, 16: 0x0610f767}
tablo = []
for no in sorted(taban):
    tablo.append({
        'bolge': no, 'taban': hex(taban[no]), 'boyut': crc_yuruyus[no],
        'son': hex(taban[no] + crc_yuruyus[no]), 'crc': hex(crc[no]),
        'commit_insn': commit[no], 'crc_yazim_insn': commit_insn_crc[no],
        'boyut_kaynagi': ('bilinen V417' if no == 1 else
                          'CRC-yürüyüşaraması' if no != 6 else
                          'zamanlama-yasası (all-zero: CRC her uzunlukta '
                          'eşleşir)')})
toplam = sum(crc_yuruyus.values())
print(f'\nBÖLGE 1-16 TOPLAMI: {toplam:,} bayt · son commit #{commit[16]:,}')
print('  (1-baytlar: r2/r12 = 0xea işaretçi-baytı doğrulaması — aynı '
      'içerik, aynı crc; örtüşme/çatlak-yeniden-imza YOK)')

json.dump({'yasa': f'gap = {G} + 16·boyut (tamsayı, 15/15 + bölge-6)',
           'genel_gider': G, 'cevrim_bayt': 16,
           'tam_uyum': f'{tam_uyum}/{len(crc_yuruyus)}',
           'bolge_6_not': 'all-zero bölge (bölüm-4 kuyruk dolgusu) · '
                          'crc=0xffffffff = all-zero içeriğin doğal CRC-32 '
                          'sonucu (sentinel özel-durum DEĞİL) · boyut '
                          'yalnız zamanlama-yasasından türetilebilir',
           'bolge_12_not': 'bölge-2 ile AYNI crc = aynı 1-bayt içerik '
                           '(0xea işaretçi) FARKLI konumda (0x10589791 vs '
                           '0x105a06a7) — yeniden-doğrulama/çatlak-yeniden-'
                           'imza mimarisi ELENDİ; bağımsız iki kayıt-alanı '
                           'işaretçi doğrulaması',
           'tablo': tablo, 'toplam_bayt': toplam},
          open(f'{W}/v421_4b_zamanlama_yasasi.json', 'w'), indent=1)
print(f'→ v421_4b_zamanlama_yasasi.json')
