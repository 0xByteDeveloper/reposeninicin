#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V417 teslimat üretimi — kritik bulgular + görev çıktıları + tamamlanma."""
import json

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'

# ---- kaynak yapıtları oku ----
tek = json.load(open(f'{W}/v417_2a_sing_tekbayt.json'))
iki = json.load(open(f'{W}/v417_2b_sing_ikibayt.json'))
kontrol2b = json.load(open(f'{W}/v417_2b_kontrol_sonuc.json'))
emu = json.load(open(f'{W}/v417_4a_bolge_emulasyon.json'))
ongoru_AB = json.load(open(f'{W}/v417_ongoru_AB.json'))

# ---- 1) kritik bulgular ----
bulgular = {
    'Y298_SING_INIS_MODELI': {
        'baslik': 'SING iniş modeli türetildi — MOB formülüyle BİREBİR AYNI (Y293 aynası TAM)',
        'model': 'EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ iniş-adımları]',
        'dogrulama': '818/818 (sıfır ihlal) · 517 iniş adımı · iniş noktaları 820/820 imaj-içi',
        'anatomi': 'dağıtım: add ebp,<delta>; jmp ebp (veya push ebp; ret varyantı) — '
                   'iniş = göreli zıplama; delta HEM anahtar HEM iniş besler (çift-besleme)',
        'süreklilik': 'bölge-faz CRC süpürme penceresinden (adım 793→795) geçişte model sürekl',
        'ders': 'iz sütun sırası: p[9]=EBP (p[7]=EDI!) — sütun eşleme hatası yanlış '
                'model üretir; boru-kayması dersinin iz-hali',
    },
    'Y299_SING_1BAYT_KAPANISI': {
        'baslik': 'SING 1-bayt sınıf kapanışı: BOŞ (0 hit)',
        'uzay': '2606 bayt × 255 değer = 664.530 aday (tam)',
        'sonuc_budasiz': f'0 hit / {tek["aday"]} aday — saf Δk=0x862a063d karşıolgusal',
        'sonuc_inis_budali': f'0 hit · inişte ölen {tek["tarama_B_inis_budali"]["inis_olen"]} '
                             f'(%99,5) · bitiş {tek["tarama_B_inis_budali"]["bitis"]}',
        'kontroller': 's1 k-uzantısı 0x031244e6 ✓ · s2 0xd2de0f0d ✓ · yamasız 0x8128c1fc ✓ · '
                      'derleyici↔skalar 0 uyumsuzluk (819 adım × 12 şerit)',
        'anlam': 'Δk_sing Tek baytla açıklanamaz — sınıf ≥2-bayta kaydı',
    },
    'Y300_SING_2BAYT_KAPANISI': {
        'baslik': 'SING 2-bayt sınıf kapanışı (iniş-budalı): BOŞ (0 hit)',
        'uzay': 'C(2606,2)×255² ≈ 2,2e11 · iniş-budası ile 2,08 milyar fork şeridine indi',
        'istatistik': iki['istat'],
        'sure_sn': iki['sure_sn'],
        'kontrol': f's1+s2 bileşik 2-bayt yama TEK hit olarak bulundu '
                   f'({kontrol2b["hit"][0]["p1"]}:0x5a + {kontrol2b["hit"][0]["p2"]}:0x5a → '
                   f'k=0x8704a541, skalar doğrulamalı) — tarayıcı mekaniği kanıtlı',
        'budali_olcum': 'iniş-budası gücü: ilk inişte ~%95,4 ölüm (sürükleme tam-32-bit '
                        'rastgele → P(iniş∈imaj)≈%4,6) — seviye-2 ortalama ömür ~2 adım',
        'kalan': 'budasız (saf cebirsel) kapanış: ~5,8e11 şerit-adım (~40 CPU-saat) — '
                 'beklenen ~50 cebirsel çözüm (2,2e11/2³²) ama tamamı gerçekleştirilemez '
                 '(dağıtım sapması) — V418 kontrol-noktalı arka plan işi',
    },
    'Y301_DAĞITIM_SAPMASI_KANITI': {
        'baslik': 'Erken yama gerçek yürüyüşü İLK ADIMDA saptırıyor (run A zemin gerçekliği)',
        'deney': 'MEMPATCH 0x1070e200: 0x30→0x95 @#141.198.249 (yürüyüş başı, en sert test)',
        'sonuc': 'gerçek koşu: ilk yazıcı #141.198.271 EBX=0xefedabc4 (= reset⊕δ₀(yamalı) ✓ '
                 'model öngörüsü) — SONRA hiç EBX değişimi yok (#143.869.819 a kadar, '
                 'crash=YOK — kontrol akışı dağıtımdan saptı)',
        'anlam': 'motor k_A=0x9581b41c saf karşıolgusal; iniş-budası = fiziksel geçerlilik '
                 'filtresi (MOB metodolojisiyle aynı — m1 analojisi: yalnız son-adım yamaları '
                 'dizilim-tutarlı)',
        'not': 's1 çöküşü @0x32ae14b6 FETCH-UNMAPPED ile tutarlı — yamalı iniş geçersiz adrese',
    },
    'Y302_BOLGE_FAZ_URETIM_EMULASYONU': {
        'baslik': 'Bölge-1 param üretimi İCRA DÜZEYİNDE DOĞRULANDI (Görev 4)',
        'yontem': 'iz-güdümlü replay: IV @#546.900 + 84-bayt tohum → v380 saf-Python motoru',
        'sonuc': f'{emu["oynatilan_insn"]:,} talimat · {emu["birebir"]:,} birebir · SIFIR sapma',
        'paramlar': 'boyut=0x4559 @#551.260 ✓ · crc=0xba42e463 @#552.959 ✓ · '
                    'bas=0x105d9984 @#556.432 ✓ — ÜÇÜ de birebir üretildi',
        'yuvalar': 'iki-yuvalı yığın makinesi icra teyidi: boyut yuva₀=0xa08f1a82 (V416 '
                   'geriye-dilim girdisi!) · crc yuva₀=0x45ad0808 ✓ · bas yuva₀=0x5d9984 '
                   '(+0x10000000 imaj-tabanı sabiti icra-teyitli)',
        'isa': f'{emu["isa_gunluk"]} — NOR/ADD yığın ISA çalışıyor',
    },
    'Y303_MOTOR_DUZELTMELERI': {
        'baslik': 'v380 motoruna 7 iz-pinli/ölçüm-pinli düzeltme (yeni ISA bilgisi)',
        'duzeltmeler': [
            'ROL CF = kaynak (bits-g). biti (@#547.043 sbb sapması-pinli)',
            'ROR CF = kaynak (g-1). biti',
            'CWD (66 99) unicorn/qemu: DX←sext(AX), EDX üst-16 KORUNUR (@#547.112: '
            '0x104009c4→0x10400000)',
            '16-bit SHLD/SHRD tanımsız-sayı bölgesi: değer YAZILIR, yön TERSİNE döner, '
            'sayı=32-c (unicorn 32×2 ölçüm: shld,0x17 ≡ shrd,0x09; T1 @#547.663 iz-pinli)',
            'LAHF bit-5 (0x20) SIFIR okunur (@#551.252: AH=0x17 değil 0x37)',
            'RCL CF = v\'nin (bits-g2). biti (@#552.484: rcl eax,0xdf → CF=bit1)',
            'CBW tüm AX\'i yeniler — AH yok olur (@#553.854: 0xff14→0x0014)',
        ],
        'anlam': 'bu düzeltmeler olmadan üretim penceresi 144 talimatta sapıyordu; '
                 'sonuç: 10.300/10.301 birebir',
    },
    'Y304_ARŞİV_DURUMU': {
        'baslik': 'Orijinal dosya operasyonu üçüncü turda da engelli',
        'ana_sunucu': 'archive.org (207.241.224.2): bağlantı reddi (HTTP 000 — politika)',
        'ia_sunucular': 'ia801605/ia801504: HTTP 429 (IP-temelli kısıtlama — 3 deneme/3 dk)',
        'liste': 'metadata API teyitli: 8 parça + stub MD5\'li (1a=4c39218f... 349.413.248 B; '
                 'stub 9cbaa99a... 586.362 B) · sunucu=ia801605 · dizin=/15/items',
        'not': 'work/v378 ham koşu yapıtları ortam geri-dönüşümünde KAYBOLDU (GitHub arşvinde '
               'raporlar var, ham veri yok) — ders: ham koşu çıktıları da arşivlenmeli',
    },
    'Y305_4B_SURVIVOR_CHUNK': {
        'baslik': 'MOB 3-bayt kesin taraması: survivor-chunk iyileştirmesi + kontrol-noktası',
        'iyilesme': 'ölçülen 5,85e7 şerit-adım/sn (v416_4c: 3,5e6/sn — 17×)',
        'kontrol': 'm1 pozitif kontrolü yeniden GEÇTİ (tek hit: 0x10615b67→0xe3, skalar doğrulamalı)',
        'durum': 'sınıf-A (92 birim) tamam · sınıf-B/C sürüyor (kontrol-noktalı — geri '
                 'dönüşüme dayanıklı) · bugünedek 0 hit · ~1,3e10 şerit-adımı tarandı',
    },
}

json.dump(bulgular, open(f'{D}/v417_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)

# ---- 2) görev çıktıları ----
ciktilar = {
    'gorev_1_orijinal_dosya': {
        'durum': 'ENGELLENDİ (politika + kısıtlama)',
        'denemeler': ['archive.org ana: bağlantı reddi (000)', 'ia801605: 429 ×3',
                      'metadata API: ÇALIŞIYOR (WebFetch) — checksum listesi teyitli'],
        'v418': 'operatör indirme listesi hazır; ağ politikası değişirse anında indirilebilir',
    },
    'gorev_2a_sing_1bayt': {
        'durum': 'TAMAMLANDI — KAPANIŞ BOŞ',
        'aday': tek['aday'], 'hit': 0,
        'kontroller': tek['kontroller'],
    },
    'gorev_2b_sing_2bayt': {
        'durum': 'TAMAMLANDI (iniş-budalı) — KAPANIŞ BOŞ',
        'istat': iki['istat'], 'hit': 0,
        'pozitif_kontrol': 's1+s2 bileşik tek hit ✓ (k=0x8704a541)',
        'kalan': 'budasız cebirsel kapanış ~5,8e11 şerit-adım — V418 kontrol-noktalı',
    },
    'gorev_3_sing_inis_modeli': {
        'durum': 'TAMAMLANDI — 818/818, Y293 transferi TAM BAŞARI',
        'iniş_adım': 517,
        'yan_ürün': 'dağıtım anatomisi (add ebp,delta; jmp ebp / push ebp;ret) + '
                    'run A sapma kanıtı',
    },
    'gorev_4_bolge_faz_emulasyon': {
        'durum': 'TAMAMLANDI — 10.300 birebir, 3/3 param üretimi doğrulandı',
        'pencere': emu['pencere'], 'isa': emu['isa_gunluk'],
        'motor_duzeltme': 7,
    },
    'gorev_5_4b_kesin_tarama': {
        'durum': 'SÜRÜYOR (kontrol-noktalı, 2 shard)',
        'hiz': '5,85e7 şerit-adım/sn (17× iyileşme)',
        'sinif_A': 'tamamlandı (0 hit)',
    },
    'ortam': 'üçüncü geri-dönüşüm: pip paketleri yeniden yüklendi; v416 iddiaları bağımsız '
             'yeniden üretildi (2b: delta 819/819 + k birebir; 2d: 19/19 + 7/7); '
             'work/v378 ham verisi kayıp (ders kataloğa işlendi)',
}
json.dump(ciktilar, open(f'{D}/v417_gorev_ciktilari.json', 'w'),
          indent=1, ensure_ascii=False)

# ---- 3) tamamlanma analizi ----
mob_tam = [
    ('Paket/loader çözme', 6, 100), ('Yaşam döngüsü uçtan uca', 4, 100),
    ('SVM gramer', 8, 98), ('İsim-KDF 521', 5, 100), ('197-bölge süpürme', 8, 100),
    ('Motor formülleri', 5, 100), ('Beklenen-CRC envanteri', 5, 100),
    ('Kaskad haritası', 5, 99), ('Tetikleyici/hüküm', 4, 100),
    ('Post-OEP payload', 20, 10), ('Protokol/C2', 8, 85), ('String/config', 5, 95),
    ('Keylog', 4, 90), ('İAT/anti-analiz', 3, 100), ('Statik üretim (akış)', 4, 82),
    ('Atıf', 5, 97), ('Katalog/arşiv', 5, 100),
]
sing_tam = [
    ('Paket çözme', 6, 100), ('SVM 6.509 adım', 8, 96), ('İsim-KDF 444', 5, 100),
    ('Bölge listesi', 8, 100), ('Motor', 5, 100), ('Tanımlayıcı akışlar', 5, 60),
    ('Kapı (NtRaiseHardError)', 4, 100), ('Post-OEP payload', 25, 8),
    ('Protokol', 8, 80), ('Yaşam döngüsü', 5, 95), ('String/config', 5, 90),
    ('Anti-analiz', 5, 85), ('Atıf', 5, 93), ('Arşiv/katalog', 5, 100),
]
mob_puan = sum(a * p for _, a, p in mob_tam) / sum(a for _, a, _ in mob_tam)
sing_puan = sum(a * p for _, a, p in sing_tam) / sum(a for _, a, _ in sing_tam)
genel = 0.6 * mob_puan + 0.4 * sing_puan
tam = {
    'mob': round(mob_puan, 1), 'sing': round(sing_puan, 1), 'genel': round(genel, 1),
    'v416_karsilastirma': {'MOB': 79.5, 'SING': 70.4, 'GENEL': 75.9},
    'mob_guncellenen': {
        'SVM gramer': '97→98 — iniş modeli iki diyalektte de aynı kapalı formül (aile yasası)',
        'Statik üretim': '74→82 — param üretimi İCRA DÜZEYİNDE doğrulandı (10.300 birebir '
                         'replay; 3/3 param; iki-yuvalı yığın ISA teyitli; 7 motor düzeltmesi)',
    },
    'sing_guncellenen': {
        'SVM 6.509 adım': '93→96 — iniş modeli 818/818 + dağıtım anatomisi + iniş-budası',
        'Tanımlayıcı akışlar': '58→60 — dağıtım zıplama biçimleri (jmp ebp / push ebp;ret)',
        'Atıf': '90→93 — 1-bayt ve 2-bayt sınıf kapanışları (pozitif kontrollü, 0 hit)',
    },
    'model_notu': 'başlık = Σ(ağırlık×puan)/Σağırlık (MOB Σ104 · SING Σ99) — V415 modeliyle süreklilik',
}
json.dump(tam, open(f'{D}/v417_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print(f'MOB {mob_puan:.1f} · SING {sing_puan:.1f} · GENEL {genel:.1f}')
print('→ v417_kritik_bulgular.json · v417_gorev_ciktilari.json · v417_tamamlanma_analizi.json')
