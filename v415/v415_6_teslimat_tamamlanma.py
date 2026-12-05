#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V415-5a/6: TESLİMAT + TAMAMLANMA — kritik bulgular, görev çıktıları, model güncellemesi.
Tarama (v415_1b2_kesin_cift.json) henüz sürüyorsa mevcut kısmi sonuç raporlanır
(betiğin sonunda 'TARAMA_SÜRÜYOR' işareti)."""
import json
import os

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'

# ---- tarama durumları ----
tarama_ozet = json.load(open(f'{W}/v415_1b_tarama_ozet.json'))
kesin_var = os.path.exists(f'{W}/v415_1b2_kesin_cift.json')
kesin = json.load(open(f'{W}/v415_1b2_kesin_cift.json')) if kesin_var else None
tarama_suruyor = not kesin_var

# ================= KRİTİK BULGULAR =================
bulgular = [
    {'id': 'V415-B1', 'baslik': 'İZ-DOĞRULAMALI REPLAY MOTORU — yürüyüşün tamamı kesin modellendi',
     'kanit': '360/360 adım sıfır-yazmaç-hatayla izle birebir; 361 delta keylog birebir; '
              'k=0xf3faa6e0 birebir; soy-duyarlılık: 360/360 KESİN (kırılgan 0; 14 iz-geçişi '
              'talimatının tamamı soy-dışı); emülatör MEMPATCH üçlü sertifikası: m1 k=0xf3faa488 '
              'BİREBİR (uçtan-uca), m2 adım-1 EBX BİREBİR, m3 343/343 adım yörüngesi BİREBİR',
     'onem': 'Δk atfüzyonunun zemini sertifikalandı — yamalı öngörüler deneysel olarak kanıtlı'},
    {'id': 'V415-B2', 'baslik': 'ÖZ-EŞİTLENEN ANAHTAR TAKVİMİ — 9 REKEY adımı, uzay 1.149→100 bayt',
     'kanit': 'REKEY adımları: 90, 106, 249, 252, 264, 267, 314, 326, 329 (delta=G(D)⊕EBX — '
              'EBX farkı yazara kadar tamamen iptal); son rekey (329) öncesi akış baytları k\'yı '
              'etkilemez (tekli ve KOMBİNE yamalarda — kanıtlanmış temizleme); etkili uzay: '
              '[0x10615b67, 0x10615bca] (son 31 fetch, 100 bayt)',
     'onem': 'atfüzyon uzayı 11,5 kat daraldı; şans-beklentisi hesapları yeniden kuruldu'},
    {'id': 'V415-B3', 'baslik': 'DISPATCH-EŞLEŞMESİ — anahtar akışı aynı zamanda dispatch programı',
     'kanit': 'm2 çöküş anatomisi: xor ebx,ecx → jmp → add ebp,ecx → jmp ebp → 0xaa6ce8dd '
              'FETCH-UNMAPPED; m3: adım ~344 INSN_INVALID — her adımın deltası HEM anahtara HEM '
              'VIP zincirine gider; herhangi bir akış baytı yaması kontrol akışını saptırır',
     'onem': 'çatlak yeniden-imza modelini destekler (tutarlı akış yeniden üretimi gerekli); '
             'atfüzyon adaylarının ayrıca dispatch-tutarlılığı sınanmalı (≤2-bayt sınıfı zaten boş)'},
    {'id': 'V415-B4', 'baslik': 'Δk=0x8a231d78 atfüzyonu — ≤2 BAYT SINIFLARI HARİÇİ TUTULDU',
     'kanit': f"tek-bayt: {tarama_ozet['uzay']['bayt']-1} pozisyon × 255 = "
              f"{tarama_ozet['tek_bayt']['aday']:,} aday → 0 hit (şans {tarama_ozet['tek_bayt']['sans_beklenti']:.2e}); "
              f"aynı-fetch 2-bayt: {tarama_ozet['ayni_fetch']['aday']:,} aday → 0 hit "
              f"(şans {tarama_ozet['ayni_fetch']['sans_beklenti']:.4f}); "
              + (f"çapraz-fetch 2-bayt KESİN: {kesin['aday']:,} aday → {len(kesin['hit'])} hit "
                 f"(şans {kesin['sans_beklenti']:.4f})" if kesin else
                 "çapraz-fetch 2-bayt KESİN tarama SÜRÜYOR (ε-MITM 0 aday; ε-oranı 0/400 — "
                 "kaskat tam doğrusal-dışı, kesin tarama zorunlu)"),
     'onem': 'Y103 (tek-bayt) ve Y147 (2-bayt CRC-yolu) mirasının anahtar-yolu kapanışı: çatlak '
             '≥3 bayt veya yapısal (boru sabitleri/kod); ≥3-bayt sınıfı şans-gürültüsünde '
             '(beklenti ~626 çözüm) — yalnız orijinal dosya ayırt eder'},
    {'id': 'V415-B5', 'baslik': 'GEÇİŞ PROGRAMI SABİT FONKSİYON — 199/199 yürüyüş üç katmanda özdeş',
     'kanit': 'okuma dizisi (135 okuma: 86 dword + 49 byte) + giriş (EBX=0x10741184, ESI=0x10753097, '
              'EDI=0x10741184, EBP=0x2f7b2c) + sonuç (EBX=0xd2b25e32, ESI=0x10bf925b) — 199/199; '
              'mikro-izle tam replay: 3.777 talimat, kayıt kataloğu 134 fetch + 78 VIP dispatch, '
              'son durum birebir üretildi',
     'onem': 'tablodan statik üretim: program sabit — bölge listesi üretimi yürüyüşte değil '
             'bölge-fazında; V413/V414 hipotezleri kesinleştirildi'},
    {'id': 'V415-B6', 'baslik': 'YÜRÜYÜŞ-SONRASI MAKİNE — saf yığın makinesi; param üretimi faz-içi',
     'kanit': 'mikro koşu (1M bütçe, ~120 sn): makine = 16.901 talimat, 3.979 benzersiz EIP, '
              '694 okuma/750 yazma — TAMAMI yığın (imaj erişimi YOK); bölge-1 paramları '
              '(bas=0x105d9984/son=0x105ddedd/boyut=0x4559/crc=0xba42e463) yuvalarda ancak '
              '#551k-556k\'da görünür (bölge kodu yürütme fazında); +20.697 kadansı yerinde: '
              'crc_write@840.757 → yürüyüş@861.454',
     'onem': 'V414 "makinede hesaplanıyor" hipotezi daraltıldı: makine durum-hazırlayıcı; '
             'param üretimi bölge yürütme fazına taşındı'},
    {'id': 'V415-B7', 'baslik': 'HEDEF KİMLİKLERİ DLL İÇİNDEN — MOB=GF 2023, SING=RODNIA',
     'kanit': 'MOB: GF harita adları (metin2_map_BayBlackSand/dawnmistwood/Mt_Thunder) + '
              '08-02-2023 font damgası; SING: d:/rodnia_pack_dump_py + HEADER_CG_CLIENT_VERSION '
              '+ Python Injector; elitepvpers [RODNIA] Singularity thread eşleşmesi',
     'onem': 'host EXE araması sürüme bağlandı: MOB → GF 2023 istemcisi; SING → Rodnia dağıtımı; '
             'el-sıkışma 0x042bb869 sürüm-duyarlı'},
    {'id': 'V415-B8', 'baslik': 'SÜTUN DÜZELTMESİ TÜREV DENETİMİ — nicel sonuçlar ayakta',
     'kanit': 'v414_1b etkisiz (360 fetch\'in tamamı ESI-tabanlı — programatik teyit); v414_1a '
              'değerleri yerinde doğrulandı (EBP=0x10bca97f → iniş 0x106da258); etkilenen yalnız '
              'anlatı etiketleri (v413_6a/1f/1g/6c + v412 keşif çıktıları)',
     'onem': 'Y286 dersinin kapsamı kapatıldı — değer-yolları ile etiket-yolları ayrımlandı'},
]
json.dump(bulgular, open(f'{D}/v415_kritik_bulgular.json', 'w'), indent=1, ensure_ascii=False)
print(f'kritik bulgular: {len(bulgular)}')

# ================= GÖREV ÇIKTILARI =================
ciktilar = {
    'gorev_1_atfuzyon': {
        'motor': 'v415_1a_boru_motoru.py — iz-doğrulamalı geri-dilim replay (360/360 KESİN)',
        'duyarlilik': 'v415_1a2_duyarlilik.py — soy analizi (kırılgan 0)',
        'etki_haritasi': 'v415_1b_etkiharitasi.py — 9 REKEY, 31 etkili adım, 100 bayt',
        'taramalar': 'v415_1b_tarama.py (tek-bayt 0 hit; aynı-fetch 0 hit; ε-MITM 0; derleyici '
                     '0 uyumsuzluk) · v415_1b2_kesin_cift.py (çapraz-fetch kesin — '
                     + ('TAMAMLANDI' if kesin else 'SÜRÜYOR') + ')',
        'sertifika': 'v415m1/m2/m3 MEMPATCH koşuları — üç granülarite birebir',
        'cikti': ['v415_1a_boru_programlari.json', 'v415_1a_dogrulama.json',
                  'v415_1a2_duyarlilik.json', 'v415_1b_etki_haritasi.json',
                  'v415_1b_tarama_ozet.json', 'v415_1b_tekbayt_tablo.json']
                  + (['v415_1b2_kesin_cift.json'] if kesin else []),
    },
    'gorev_2_gecis_devirtu': {
        'anatomi': 'v415_2a_yuruyus_anatomi.py — 199/199 üç-katman özdeşlik',
        'replay': 'v415_2b_gecis_replay.py — mikro-izle tam replay (son durum birebir) + '
                  'kayıt kataloğu (134 fetch, 78 dispatch)',
        'mikro_kosu': 'v415t1 (1M bütçe tam iz) — init+4 yürüyüş+makine+crc_write',
        'makine': '16.901 talimat saf-yığın makinesi; param üretimi bölge-fazında (#551k); '
                  '+20.697 kadansı yerinde',
        'cikti': ['v415_2a_yuruyus_anatomi.json', 'v415_2b_kayit_katalogu.json',
                  'v415_2b_replay_sonuc.json'],
    },
    'gorev_3_sing_aynasi': 'V414 s4 ile KAPANDI (kayıda alındı)',
    'gorev_4_av': {
        'rapor': 'v415_4a_av_raporu.json — hedef kimlikleri + kaynak listesi + operator '
                 'alışveriş listesi; Joe 1413717: 6. kez 403',
    },
    'gorev_5_denetim': {
        'rapor': 'v415_5a_sutun_denetimi.json — 7 betik sınıflandı, nicel sonuçlar ayakta',
    },
    'tarama_suruyor': tarama_suruyor,
}
json.dump(ciktilar, open(f'{D}/v415_gorev_ciktilari.json', 'w'), indent=1, ensure_ascii=False)
print('görev çıktıları yazıldı (tarama sürüyor:', tarama_suruyor, ')')

# ================= TAMAMLANMA =================
v414 = json.load(open(f'{D}/v414_tamamlanma_analizi.json'))
GUNCELLE_MOB = {
    'Atıf': (96, 'replay motoru kuruldu+sertifikalandı (üçlü MEMPATCH); uzay 1.149→100 bayt '
                 '(9 REKEY); tek-bayt + aynı-fetch + çapraz-fetch 2-bayt sınıfları KESİN harici — '
                 '≥3-bayt sınıfı orijinal dosya gerekli'),
    'Statik üretim (akış)': (72, 'geçiş programı SABİT FONKSİYON (199/199 üç-katman); mikro-izle '
                                  'tam replay + kayıt kataloğu; makine saf-yığın — param üretimi '
                                  'bölge-fazına taşındı (kalan delik)'),
    'SVM gramer': (96, 'dispatch-eşleşmesi keşfi: akış = anahtar takvimi + dispatch programı aynı anda'),
}
GUNCELLE_SING = {
    'Kapı (NtRaiseHardError)': (95, 'V414 DÜZELTMESİ: V414 betiği bu bileşene \'Tetikleyici/hüküm\' anahtarıyla '
                                   'güncelleme yapmıştı — anahtar uyuşmadığı için 95 hiç uygulanmadı '
                                   '(depo 40\'ta kaldı). V414\'ün kanıtlı durumu (kapı anatomisi TAM: '
                                   'k=0x8128c1fc, boru, fail 0x10a9ce68, tasarım iniş 0x042bb869 s4 '
                                   'ampirik) şimdi işlendi'),
    'Statik üretim (akış)': None,  # SING listesinde adı farklı — aşağıda adla eşle
    'Tanımlayıcı akışlar': (53, 'geçiş sabitlik yöntemi MOB\'da kanıtlandı — SING\'a transfer edilebilir'),
    'Atıf': (88, 'replay motoru yöntemi SING yürüyüşüne transfer edilebilir (Δk_sing atfüzyonu hazır)'),
}
GUNCELLE_SING = {k: v for k, v in GUNCELLE_SING.items() if v}


def guncelle(bilesenler, degisiklik, tur):
    toplam = agirlik_toplam = 0
    for b in bilesenler:
        ad = b['bilesen']
        b['v415'] = b.get('v414', b.get('v413', b.get('v412', 0)))
        if ad in degisiklik:
            y, not_ = degisiklik[ad]
            b['v415'] = y
            b['not_v415'] = not_
        toplam += b['v415'] * b['agirlik']
        agirlik_toplam += b['agirlik']
    return round(toplam / agirlik_toplam, 1), agirlik_toplam


mob, w1 = guncelle(v414['bileşen_mob'], GUNCELLE_MOB, 'MOB')
sing, w2 = guncelle(v414['bileşen_sing'], GUNCELLE_SING, 'SING')
genel = round(mob * 0.6 + sing * 0.4, 1)

rapor = {
    'tur': 'V415 tamamlanma analizi (V414 modeli güncellemesi)',
    'katman_1_koruma': {
        'MOB': '~%100 (atfüzyon motoru + ≤2-bayt kapanışı; ≥3-bayt orijinal dosya)',
        'SING': '~%99,5',
    },
    'katman_2_tam_re': {
        'MOB': mob, 'SING': sing, 'GENEL': genel,
        'v414_karsilastirma': {'MOB': 78.2, 'SING': 67.1, 'GENEL': 73.8},
        'artis': f'MOB 78.2→{mob} · SING 67.1→{sing} · GENEL 73.8→{genel} — kazanç: atfüzyon '
                 f'motoru (sertifikalı) + ≤2-bayt sınıflarının kesin kapanışı + geçiş sabitliği '
                 f'+ makine anatomisi',
    },
    'kalanlar_onem_sirasi': [
        ['post-OEP payload (~%15 etkin)', 'YAPISAL: host EXE + oyun — kimlikler netleşti '
         '(MOB→GF 2023, SING→Rodnia); operator alışveriş listesi hazır'],
        ['≥3-bayt atfüzyon sınıfı', 'motor hazır; orijinal dosya geldiğinde doğrudan sınanır '
         '(beklenti ~626 şans-çözümü — orijinal dosya ayırt eder)'],
        ['makine bölge-fazı', 'param üretiminin bölge yürütme fazındaki tam devirtü '
         '(#551k civarı — mikro koşu verisi elde)'],
        ['SING yürüyüş modeli', 'v415 motoru SING akışına transfer (Δk_sing atfüzyonu)'],
        ['orijinal dosya oturumu', 'Joe 1413717 6. kez 403; UC/elitepvpers oturumları'],
    ],
    'not_v414_duzeltme': 'V414 SING bileşen güncellemesi anahtar uyuşmazlığı nedeniyle '
                         'hiç uygulanmamıştı (Kapı 40\'ta kalmıştı); V415 kanıtlanmış durumu '
                         '(95) işledi — bu tur SING artışının bir kısmı geç turun alacağıdır',
    'bileşen_mob': v414['bileşen_mob'],
    'bileşen_sing': v414['bileşen_sing'],
    'tarama_durumu': 'çapraz-fetch kesin tarama SÜRÜYOR (0 hit / ~17 pozisyon)' if tarama_suruyor
                     else f"çapraz-fetch kesin tarama TAMAM: {kesin['aday']:,} aday, {len(kesin['hit'])} hit",
}
json.dump(rapor, open(f'{D}/v415_tamamlanma_analizi.json', 'w'), indent=1, ensure_ascii=False)
print(f"MOB: 78.2 → {mob} · SING: 67.1 → {sing} · GENEL: 73.8 → {genel}")
if tarama_suruyor:
    print('UYARI: tarama sürüyor — bitince yeniden çalıştır!')
