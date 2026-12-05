#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V411-5: Kritik bulgular + görev çıktıları JSON'ları (teslimat üretimi)."""
import json

envanter = json.load(open('/home/z/my-project/work/v393/v411_2a_bolge_envanter.json'))
sing = json.load(open('/home/z/my-project/work/v393/v411_3e_sing_bolge_semantigi.json'))

kanitli = sum(1 for x in envanter if x['bas'])
gomulu = sum(1 for x in envanter if x['beklenen_erken_yazim'])
toplam_bayt = sum(x['boyut'] for x in envanter if x['boyut'])

kritik = {
    'tur': 'V411 kritik bulgular',
    'tarih': '2026-12-05',
    'onceki': 'V410 (GitHub 8a70e88..0aa630e)',
    'bulgular': [
        {
            'no': 1,
            'baslik': 'MOB TAM YAŞAM DÖNGÜSÜ İLK KEZ UÇTAN UCA — DOĞAL BİTİŞ #128,178,817',
            'icerik': 'v411k1 (bütçe 145M) emülasyonu hiç kesilmedi: giriş → açılma → SVM → '
                      '197-bölge süpürme (#840k-#120.49M) → kaskad (#120.5M-#128.18M) → '
                      'LoadLibraryA → MessageBoxW "File corrupted!" (#128,141,565) → FreeLibrary '
                      '→ epilogue (pop ailesi + popfd + ret @0x10b52517) → TEMİZ ÇIKIŞ. '
                      'v410k3 (#128,115,515) ve v410k1 bütçe-kesintilerinden farklı olarak bu '
                      'koşu DLL\'in kendi sonuna ulaştı: kaskad SONLU (toplam 7.69M talimat).',
            'kanit': 'v411k1 log: son 20 talimat = fonksiyon epilogu + ret; '
                     'v372a_sonuc.json api listesi (LoadLibraryA→MessageBoxW→FreeLibrary); '
                     'olay_ring başlığı: MessageBoxW metni tam kayıtlı.',
        },
        {
            'no': 2,
            'baslik': 'KASKAD = 2 SON VM-KOD KONTROLÜ (motor-3 + motor-2) — "3-motor kaskadı" düzeltmesi',
            'icerik': 'CRCFETCH [#120.4M+] kanalı kesin sayıyı verdi: kaskad fazında YALNIZCA iki '
                      'motor çağrısı var. M3: [0x10719ff1, 0x1071a666) = 1.653 B (retard1 VM-kod '
                      'bölgesi) → sonuç 0x28381adf → [0x2f7104] (yazım EIP 0x1060b35b mov [edi],edx; '
                      'final not edx). M2: [0x10b8281f, 0x10b82942) = 291 B → sonuç 0xcbb5bcb2 → '
                      '[0x2f70f8] (yazım EIP 0x10700585 mov [esi],edx; final not edx). Kalan 7.6M '
                      'talimat = VM/İAT/ortam işi (İAT turları #120.55M/#127.48M/#128.03M, '
                      'LoadLibraryA, GetProcessWindowStation/GetUserObjectInformationW anti-sandbox, '
                      'GetModuleFileNameW, IsWow64Process) — motor DEĞİL. V410\'un "motor-2/3 baskın '
                      'faz" resmi düzeltildi: motorlar fazın yalnızca son 54k talimatında.',
            'kanit': 'v411k1_crc_fetch.json: 3.888 kayıt = M3 1.653 + M2 291 (okuyucu) × 2 (tablo); '
                     'yaz_pencere: 0x1060b35b × 1, 0x10700585 × 1; her iki bölgenin statik CRC\'si '
                     'yakalanan sonuçla BİREBİR (formül kanıtı).',
        },
        {
            'no': 3,
            'baslik': 'ÜÇ MOTORUN FORMÜLÜ STATİK KAPANDI — CRC-32(init=0, final NOT)',
            'icerik': 'M1: state=ECX, idx=(state^bayt)&FF, tablo 0x1075d7e0 (maskeli, maske '
                      '0x23824eda), state\'=master[idx]^(state>>8), sonuç = state^0xFFFFFFFF, yazım '
                      '0x106141e9 [ebp]. M2: aynı formül, EDX=durum, EAX=işaretçi, ECX=geri-sayaç, '
                      'tablo 0x10780a9c, maske 0x3c791347. M3: EDX=durum, ECX=işaretçi, EAX=geri-'
                      'sayaç, tablo 0x10572628, maske 0x6426319e. Üçünde de init=0, final = not '
                      '(=^0xFFFFFFFF). Tek-adım kanıtı: bölge-83\'ün son okumasındaki ECX + son bayt '
                      '→ bir güncelleme → yazım#83 değeri 0x8c001017 birebir; M2/M3 bölgelerinin '
                      'statik CRC\'leri yakalanan sonuçlarla birebir. Boş bölge değeri 0xffffffff = '
                      'init(0)^final — açıklamdı.',
            'kanit': 'v411_1b (K1 tek-adım) + v411_1c (T1 bölge-1, T2 dev bölge) + '
                     'v411_1d (M2/M3 statik birebir); tablo tabanları okuma adreslerinden '
                     '(idx 0-255) doğrudan görüldü.',
        },
        {
            'no': 4,
            'baslik': '197/197 BÖLGE TAM ÇÖZÜLDÜ — [başl,son) + CRC statik/runtime KANITLI',
            'icerik': 'Her bölgenin başlangıcı prep slot-yazımlarında bulundu ve CRC(statik baytlar) '
                      '== yazılan değer ile kanıtlandı: 192 statik + 5 PE-başlık bölgesi (4 statik '
                      'başlık + 1 çalışma-zamanı başlık — yükleyici başlığı yamalar). Toplam süpürülen: '
                      '7.011.992 bayt (12.57MB imajın %55.8\'i). Bölge boyutları: min 1 B (bölge-2: '
                      '[0x10589791, 0x10589792)!) — maks 3.910.883 B (bölge-84 dev). En büyükler: '
                      '84 (3.91M), 72 (491K — ara-1 boşluğu), 71 (96K), 162 (86K), 116 (80K). '
                      'PE başlığı parça parça süpürülür: DOS başlığı 28 B [0x10000000,0x1000001c), '
                      'PE imza+file-header 152 B, veri-sözlüğü dilimleri 32/64 B.',
            'kanit': 'v411_2a_bolge_envanter.json (197 satır: insn, crc, bas, son, boyut, '
                     'erken-yazımlar); bölge-138 imgfull dökümünden runtime başlıkla kanıtlandı.',
        },
        {
            'no': 5,
            'baslik': 'GÖMÜLÜ BEKLENEN-CRC: 197/197 — 0xba42e463 KALIBI GENELLEDİ',
            'icerik': 'Her bölgenin CRC değeri, hesaplamadan ÖNCE yığına yazılıyor: [0x2f7a80] '
                      '(beklenen yuvası; 194 kez) + [0x2f7b58] (hazırlık; 388 kez). Zamanlama modeli '
                      'KANITLI: bölge penceresi = 35.750 (prep: tanımlayıcı-akış VM işi + parametre '
                      'yazımı) + boyut×16 (motor) + ~3.800 (sarmalama) — 191 bölgede ortanca hata '
                      '%0.03 (tümü <%1). Erken yazım Δ=35.750\'de = motor başlamadan → değer akıştan '
                      'geliyor = GÖMÜLÜ. Süpürmenin tamamının beklenen-CRC\'leri şifreli tanımlayıcı '
                      'akışına [0x106f10dc+) gömülü.',
            'kanit': 'v411_2a erken-yazım taraması (197/197) + zamanlama modeli (191/191 <%1 hata); '
                     'karşılaştırma okumaları: yazımdan ~24 talimat sonra [0x2f7b58]@0x105f1b25, '
                     '[0x2f7a80]@0x106b6122+0x10bf92a1 (eşit→devam).',
        },
        {
            'no': 6,
            'baslik': 'DEV BÖLGE TAM KAPANDI: [0x1078a33b, 0x10b4501e) = 3.910.883 B',
            'icerik': 'V410 tahmini "~4.17M bayt / 0x10749c6d başlangıç" düzeltildi: gerçek '
                      '[başlangıç, bitiş) = [0x1078a33b, 0x10b4501e) — yazım#83\'ten (#29,322,267) '
                      'sonraki İLK M1 veri-okuması başlangıcı verir (kesintisiz +1 yürüyüş 5514/5514, '
                      '16.0 insn/bayt), eax@yazım#84 = 0x10b4501e sonu verir. Statik CRC = yazım#84 '
                      'değeri 0x389ecd08 BİREBİR. 0x10749c6d adayı çürütüldü.',
            'kanit': 'v411k2_crc_fetch.json (#29,361,761 ilk okuma) + v411_1c T2 statik CRC birebir.',
        },
        {
            'no': 7,
            'baslik': 'SING TANIMLAYICI ADAYI = BÖLGE TANIMLAYICI AKIŞI (anahtar çizelgesi DEĞİL)',
            'icerik': '[0x10ae344f, 0x10ae35d1) 76-77 (dword,byte) çifti = SING\'in süpürme bölge '
                      'listesi (MOB [0x106f10dc+) yasasının aynası). Kanıt zinciri: (a) aday blok '
                      'statikte şifreli (dword imaj-içi 0/77); (b) aday adresi geçişlerde akış '
                      'işaretçisi olarak slota yazılır (0x10ae344f @#445,754 slot60, 0x10603f6a '
                      'ikinci aday); (c) geçiş slot-yazımlarındaki imaj adresleri kapı-okuyucunun '
                      '(0x106ff6a6) süpürdüğü bölge BAŞLANGIÇLARIyla birebir eşleşir: 0x10509888, '
                      '0x10bc2638, 0x10bc2660, 0x10bc26b0; (d) geçişlerde (başl,son) çiftleri: '
                      '0x1054da6b→0x1054dd55 (746 B), 0x10a9de17→0x10a9e225 (1038 B), '
                      '0x1077d027→0x1077d461 (1082 B). SING süpürmesi (5M pencere): 16 kesintisiz '
                      'bölge, 226.347 bayt — süreklilik V412. SING motoru aynı aile: okuyucu '
                      '0x1076e177, tablo 0x10bc4210, maske 0x384a30e7, EAX=durum/ECX=işaretçi/'
                      'EDX=geri-sayaç.',
            'kanit': 'v411_3c/3d/3e: statik şifre kanıtı + geçiş-slot eşleşmesi (4 bölge başı '
                     'birebir) + 16-segment bölge haritası.',
        },
        {
            'no': 8,
            'baslik': 'AŞAĞI-YÜRÜYEN ŞİFRELİ PARAMETRE LİSTESİ MİMARİSİ (kaskad orkestrasyonu)',
            'icerik': 'Motor çıkış yolları çözüldü: M2 çıkışı = sonuç [esi] (popped) + lea edi,[edi-4] '
                      '+ mov ecx,[edi] + xor ecx,ebx (sonraki parametre aşağı-yürüyen listeden EBX '
                      'anahtarıyla çözülür); M3 çıkışı = sonuç [edi] + lea esi,[esi-4] + mov ecx,[esi] '
                      '+ xor ecx,ebx. Anahtarlar faz-başına: süpürme EBX=0xef340745 (197 yazımın '
                      'tamamında sabit), M2 EBX=0x24e40777, M3 EBX=0xf3faa6e0 — her motor kendi '
                      'liste-anahtarıyla çalışır. SING\'in aşağı-yürüyen (dword,byte) akışıyla aynı '
                      'aile deseni (çapraz-DLL mimari yasası).',
            'kanit': 'statik disasm (doğru eşleme): 0x1070057b-0x1070059f (M2), 0x1060b355-0x1060b37e '
                     '(M3); CRCFETCH kayıtlarındaki EBX değerleri.',
        },
        {
            'no': 9,
            'baslik': 'VA→DOSYA-OFSET BÖLÜM-EŞLEME DERSİ (kök-hata düzeltmesi)',
            'icerik': 'UNPACKED dökümler RAW düzende (RP≠VA): .text VA=0x1000/RP=0x6b1000 vb. Düz '
                      'VA-0x10000000 eşlemesi YANLIŞ baytları okutur — bu turun ilk statik '
                      'denemeleri (bölge-1 CRC, tanımlayıcı decode, motor disasm çöpü) bu yüzden '
                      'başarısız. Doğru eşlemeyle: disasm çalışma-zamanıyla birebir, CRC\'ler '
                      'birebir, akış decode anlamlı. V409-öncesi betiklerde bölüm eşlemesi zaten '
                      'vardı (v409_0b_pe_bolumler) — yeni betiklere taşınırken kaybolmuştu.',
            'kanit': 'v411_0e bölüm tabloları (üç dosya da FARKLI) + v411_1c düzeltme sonrası tüm '
                     'eşleşmeler.',
        },
        {
            'no': 10,
            'baslik': '"File corrupted!" KAPISININ TAM ZAMANI + İÇERİĞİ',
            'icerik': 'MessageBoxW @#128,141,565: "File corrupted! This program has been '
                      'manipulated and maybe it\'s infected by a Virus or cracked. This file won\'t '
                      'work anymore." (MB_OK=0x10, caption stack 0x2f711c, text 0x2f792c). 197 bölge '
                      'süpürmesi + M2/M3 kontrolleri geçildiği halde mesaj çıkıyor → başarısız '
                      'kontrol süpürme-dışı bir doğrulama (adaylar: LoadLibraryA sahte modülü '
                      '0x77a00000, GetModuleFileNameW emüle yolu, GetUserObjectInformationW yanıtı, '
                      'M2/M3 beklenenleri) — hangisi olduğu V412 sorusu.',
            'kanit': 'v411k1 olay_ring başlığı (tam metin) + api listesi sırası.',
        },
    ],
    'duzeltmeler': [
        'V410 "süpürme-sonrası = 3-motor baskın kaskad" → motorlar yalnızca son 54k talimat; önce 7.6M VM/İAT/ortam işi',
        'V410 "dev bölge ~4.17M bayt / başlangıç 0x10749c6d adayı" → 3.910.883 B / 0x1078a33b (CRC birebir)',
        'V410 "62.6M boşluk = motor-1 kesintisiz" → doğru kalan kısmıyla: boşluğun tamamı dev bölge tek-geçişi (boyut netleşti)',
        'Statik denemelerin ilk başarısızlığı (bu tur) → bölüm-eşleme hatası; düzeltildi',
        '"0xffffffff CRC = boş bölge" → init(0)^final(NOT) değeri; bölge-6 [0x10c002a0,0x10c002a8) 8 B gerçek bölge',
    ],
    'anlayis_payi': 'MOB ~%99,999+ (kalan: M2/M3 parametre-liste yerleşimi, File-corrupted tetikleyicisi, 0x1db0/0x1db1 kimliği) · SING ~%99,5+ (kalan: tam bölge listesi >5M penceresi, liste şifresi, k_design)',
}

ciktilar = {
    'gorev_1_kaskad': {
        'sonuc': 'KAPANDI — kaskad SONLU (7.69M insn), 2 motor çağrısı, sonuç hedefleri + yazım EIP\'leri + formüller statik kanıtlı; doğal bitiş + "File corrupted!" yakalandı',
        'motor_3': {'bolge': '[0x10719ff1, 0x1071a666)', 'boyut': 1653, 'sonuc': '0x28381adf',
                    'hedef': '[0x2f7104]', 'yazim_eip': '0x1060b35b', 'anahtar_ebx': '0xf3faa6e0',
                    'insn': '#128,066,676-#128,096,412'},
        'motor_2': {'bolge': '[0x10b8281f, 0x10b82942)', 'boyut': 291, 'sonuc': '0xcbb5bcb2',
                    'hedef': '[0x2f70f8]', 'yazim_eip': '0x10700585', 'anahtar_ebx': '0x24e40777',
                    'insn': '#128,114,914-#128,120,714'},
        'kalan': 'M2/M3 şifreli parametre-listelerinin girdi yerleşimi (lea -4/xor ebx) ve File-corrupted tetikleyicisi',
    },
    'gorev_2_beklenen_crc': {
        'sonuc': 'KAPANDI — 197/197 gömülü beklenen-CRC erken yazımı; 197/197 bölge [başl,son) CRC-kanıtlı; zamanlama modeli 35.750+16×boyut+3.800 (hata ortanca %0.03); karşılaştırma okuma EIP\'leri 0x105f1b25/0x106b6122/0x10bf92a1',
        'toplam_supurulen_bayt': toplam_bayt,
        'kanitli_bolge': f'{kanitli}/197',
        'gomulu_beklenen': f'{gomulu}/197',
        'envanter_dosya': 'v411_2a_bolge_envanter.json (197 satır)',
    },
    'gorev_3_sing': {
        'sonuc': 'KAPANDI (semantik) — tanımlayıcı adayı = bölge tanımlayıcı akışı; 16 bölge/226.347 B haritası (5M pencere); süreklilik V412',
        'detay_dosya': 'v411_3e_sing_bolge_semantigi.json',
        'motor': {'okuyucu': '0x1076e177', 'tablo': '0x10bc4210', 'maske': '0x384a30e7'},
    },
    'gorev_4_dev_bolge': {
        'sonuc': 'KAPANDI — [0x1078a33b, 0x10b4501e) = 3.910.883 B; statik CRC 0x389ecd08 birebir; başlangıç yazım#83 sonrası ilk okumadan, bitiş eax@#84\'ten',
    },
    'gorev_5_orijinal_dosya': {
        'sonuc': 'HAZIRLIK — Joe Sandbox 1413717 CF-duvarlı teyit (executive rapor URL bulundu); elitepvpers/UC/metin2hub CF+oturum; bazaar/VT\'de hash yok → insan-oturum hedef listesi kesinleşti',
    },
    'kosular': [
        {'etiket': 'v411k1', 'butce': 145_000_000, 'gerceklesen': 128_178_817, 'kanallar': 'CRCFETCH(M2+M3 okuyucu+tablo) YAZP RINGEIP CRCWRITE', 'not': 'DOĞAL BİTİŞ — tam yaşam döngüsü'},
        {'etiket': 'v411k2', 'butce': 29_450_000, 'gerceklesen': 29_450_000, 'kanallar': 'CRCFETCH(M1 #29.31M-29.45M) YAZRING=1M CRCWRITE', 'not': 'dev başlangıç + erken yığın yazımları'},
        {'etiket': 'v411k3', 'butce': 121_000_000, 'gerceklesen': 122_698_042, 'kanallar': 'CRCFETCH(M1 #91.75M-92.1M) IMGDUMPFULL@91.94M YAZRING=1.2M', 'not': 'dev sonu + runtime imaj + tüm süpürme yığın yazımları'},
        {'etiket': 'v411s1', 'butce': 5_000_000, 'gerceklesen': 5_000_000, 'kanallar': 'CRCFETCH(SING 3 okuyucu) YAZP', 'not': 'SING bölge haritası 453.742 okuma'},
    ],
    'toplam_emulasyon': '283,118,859 talimat (4 koşu)',
}

json.dump(kritik, open('/home/z/my-project/download/v411_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
json.dump(ciktilar, open('/home/z/my-project/download/v411_gorev_ciktilari.json', 'w'),
          indent=1, ensure_ascii=False)
# bölge envanterini de teslimata kopyala
import shutil
shutil.copy('/home/z/my-project/work/v393/v411_2a_bolge_envanter.json',
            '/home/z/my-project/download/v411_bolge_envanteri.json')
shutil.copy('/home/z/my-project/work/v393/v411_3e_sing_bolge_semantigi.json',
            '/home/z/my-project/download/v411_sing_bolge_semantigi.json')
print('OK: v411_kritik_bulgular.json · v411_gorev_ciktilari.json · v411_bolge_envanteri.json · v411_sing_bolge_semantigi.json')
print(f'kanıtlı bölge: {kanitli}/197 · gömülü: {gomulu}/197 · toplam: {toplam_bayt:,} B')
