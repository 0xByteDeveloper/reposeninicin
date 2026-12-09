#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-7: KRİTİK BULGULAR + TAMAMLANMA ANALİZİ (teslimat üretici)."""
import json
import time

D = '/home/z/my-project/download'
W = '/home/z/my-project/work/v393'

bulgular = {
    'tur': 'V446',
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'altyapi_kurtarma': {
        'olay': 'sandbox geri-dönüşümü #3 (work/binaries + izler silindi)',
        'kanit': 'GitHub arşivi (3f78f07) tam klon → 118 dosya geri + '
                 '4 iz split-birleşim × açılım-sha BİREBİR (v442u1 '
                 '63406cfc · v443u1 6e0ed5c5 · v444u1≡v445u1 9db0edf9 — '
                 'verdikt determinizmi geri doğrulandı) + v414s3 '
                 'deterministik üretim (sha c7b759c8) + smoke EP '
                 '0x1078777d + SING kampanya ckpt 363''ten devam',
        'onem': 'üçüncü geri-dönüşüme rağmen kanıt zinciri KESİNTİSİZ — '
                'sha-temelli arşiv disiplini çalışıyor',
    },
    'hesaplanmis_dispatch': {
        'olay': 'stack-VM handler zinciri GÖRELİ hesaplanmış dispatch',
        'kanit': 'L1 22.316/22.316 · L2 11.248/11.248 ardışık handler '
                 'farkı görece-küçük ofset (0 MUTLAK) + iz örneği: esi '
                 '0x1074e87f + delta 0x48553b = 0x10bd3dba = sonraki '
                 'dispatch hedefi (birebir) · gövde sonu imzası: '
                 'xor ebx,reg + add esi/edi,reg',
        'onem': 'ŞİFRELİ AKIŞ KENDİ KENDİNİ ÇÖZEN BYTECODE — opcode '
                'akışı = veri akışı; handler dizisi çözülen değerlerden '
                'hesaplanıyor (V446-1b, Y426)',
    },
    'handler_govde_semantigi': {
        'olay': '105 L1 + 113 L2 handler TAM gövde dökümü + anlamsal şablon',
        'kanit': '33.564 dispatch · 563 benzersiz yol · 88/218 handler '
                 'VERİYE BAĞLI DALLANIR (yorumlayıcı veri-duyarlı) · 218 '
                 'omurga imzası · 257 dönem geçişi (V444-2 teyidi) · '
                 'tekbiçim şablon: FETCH [ebp]+1 (L1) / [edi]+1..4 (L2) → '
                 'çöz cl^=bl / eax^=ebx → sabit mangling zinciri → KEY '
                 'GÜNCELLE xor bl,cl / xor ebx,eax → [esp+ecx] veri-'
                 'bağımlı yığın-çalışma-alanı okuma (22 EIP · 1.035 '
                 'gözlem — STATİK SBOX DEĞİL: 135/342 hücre zamanla '
                 'değişiyor = yığın VM belleğidir) → STORE esi-=4 (L1) / '
                 'ebp-=4 (L2) → ZİNCİRLE',
        'onem': 'stack-VM''nin tam işleyiş şablonu: yığından-yığına '
                'kayan-anahtar (CFB-benzeri) kod çözücü; giriş imleci '
                'yukarı, çıkış imleci aşağı — buluşana dek (bölge sonu '
                'koşulu = imleç buluşması, V446-1/1c, Y425)',
    },
    'verdikt_formulu': {
        'olay': 'bütünlük özeti üretimi + geri-sayım + çağrı zinciri TAM '
                'çözüldü',
        'kanit': 'son anahtar güncellemesi @0x10b4213b (xor ebx,eax + add '
                 'esi,eax — son hesaplanmış dispatch) → özet 0xbe46cd07 → '
                 'xor bl,al(=4) @0x10562951 → 0xbe46cd03 → mov ebx,eax(=4) '
                 '@0x10562967 → sub ebx,1 döngüsü @0x105629a4 (4→3→2→1→0 = '
                 'MessageBoxW''nin 4 argümanı) → çağrı @128.141.565 → pop '
                 'ebx @0x10b8af2a (özet geri yüklendi — verdikt sonrası '
                 'kullanılıyor)',
        'onem': 'EBX 4→0 geri-sayımının KİMLİĞİ çözüldü: argüman sayacı; '
                '0xbe46cd03 = BU ÇATLAK KOPYANIN bütünlük özeti (hesaplanan '
                'kimlik) (V446-2, Y428)',
    },
    'anahtar_soy_yapisi': {
        'olay': 'EBX evrim ağacı: artımlı XOR zinciri + 1096×127 döngü',
        'kanit': '184.266 değişim · 21.304 tekil · XOR deltaları h=1-3 '
                 'baskın (%30.5, artımlı evrim) · 0x10702ec6 127 kez, '
                 'konum farkı SABİT 1096 (1096 durumlu anahtar döngüsü × '
                 '127 tur, insn 123.230.564-127.450.058) · sınıflar: diğer '
                 '%85,4 · 0xef-ailesi %7,8 · imaj-adres %6,7 (sınıf-içi '
                 'kalıcılık yüksek — aileler faz işaretidir)',
        'onem': 'anahtar yöneticisinin tam işletim profili (V446-2)',
    },
    'y_tablo_ikinci_bolge': {
        'olay': 'çizelge b198-b520 girişleri TÜKETİLMEDİ — ikinci bölge '
                'koşulu YOK',
        'kanit': 'değer-izleme testi: b133-b197 65/65 blok×3 hane yalnız '
                 'yürüyüş penceresinde (kontrol TAM) · yeni fazda 0 · '
                 'b198-b520 tüm pencerelerde şans-düzeyi (gözlenen ~21 < '
                 'rastgele beklenen ~43) · çizelge biçimi doğrulandı: 12 '
                 'bayt (A,X,Y) @0x1074848f, b120''den b520+''ye sürekli',
        'onem': 'V445''in açık sorusu kapandı: yürüyüş b197''de TASARIM '
                'sinirinde bitti (çizelge kapasitesi değil); kalan ~320 '
                 'giriş ölü kapasite — bu kopyanın yolunda ikinci bölge '
                 'yok (V446-3/3b, Y427)',
    },
}

tam = {
    'tur': 'V446',
    'katman1_durum': 'MOB 100,0 · SING 95,0 · GENEL %98,0 (V445 kapanışı)',
    'katman2_degisim': {
        'MOB': ('100,0 → 100,0 (korundu — kurtarma + üç tam analiz; '
                'zirve sabit)'),
        'SING': ('95,0 → 95,5 (+0,5 — hesaplanmış dispatch + handler '
                 'gövde semantiği + verdikt formülü + ikinci-bölge '
                 'yokluk kanıtı)'),
        'GENEL': '98,0 → %98,2',
        'gerekce': [
            'stack-VM mimarisi tam çözümlü: şablon + zincir + bellek modeli',
            'verdikt formülü uçtan uca talimat düzeyinde kapalı',
            'b197 bölge-sonu tasarımsal — ikinci bölge koşulu elendi',
            'üçüncü sandbox geri-dönüşümü sha-kanıtlı şekilde aşıldı',
        ],
    },
    'seriler': {
        'yasa': '197/197 (değişiklik yok — yeni faz bölgesi yasasız)',
        'denklem': '117/117',
        'zincir': '90/90',
        'a_cizelge': '65/65 (b133-b197 bölge tamamı — V446-3b iz-kanıtıyla)',
        'y_tablo_kapasite': 'b120-b520+ (401 giriş doğrulandı — 65 tüketildi)',
        'handler_envanteri': '105 L1 + 113 L2 (V445-2) → 563 yol · 88 dallanan',
    },
    'canli': {
        'sing_shard0': 'ckpt 363''ten devam — 371+/1303 birim · hit 0 · '
                       'lane 5,7e11 (1,1e9/sn)',
        'indirme': '27. tur yeniden başladı (disk 6,6 GB boşa çıktıktan '
                   'sonra; 26 tur 429 deseni)',
    },
    'kalan_basliklar': [
        'SING hedef k isabeti (kampanya sürüyor)',
        'orijinal dosya indirmesi (crack lokalizasyonu) — 429 sürüyor',
        'payload (post-OEP, host EXE)',
        'handler gövdelerindeki sabit setinin şifre-sözlüğü çıkarımı '
        '(V447 adayı)',
    ],
    'v447_onerisi': [
        'handler sabit-sözlüğü: 218 gövdedeki tüm xor/add/sub/lea sabitleri '
        '+ rol/ror miktarları — kod çözücü parametre uzayı (delta tablosu)',
        '1096×127 döngüsünün blok-eşlemesi: döngü içi anahtar durumları '
        'blok tabanlı mı (b71-b197 = 127 blok?) — döngü sayısı ile blok '
        'sayısı eşleşmesi testi',
        '0x44c220fe sabit-kontrolün kimliği (cmp ebp,sabit — 3.846×): '
        'beklenen özet mi, faz-geçiş sentineli mi?',
        'L1/L2 dönem haritası: 257 geçişin imleç-buluşma noktalarıyla '
        'ilişkisi (bölge-sonu koşulunun mekaniği)',
    ],
}

json.dump(bulgular, open(f'{D}/v446_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tam, open(f'{D}/v446_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('MOB 100,0 · SING 95,0→95,5 · GENEL 98,0→98,2')
print('JSON''lar yazıldı')
