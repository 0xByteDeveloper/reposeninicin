#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V443-7b: TAMAMLANMA + KRİTİK BULGULAR (b193/b194 + bölge-sonu turu)."""
import json

D = '/home/z/my-project/download'
MOB_V442, SING_V442, GENEL_V442 = 100.0, 93.5, 97.4

MOB_V443 = 100.0     # zirve — 5 üç-eksen + 8. komit öncülü + 8. TABAN öncülü
                     # + YÜRÜYÜŞ BÖLGESİ SONU (b197) keşfi + 17. çapa
SING_V443 = 94.0     # Q|δ=gövde bölüşümü 18/18 evrensel + δ enjeksiyon
                     # noktası (0x106b7174-87) + üçüncü De Morgan halkası
GENEL_V443 = round(MOB_V443 * 0.6 + SING_V443 * 0.4, 1)

tam = {
    'tur': 'V443 tamamlanma analizi (Katman 2 — Y375 etiketi) — b193/b194 + '
           'bölge-sonu turu',
    'katman_2': {
        'MOB': {'V442': MOB_V442, 'V443': MOB_V443,
                'kazanim': 'b193-b197 BEŞ üç-eksen (yasa 197/197 · denklem '
                           '117/117 · zincir 90/90) · b193 komit ÖNCÜL '
                           'BİREBİR (konum 119.807.236 + crc 0x4478552e — '
                           'SEKİZİNCİ tur) · b194 TABAN ÖNCÜL BİREBİR '
                           '(0x10605e38 — SEKİZİNCİ koşu-öncesi taban) · ON '
                           'YEDİNCİ tam-band çapa 18.780.000/18.780.000 (on '
                           'ikinci kez) · **YÜRÜYÜŞ BÖLGESİ SONU: b197** — '
                           '+39.494 zincir kanunu b116''dan beri ilk kez '
                           'kırıldı; 6 far-jmp segment geçişi + yeni faz'},
        'SING': {'V442': SING_V442, 'V443': SING_V443,
                 'kazanim': 'Q|δ = gövde BÖLÜŞÜM YASASI 18/18 (13/13 v442u1 '
                            '+ 5/5 v443u1 — b193 iki izde çapraz) · δ '
                            'enjeksiyon noktası: 0x106b7174-87 (not eax → '
                            'and ecx,eax → staging) — in1 = ecx&~x üçüncü '
                            'De Morgan halkası (w=~(P|q), Q=gövde&~in1, '
                            'in1=ecx&~x) · üretim hattı 0x106b7161-6f → '
                            '0x106bea8b → 0x10be9651-69 boru hattı tanımlandı'},
        'GENEL': {'V442': GENEL_V442, 'V443': GENEL_V443,
                  'formul': 'MOB×0.6 + SING×0.4'},
    },
    'yeni_faz_bulgesi': {
        'olay': 'b197 komitinden (+39.494) sonra b198 yürüyüşü YOK — 81 '
                'blokluk kesintisiz zincir b116→b197''de tamamlandı',
        'gecisler': '6 far-jmp (0xEA 33 00) + 6 segment-yükleme (0x8E) — '
                    '~2.116.000 sayılmayan talimat; boşluklar 490K/541K/'
                    '666K/237K/90K/90K (azalan)',
        'faz_profil': 'stack-tarama döngüsü 8.183× (0x10581137→0x10bef3ba→'
                      '0x1056e150 push/ret) + sabit-kontrol döngüsü 3.846× '
                      '(cmp ebp, 0x44c220fe) · B=0x00000000 sentinel '
                      '(@123.207.352 — P=Q=0xFFFFFFFF girdisi) · son EIP '
                      '0x106c2047: mov [esi],edx (yazma)',
        'v444_hedefi': 'yeni fazın gelişimi: bütçe 128M+ — yeni yürüyüş '
                       'bölgesi mi, el-sıkışma mı, bölüm-deşifre mi?',
    },
    'kalan_basliklar': [
        'payload (post-OEP, host EXE) — indirme 26. tur sürüyor',
        'yeni fazın kimliği (b197 sonrası) — V444 ana hedefi',
        'Q=0 kısa-yolu (b180/b185/b196/b197 — Q=0 bloklarında bölge '
        'eşleşmesi yok; trivial üretim yolu)',
        'kampanya SING shard-0 sürüyor (hit 0)',
    ],
    'v444_onerisi': [
        'yeni faz uzatma koşusu (bütçe 128M+ · TRACE_FROM=101.0M — ON '
        'SEKİZİNCİ çapa 21.700.000 satır)',
        'stack-tarama döngüsünün semantiği (8.183 iterasyon — ne tarıyor?)',
        'cmp ebp, 0x44c220fe sabit-kontrolün kimliği',
        'Q=0 kısa-yolunun bulunması (bölge-dışı üretim)',
    ],
}
json.dump(tam, open(f'{D}/v443_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print(f"MOB {MOB_V442}→{MOB_V443} · SING {SING_V442}→{SING_V443} · "
      f"GENEL {GENEL_V442}→{GENEL_V443}")

bulgular = {
    'tur': 'V443',
    'b193_komit_oncul': {
        'konum_ongoru': 119807236, 'konum_gercek': 119807236,
        'crc_ongoru': '0x4478552e', 'crc_gercek': '0x4478552e',
        'sonuc': 'BİREBİR — SEKİZİNCİ tur üst üste komit ÖNCÜLÜ '
                 '(b141→b193 zinciri)',
        'uc_eksen': 'TAM (gövde 29.110 · 465.760 talimat = modelin %33,65''i)',
    },
    'b194_taban_oncul': {
        'ongoru': '0x10605e38', 'gercek': '0x10605e38',
        'sonuc': 'BİREBİR — SEKİZİNCİ koşu-öncesi TABAN (b148…b194)',
        'w_b193': '0x44a65ff6 r=7 @119.337.939 — shld kökü Y407 çözümüyle '
                  'DOĞRUDAN birebir (tümleyen değil)',
    },
    'b193_b197_bes_uc_eksen': {
        'ozet': 'b193 (29.110) · b194 (16.308) · b195 (12) · b196 (16.421) · '
                'b197 (50) — üç-eksen TAM',
        'yasa_seri': '197/197 · denklem 117/117 · zincir 90/90 — çatlak yok',
    },
    'yuruyus_bolgesi_sonu': {
        'bulgu': 'b197 = bölge sonu — +39.494 zincir kanunu b116''dan beri '
                 'İLK KEZ kırıldı (81 blok kesintisiz)',
        'gecisler': '6 far-jmp + 6 segment-yükleme · ~2,116M sayılmayan '
                    'talimat · boşluklar 490K→90K azalan',
        'faz': 'stack-tarama 8.183× (lea eax,[esp+0x60] → cmp esi,eax → '
               'push edi/ret) + sabit-kontrol 3.846× (cmp ebp,0x44c220fe) · '
               'B=0 sentinel (P=Q=0xFFFFFFFF) · son EIP 0x106c2047 mov '
               '[esi],edx',
        'onem': 'bütünlük-yürüyüşü tamamlandı — bütünlük mimarisinin '
                'arkasındaki faza İLK kez girildi',
    },
    'q_delta_bolusum_yasasi': {
        'formul': 'gövde = Q | δ (bit-bölüşüm — gövde bitleri Q ve δ '
                  'arasında tükenir)',
        'kanit': '13/13 (v442u1: b179-b193) + 5/5 (v443u1: b193-b197) = '
                 '18/18 — b193 iki izde çapraz doğrulandı',
        'ornek': 'b179: 28.529 = 27.408|1.121 · b193: 29.110 = 8.192|20.918',
        'onem': '~w = P+Q aritmetik yasasının gövde-yanı muadili — Q ≤ gövde '
                've δ ⊆ gövde yasalarının üst-yasası',
    },
    'delta_enjeksiyon_noktasi': {
        'bölge': '0x106b7174-87: test cl,bl → not eax → cmp dx,0x7dd6 → '
                 'cmc → test bp,di → and ecx,eax → mov [ebp+4],ecx',
        'formul': 'in1 = ecx & ~eax_girdisi — ÜÇÜNCÜ De Morgan halkası '
                  '(w=~(P|q) · Q=gövde&~in1 · in1=ecx&~x)',
        'boru_hatti': '0x106b7161-6f (ror/add/neg/rol aritmetiği) → '
                      '0x106bea8b → Q-bölgesi 0x10be9651-69 — üretim hattı '
                      'tanımlandı',
        'seri': 'b193-b197''nin TÜMÜNDE aynı yazar @0x106b7187 — '
                'blok-bağımsız sabit üretim noktası',
    },
    'on_yedinci_capa': {
        'ham_iz_tamband': '18.780.000/18.780.000 satır birebir [101.0M, '
                          '119.78M) — önceki izin (v442u1) TAMAMI; on ikinci '
                          'kez üst üste',
        'olay_capalari': '4/4 (v443u1↔v442u1 — doğru çift) · iz 21.700.000 '
                         'satır · Δ≠1 = 12 (6 geçiş boşluğu — bölge-sonu '
                         'olayı, çapa aralığında 0)',
    },
    'a_cizelge_ve_rva': {
        'a_cizelge': '65/65 (b133-b197) · ÖNCÜL b194 1/1',
        'rva_cevrim': 'b194-b197 = 4/4 · toplam seri 56/56',
        'b_formul': '15/15 · toplam 215/215',
    },
    'v443_ongorusu_v444': {
        'durum': 'blok-zinciri öngörü makinesi DURDU — b198 yok (bölge sonu)',
        'yeni_hedef': 'yeni fazın gelişimi (bütçe 128M+) + stack-tarama '
                      'döngüsü semantiği + 0x44c220fe sabit-kontrolü',
    },
}
with open(f'{D}/v443_kritik_bulgular.json', 'w') as f:
    json.dump(bulgular, f, indent=1, ensure_ascii=False)
print('→ v443_tamamlanma_analizi.json + v443_kritik_bulgular.json')
