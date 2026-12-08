#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V432 kritik bulgular JSON'u — teslimat."""
import json
import shutil

W = '/home/z/my-project/work/v393'

BULGULAR = {
 'tur': 'V432',
 'b123_uc_eksen': {
  'denklem_konum_farki': 0,
  'crc_fark': 0,
  'zincir_fark': 0,
  'yasa': '123/123',
  'denklem': '43/43',
  'zincir': '8/8 boşluk',
  'commit': 102353298,
  'yuruyus_basi': 102274829,
  'taban': '0x10779921', 'boyut': 4904,
  'govde_hizi': '16.0 talimat/bayt (78.464/4.904)',
 },
 'b124_b132_bonus': {
  'dongu_sayisi': 9,
  'yasa': '124-132/132 (hepsi ÜÇ-EKSEN TAM)',
  'denklem': '44-52/52',
  'zincir': '9-17/17',
  'bedava_donguler': [
   {'b': 124, 'yuruyus': 102392792, 'taban': '0x10b7a147', 'boyut': 31712, 'commit': 102900189},
   {'b': 125, 'yuruyus': 102939683, 'taban': '0x10bb7f64', 'boyut': 1, 'commit': 102939704},
   {'b': 126, 'yuruyus': 102979198, 'taban': '0x1072fd58', 'boyut': 2509, 'commit': 103019347},
   {'b': 127, 'yuruyus': 103058841, 'taban': '0x10bb2239', 'boyut': 70, 'commit': 103059966},
   {'b': 128, 'yuruyus': 103099460, 'taban': '0x10bba1cc', 'boyut': 12, 'commit': 103099657},
   {'b': 129, 'yuruyus': 103139151, 'taban': '0x1056c839', 'boyut': 9580, 'commit': 103292436},
   {'b': 130, 'yuruyus': 103331930, 'taban': '0x10703cdb', 'boyut': 16307, 'commit': 103592847},
   {'b': 131, 'yuruyus': 103632341, 'taban': '0x100000dc (PE başlık bölgesi!)', 'boyut': 60, 'commit': 103633306},
   {'b': 132, 'yuruyus': 103672800, 'taban': '0x10bba140', 'boyut': 12, 'commit': 103672997},
  ],
  'ders': 'Y385 üst-seviyesi: bütçe 103,70M (en kötü durum gövdesi + '
          'SONRAKİ zincir + onun gövdesi) — 1 koşu = 10 üç-eksen',
 },
 'altinci_capa': {
  'ham_iz_tamband': '1.260.000/1.260.000 satır birebir [101.0M, 102.26M)',
  'olay_capalari': 'yazma/okuma/rdtsc/keylog önek birebir (4/4)',
  'not': 'tarihin en geniş ikili-katman çapası — önceki izin TAMAMI',
 },
 'uretici_yasamdongusu': {
  'bes_imza': 'EAX_kolu → ECX_kolu → RVA → CRC → TABAN',
  'dogrulama': '14/14 bant (13 v432u1 + GAP-4 v431u1)',
  'kelebek': 'RVA = NOT(ECX_kolu) ^ EAX_kolu = taban & 0xFFFFFF',
  'taban': 'TABAN = 0x10000000 | RVA (imge tabanı + RVA)',
  'crc_koku': "üretici yürüyüşten ÖNCE crc'yi [EBP+4]'e yazar — "
              "öz-checksum yasasının (132/132) KÖKÜ",
  'imza_sirasi': 'EAX < ECX < RVA < CRC < TABAN (yazma insn sırası) 14/14',
 },
 'kol_and_yasasi': {
  'formul': 'ECX_kolu = NOT([EBP]_eski) & NOT([EBP+4]_eski)',
  'komut_zinciri': '0x1059459c mov ecx,[ebp] → 0x105945a7 mov eax,[ebp+4] '
                   '→ 0x105a1088 not ecx → 0x105a108a not eax → '
                   '0x105a1090 and ecx,eax → 0x10b6bd91 mov [ebp+4],ecx',
  'dogrulama': '14/14 (b123 bandı keşfi + tüm bantlar)',
 },
 'm_0x0605aa20_cozumu': {
  'v431_iddiası': '0x0605aa20 "üretim zincirinden hesaplanıyor" — kalan bilinmeyen',
  'v432_gerçek': "SABİT DEĞİL — her bantta farklı: M_k = ECX_kolu_k − "
                 "tohum_k; 0x0605aa20 yalnız GAP-4 değeriydi "
                 "(0x0600962a − 0xfffaec0a)",
  'kanıt': '0x0605aa20 GAP-4 izinde 39.495 satırın HİÇBİRİNDE hiçbir '
           'yazmaçta görünmedi; yazma/okuma olaylarında da yok',
  'yanlis_okuma': 'V431-2d 0x106a0e62 "tohum+0x0605aa20 adımı" etiketi '
                  'yanlıştı — komut aslında junk: test bh,0xfa',
  'ders': 'Y392 — görünmeyen değer üzerine kurulan "üretilecek gizli '
          'değer" tezleri iz-taramayla çökertilir',
 },
 'isci_model_v3': {
  'sinif_dagilimi': {'TAM': 59, 'İMZA-KAÇAĞI': 46, 'YAPISAL-BAYTSIZ': 15},
  'varyant_avi': {'aday': 467, 'std_0x48': 263, 'dec': 87, 'dec2': 28,
                  'not': 16, 'kapanma': '%84 (4 dönüşüm sınıfı)'},
  'bl_rulo_istisna': {'sayı': 1, 'govde': 141193016,
                      'detay': 'AL_beklenen 0x27 · BL 0xc0→0xc1 (+1 artış '
                               '— XOR-rulo 0xe7 değil)'},
  'not': 'bayt borusu TEK gramer değil: 0x48 + dec + dec2 + not — '
         'model v3 çok-sınıflı',
 },
}
json.dump(BULGULAR, open(f'{W}/v432_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
shutil.copy2(f'{W}/v432_kritik_bulgular.json',
             '/home/z/my-project/download/v432_kritik_bulgular.json')
print('→ v432_kritik_bulgular.json (work + download)')
