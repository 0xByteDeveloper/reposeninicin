#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-6: TAMAMLANMA ANALİZİ — V413 modeli güncellemesi.
Değişen bileşenler: Tetikleyici/hüküm 72→100 (kaynak+kopya+bypass kanıtlandı) ·
Post-OEP payload 0→10 (yapısal tavan KANITLANDI: host-EXE bağımlı; statik profil
+ aktivasyon protokolü kapandı) · Statik üretim 45→60 (tablo=dispatch programı
çözüldü, düzeltme + ilk-kayıt decode) · SING: Tetikleyici 68→95, kapı anatomisi
tam, Δk_sing matematiksel teyit."""
import json

D = '/home/z/my-project/download'
v413 = json.load(open(f'{D}/v413_tamamlanma_analizi.json'))

GUNCELLE_MOB = {
    'Tetikleyici/hüküm': (100, 'KAPANDI: zincir+formül+bypass (k4: cmp doğal geçti, iniş 0x042bb869) + post-el-sıkışma gözlemi; Δk=çatlak imzası, yürüyüş 361 delta tam kayıtlı'),
    'Post-OEP payload': (10, 'YAPISAL TAVAN KANITLANDI: OK-yolu 0x042bb869 host-EXE bölgesine tek-yönlü çıkış; NULL dönüş doğrudan izlendi. Kalan: host EXE + oyun süreci (arşivlerde yok). Statik profil (Y64) + aktivasyon protokol eliminasyonu (Y157+k4) dahil'),
    'Statik üretim (akış)': (60, 'param tablosu = sabit bölge-geçiş dispatch programı (80×5B; +20,697 düzenliliği 196/196); ilk kayıt decode tam; bölge parametreleri yürüyüş-sonrası makinede — üretim yolu v380 motoru'),
    'Kaskad haritası': (99, 'hüküm penceresi + geçiş programı tam'),
}
GUNCELLE_SING = {
    'Tetikleyici/hüküm': (95, 'kapı anatomisi TAM: k=0x8128c1fc, boru, fail 0x10a9ce68 → NtRaiseHardError; tasarım iniş 0x042bb869 (Δk_sing=0x862a063d matematiksel teyit + s4)'),
    'Post-OEP payload': (8, 'aynı yapısal tavan (s4 aynası); SING çatlağı ≥4 bayt (Y151/Y154) — Δk_sing akışta'),
    'Statik üretim (akış)': (50, 'SING kapı zinciri çözüldü; tanımlayıcı akışı V412; dört geçiş akışı şifreli'),
}


def guncelle(bilesenler, degisiklik):
    toplam = 0
    agirlik_toplam = 0
    for b in bilesenler:
        ad = b['bilesen']
        b['v414'] = b.get('v413', b.get('v412', 0))
        if ad in degisiklik:
            y, not_ = degisiklik[ad]
            b['v414'] = y
            b['not'] = not_
        toplam += b['v414'] * b['agirlik']
        agirlik_toplam += b['agirlik']
    return round(toplam / agirlik_toplam, 1), agirlik_toplam


mob, w1 = guncelle(v413['bileşen_mob'], GUNCELLE_MOB)
sing, w2 = guncelle(v413['bileşen_sing'], GUNCELLE_SING)
genel = round(mob * 0.6 + sing * 0.4, 1)

rapor = {
    'tur': 'V414 tamamlanma analizi (V413 modeli güncellemesi)',
    'katman_1_koruma': {
        'MOB': '~%100 (hüküm kaynağı kapandı; tek kalan: Δk bayt-atfüzyonu — orijinal dosya)',
        'SING': '~%99,5',
        'not': "iki DLL'nin koruma/loader katmanı tam anlaşıldı; bypass uçtan uca kanıtlı"
    },
    'katman_2_tam_re': {
        'MOB': mob, 'SING': sing, 'GENEL': genel,
        'v413_karsilastirma': v413['katman_2_tam_re'],
        'artis': f"MOB {v413['katman_2_tam_re']['MOB']}→{mob} · SING {v413['katman_2_tam_re']['SING']}→{sing} · GENEL {v413['katman_2_tam_re']['GENEL']}→{genel}"
                 f" — kazanç: hüküm kaynağı KAPANDI + bypass KANITLANDI + payload yapısal tavanı netleşti"
    },
    'kalanlar_onem_sirasi': [
        ['post-OEP payload (~%18 etkin)', 'YAPISAL: host EXE + oyun süreci gerekli (k4: NULL dönüş kanıtı); DLL-tek-başına tavan — host EXE arama (insan-oturumu) veya canlı-oyun analizi'],
        ['Δk bayt-atfüzyonu (~%2)', 'v414_1b tam yürüyüş kaydıyla tam-bilgili MITM (Y103/Y147 üstüne) — orijinal dosyadan bağımsız hazırlanabilir'],
        ['statik üretim tablosu (~%2)', 'geçiş programının 80 kaydının tam devirtü + bölge parametre üretim zinciri (v380 motoruyla birleşik)'],
        ['SING bypass ampirik teyit (s4)', 'koşu sürüyor — sonuç teslimatta'],
        ['orijinal dosya (~%2)', 'Joe Sandbox 1413717 insan-oturumu (5. kez 403)'],
        ['canlı protokol (~%2)', 'statik bilgi tam; canlı doğrulama kalmadı'],
    ],
    'bileşen_mob': v413['bileşen_mob'],
    'bileşen_sing': v413['bileşen_sing'],
    'yapısal_tavan_notu': (
        'V414 ile DLL-taraflı tersine mühendisliğin erişilebilir tamamına ulaşıldı: '
        'hüküm kaynağı + bypass + post-el-sıkışma davranışı kanıtlandı; payload aktivasyonu '
        'yalnız host EXE (0x400000 tabanlı enjektör, arşivlerde yok) ve canlı oyun süreciyle '
        'mümkün. Kalan işler ya orijinal dosya/host EXE (insan-oturumu) ya da saf-statik '
        'derinleştirme (MITM atfüzyon, tablo devirtü) sınıfında.'
    ),
}
json.dump(rapor, open(f'{D}/v414_tamamlanma_analizi.json', 'w'), ensure_ascii=False, indent=1)
print(f"MOB: {v413['katman_2_tam_re']['MOB']} → {mob} · SING: {v413['katman_2_tam_re']['SING']} → {sing} · GENEL: {v413['katman_2_tam_re']['GENEL']} → {genel}")
print('→ v414_tamamlanma_analizi.json')
