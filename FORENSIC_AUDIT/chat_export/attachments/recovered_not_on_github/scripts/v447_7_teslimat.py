#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V447-7: KRİTİK BULGULAR + TAMAMLANMA (teslimat üretici)."""
import json
import time

D = '/home/z/my-project/download'

bulgular = {
    'tur': 'V447',
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'vm_programi_tam_periyodik': {
        'olay': 'stack-VM programı SABİT 238-handler döngü — 126 tur',
        'kanit': 'otokorelasyon lag 238 = %100,0000 (komşu lag %0,0000 — '
                 'keskin) · 29.989 dispatch = 126 tam tur × 238 · tur = '
                 '168 L1 + 70 L2 (tur başına 2 dönem geçişi: L1→L2 iç, '
                 'L2→L1 tur sınırı) · tur talimat süresi 32.730 SABİT '
                 '(Δ=0 — veri-bağımsız program) · tur başı: EBX := EBP = '
                 '0x10702ec6 (İMAJ ADRESİ = tur veri tabanı = başlangıç '
                 'anahtarı — V446-2''nin 127× tekrarlı anahtar değerinin '
                 'kökeni çözüldü)',
        'onem': 'yorumlayıcı programı tamamen çözülmüş durumda: tur '
                'yapısı + süre + anahtar başlangıcı + katman karışımı '
                '(V447-2/2b/2c, Y429)',
    },
    'sabit_sozlugu': {
        'olay': '218 handler''ın kod çözücü parametre uzayı çıkarıldı',
        'kanit': '1.029 tekil sabit (32.419 geçiş) · çift yapılar: '
                 '0xa6+0x785364ea (2.062''şer) · 0x4b635650+0x5bc2232e '
                 '(1.267''şer) — (xor,sub) ikilisi · L1∩L2 ortak %39 · '
                 'anahtar-güncelleme: L2 xor ebx,eax 40.159 + xor ebx,ecx '
                 '39.382; L1 xor ebx,edx 34.926 (çalışma-ağırlıklı) · '
                 'bellek genişliği: dword 11.548 · word 946 · byte 31',
        'onem': 'her handler''ın çözücü formülü artık parametreleriyle '
                'kayıtlı — sahte-kopya üretimi ve özet doğrulaması için '
                'girdi (V447-1)',
    },
    'decoy_sabit_44c220fe': {
        'olay': '0x44c220fe = ŞAŞIRTMACI — gerçek test imleç buluşması',
        'kanit': 'dosyada 2 konum (0x106cc441 · 0x102c8e4c), İKİSİ de aynı '
                 'desen: cmp ebp,sabit → cmp ebp,eax (bayrak ezme) → koşulsuz '
                 'jmp · izden: 11.248 çalışma, ebp==sabit 0/11.248 · gerçek '
                 'karşılaştırma: ebp (L2 çıkış imleci, −4 adım) ↔ eax=0x2f7ac4 '
                 '(buluşma adresi)',
        'onem': 'V443''ün açık sabiti kimliksizleşti: decoy; asıl bölge-sonu '
                'mekaniği imleç-buluşması (V447-3, Y430)',
    },
    'dispatch_makinesi_tum_izde': {
        'olay': 'push/ret makinesi YÜRÜYÜŞ fazında da çalışıyor',
        'kanit': 'cmp-site sayısı 11.248 = L2 dispatch sayısı (birebir; '
                 'Y431) → yürüyüş-fazı L2 dispatch''i = 11.248 − 9.376 = '
                 '1.872; makine iki fazın da çekirdek yürütme mekanizması',
        'onem': 'yürüyüş ve stack-VM aynı makinenin iki programı — mimari '
                'bütünlüğü anlama çerçevesi değişti',
    },
}

tam = {
    'tur': 'V447',
    'katman1_durum': 'MOB 100,0 · SING 95,5 · GENEL %98,2 (V446)',
    'katman2_degisim': {
        'MOB': '100,0 → 100,0 (korundu)',
        'SING': ('95,5 → 96,0 (+0,5 — VM program çözümü: tam-periyot tur '
                 'yapısı + sabit sözlüğü + decoy eleme + dispatch-'
                 'makinesi birliği)'),
        'GENEL': '98,2 → %98,4',
    },
    'seriler': {
        'yasa': '197/197', 'denklem': '117/117', 'zincir': '90/90',
        'a_cizelge': '65/65',
        'vm_program': '126 tur × 238 handler (168 L1 + 70 L2) · süre 32.730 '
                      'sabit · 116 tekil handler/tur',
        'sabit_sozluk': '1.029 sabit · 32.419 geçiş · %39 L1∩L2',
    },
    'canli': {
        'sing_shard0': '371+/1303 birim · hit 0 · 1,1e9 şerit/sn (sürüyor)',
        'indirme': '27. tur sürüyor (9 deneme × 3 uçnokta; 429 deseni)',
    },
    'kalan_basliklar': [
        'SING hedef k isabeti — kampanya ~%28,5 tamam',
        'orijinal dosya (crack lokalizasyonu) — indirme sürüyor',
        'tur içi 238 handler''ın veri-akış çözümü (hangi handler hangi '
        'girdi/çıktı hücresine dokunuyor — tam veri-akış grafiği)',
        'yürüyüş-fazı dispatch''lerinin programı (1.872 L2 + L1''ler — '
        'yürüyüş de VM programı mı?)',
    ],
    'v448_onerisi': [
        'TUR VERİ-AKIŞI: 238 handler''lık turda her handler''ın FETCH/STORE '
        'hücre adresleri (imleç değerleriyle) → turun girdi→çıktı haritası; '
        '126 turun imleç profili (tur sabit Δ=0 — imleç de sabit mi?)',
        'YÜRÜYÜŞ-FAZI DİSPATCH PROGRAMI: 3.575 bölge-dışı dispatch''in '
        'hedef dizisi — yürüyüş programı da periyodik mi? Blok sınırıyla '
        'ilişkisi (b133-b197 65 blok ↔ dispatch dönemleri?)',
        '126 sayısının kökeni: tur sayısı ↔ işlenen veri hacmi (imleç '
        'toplam ilerlemesi) — 32.730 sabitken veri bağımlılığı nerede?',
        '0x10702ec6 tur veri tabanının içerik çözümlemesi (imajda ne var?)',
    ],
}

json.dump(bulgular, open(f'{D}/v447_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tam, open(f'{D}/v447_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('MOB 100,0 · SING 95,5→96,0 · GENEL 98,2→98,4')
