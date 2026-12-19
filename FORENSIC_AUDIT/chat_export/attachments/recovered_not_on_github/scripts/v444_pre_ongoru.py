#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V444-PRE: ÖNCÜL ÖNGÖRÜ DOSYASI — v444u1 izi analiz edilmeden ÖNCE (Y398).
V443 bulguları: yürüyüş bölgesi b197'de BİTTİ (+39,494 zincir kanunu 81
blok sonra kırıldı) · 6 far-jmp geçişi + yeni faz (stack-tarama 8.183× ·
sabit-kontrol 3.846× · B=0 sentinel · son EIP 0x106c2047).

BLOK-ZİNCİRİ ÖNGÖRÜ MAKİNESİ DURDU — V444'ün öngörü tipi DEĞİŞTİ:
determinizm-öngörüleri (Y422). v443u1'in bilinen tüm dönüm noktaları
v444u1'de AYNI talimat numaralarında yeniden üretilMELİ:
  1) ON SEKİZİNCİ tam-band çapası: v444u1 ⊇ v443u1 — 21.700.000 satır;
  2) 6 geçiş çifti aynı konumlarda (120.851.633→121.342.076 vb.);
  3) B=0 sentinel @123.207.352 (P=Q=0xFFFFFFFF);
  4) b193-b197 beş üç-eksen + b197 komiti @120.489.888 (yeniden üretim);
  5) yeni faz döngü profilleri (8.183× stack-tarama · 3.846× sabit-kontrol);
  6) keşif-öngörüsü: 124.815.515'ten sonrası (bütçe 130M ile +5,2M talimat)
     — yeni fazın gelişimi: yeni yürüyüş bölgesi mi, el-sıkışma mı, bölüm
     deşifresi mi, bitiş mi?
"""
import gzip
import hashlib
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

T1 = json.load(open(f'{W}/v443_1_b193_test.json'))
YF = json.load(open(f'{W}/v443_3_yeni_faz.json'))
DK = json.load(open(f'{W}/v443_2_delta_kokeni.json'))

# v443u1 iz sha (8b kaydından)
IZ_SHA = json.load(open(f'{W}/v443_iz_sha.json'))

# son komit/yürüyüş doğrulama malzemesi
son_komit = T1['iz']['commitler'][-1]
dongu_son = T1['donguler'][-1]

SONUC = {
    'yazim_zamani': time.strftime('%Y-%m-%d %H:%M:%S'),
    'epok': time.time(),
    'disiplin': 'Y422 — v444u1 izi OKUNMADAN yazıldı; blok-zinciri öngörü '
                'makinesi bölge-sonu nedeniyle DURDU — öngörü tipi: '
                'determinizm + keşif',
    'determinizm_ongoruleri': {
        'on_sekizinci_capa': {
            'beklenen': 'v444u1 [101.0M, 124.8M) öneki == v443u1 TAMAMI — '
                        '21.700.000 satır satır-satır birebir',
            'v443u1_sha256_txt': IZ_SHA['sha256_txt'],
            'v443u1_satir': IZ_SHA['satir']},
        'gecis_ciftleri': {
            'beklenen': [g['atlama_öncesi'] for g in YF['gecis_donguleri']],
            'not': '6 far-jmp geçişi aynı talimat konumlarında'},
        'b0_sentinel': {'beklenen_insn': 123_207_352,
                        'beklenen_deger': 'B=0x00000000 (P=Q=0xFFFFFFFF)'},
        'blok_yeniden_uretimi': {
            'b193_komit': 119_807_236, 'b197_komit': son_komit[0],
            'beklenen': 'b193-b197 beş üç-eksen aynı konum+crc değerleriyle'},
        'faz_profilleri': {
            'stack_tarama': '8.183× (0x10581137 ailesi)',
            'sabit_kontrol': '3.846× (cmp ebp, 0x44c220fe)',
            'not': 'v443u1''deki yürüyüş-sonrası 2.210.111 talimat aynen'}},
    'kesif_ongorusu': {
        'butce': 130_000_000,
        'gerekce': 'v443 koşusu 124.815.515''te bütçeyle durdu — yeni faz '
                   'ortasındaydı; +5,2M talimat fazın gelişimini gösterir '
                   '(azalan boşluk dizisi 490K→90K yakınsama işareti)',
        'senaryolar': ['yeni yürüyüş bölgesi başlangıcı (b198+ başka '
                       'tablodan)', 'el-sıkışma (0x042bb869 mini-host)',
                       'bölüm-deşifre fazı', 'temiz bitiş (DllMain dönüşü)'],
    },
    'analiz_hedefleri': [
        'stack-tarama döngüsü semantiği: [esp+0x60] karşılaştırması ne '
        'tarıyor (yığın geri-sarma? TEB?)',
        'cmp ebp, 0x44c220fe — sabitin kimliği (çıplak dosyada aranacak)',
        'Q=0 kısa-yolu: b196/b197 bölge-eşleşmeli (δ=gövde); yalnız gövde≤4 '
        'blokları (b180/b185) bölge-dışı — trivial üretim',
        '124.8M sonrası faz gelişimi',
    ],
    'temel_kayitlar': {
        'b197_komit_insn': son_komit[0],
        'b197_komit_crc': hex(son_komit[1]),
        'b197_govde': dongu_son['boyut'],
        'bolusum_yasasi': 'gövde = Q|δ — 18/18 (V443-2)',
        'delta_enjeksiyon': '0x106b7174-87 (not eax → and ecx,eax)',
    },
}
json.dump(SONUC, open(f'{W}/v444_pre_ongoru.json', 'w'), indent=1)
print(f'→ v444_pre_ongoru.json (Y422 — determinizm + keşif, zaman damgalı, '
      f'{time.time()-t0:.0f} sn)')
print('dönüm noktaları:', len(SONUC['determinizm_ongoruleri']['gecis_ciftleri']['beklenen']),
      'geçiş ·', SONUC['determinizm_ongoruleri']['faz_profilleri'])
