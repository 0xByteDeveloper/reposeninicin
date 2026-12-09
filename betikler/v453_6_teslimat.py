#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V453-6: TESLİMAT — kritik bulgular + tamamlanma analizi."""
import json
import time

D = '/home/z/my-project/download'
now = time.strftime('%Y-%m-%d %H:%M:%S')

kritik = {
    "tur": "V453",
    "zaman": now,
    "pay_mimarisi_char": {
        "olay": "char[t] = (~A_t) | (~B_t) — iki AYRIK payın NOT-NOT-OR "
                "birleşimi, 126/126 tur birebir",
        "kanit": "A = [0x2f7106] (u16) · B = [0x2f7108] (u16) · paylar "
                 "bitwise ayrık (~A & ~B == 0) 126/126 · örnek tur-1: "
                 "~0xffd7=0x28, ~0xffbe=0x41 → 0x28|0x41=0x69='i' · "
                 "birleşim talimatları: mov ax,[esi] @0x1074e82d → mov dx,"
                 "[esi+2] @0x1074e834 → not ax → not dx → or ax,dx @0x1074e852 "
                 "→ mov [esi+4],ax @0x1074e857 (+5901 yazısı)",
        "onem": "karakter değeri TEK kaynaktan değil İKİ PAYDAN birleşiyor — "
                "pay mimarisi, gövdenin karakter üretimindeki son birleşme "
                "biçimi; V449'un 'hesaplanıyor' tespitinin yapısı çözüldü"
    },
    "pay_yazicilari_sabit": {
        "olay": "A ← 0x106a033d @+5789 (u16) · B ← 0x1070a4f1 @+4709 (u16) — "
                "126/126 turda aynı offset/eip/boyut profili",
        "kanit": "profil sayaçları (5789, 0x106a033d, 2B)=126 · (4709, "
                 "0x1070a4f1, 2B)=126 · yazılan değer == okunan değer: A "
                 "126/126 · B 126/126",
        "onem": "pay üretimi de evrensel sabit konumlarda — tur farkı "
                "değerde, yapıda değil"
    },
    "t_sayaci_hucresi": {
        "olay": "t-sayacı YIĞIN TABLOSUNUN TABANINDA: [0x2f705c] = t — "
                "movzx cx,byte [esp+eax] @ 0x105fed99 (+221) ile okunuyor",
        "kanit": "CX@+222 düşük bayt == t: 126/126 · slot = ESP + EAX = "
                 "0x2f705c (EAX indeksi 0) — 126 turda tekil slot · tur-1: "
                 "CX=0x0001 · tur-50: CX=0x0032",
        "onem": "t-kanalının hesaplama düzlemine GİRİŞ NOKTASI tek ve "
                "noktasal: taban hücre. V449-2b'deki 0x2f705c'nin 17 "
                "yazım/tur çok-amaçlılığı bu bağlamda çözüldü"
    },
    "sabit_anahtar_malzemesi": {
        "olay": "[0,+5901) bölgesinde TÜM anahtar girdileri tur-değişmez: "
                "EIP dizisi 126 tur özdeş · EBX=0xd262e396 (tekil) · "
                "image imleci EBP=0x10702f1f (tekil) · ebx/esi/edi/esp/ebp "
                "SIFIR sapma",
        "kanit": "akan ilk-sapma taraması (tur-0 referans, 5.901 offset): "
                 "tek sapmalar ecx@+222 (değer=t), eax@+282, edx@+1184 — "
                 "hepsi t-okumasının ŞAŞIRTI; sapma öncesi satırda tüm "
                 "yazmaçlar tekil",
        "onem": "mesaj şifresi = SABİT anahtar malzemesi (image .retard1 "
                "bölgesi) + t-rotasyonu: t doğrudan rotasyon sayısı olarak "
                "kullanılıyor (rcl ax,cl @+281 · shl ah,cl @+285) — turdan "
                "tura değişen TEK şey rotasyon miktarı"
    },
    "t_rotasyon_sifresi": {
        "olay": "t, CL üzerinden rotasyon sayısı: rcl ax,cl / shl ah,cl — "
                "sabit baytlar t kadar döndürülüp karışıyor",
        "kanit": "+281 rcl ax,cl (tur-1'de 1 kez, tur-50'de 0x32 kere "
                 "dönme) · +286 AX kontrol noktası 16 tekil değer/126 — "
                 "rotasyon sınıflarının izi · ardışık sub/xor/not/bswap "
                 "karışımı (+286..+304) ve dword image okumaları "
                 "(mov ecx,[ebp] @+228, mov eax,[ebp] @+292)",
        "onem": "şifre ailesi: rotasyon-tabanlı akış — 126 karakter tek "
                "sabit anahtardan t-rotasyonuyla türetiliyor; kapalı cebir "
                "form (f_A(t), f_B(t)) V456+ hedefi"
    },
    "yontem": "pay yazıcı envanteri (olay günlüğü) + hizalı pencere "
              "ilk-sapma analizi (akış, O(offset) bellek) + capstone "
              "çözümleme + 126-tur tekil-değer doğrulaması"
}

tamamlanma = {
    "tur": "V453",
    "katman1_durum": "MOB 100,0 · SING 99,0 · GENEL %99,1 (V452)",
    "katman2_degisim": {
        "MOB": "100,0 → 100,0 (korundu)",
        "SING": "99,0 → 99,5 (+0,5 — pay mimarisi + t-sayacı hücresi + "
                "sabit anahtar malzemesi + t-rotasyon şifresi tespiti)",
        "GENEL": "99,1 → %99,2"
    },
    "seriler": {
        "yasa": "197/197", "denklem": "117/117", "zincir": "90/90",
        "a_cizelge": "65/65",
        "pay_birlesimi": "126/126 ((~A)|(~B) · ayrık paylar 126/126)",
        "pay_yazici_profili": "2 × 126/126 (A:+5789 · B:+4709)",
        "t_bayt": "126/126 ([0x2f705c]=t · slot tekil)",
        "anahtar_tekilligi": "EBX/EBP/EIP-dizisi: 126 turda tekil",
        "uretim_okumalari": "126/126 (V452'den)",
        "role_kontrol_noktalari": "6 × 126/126 (V452'den)"
    },
    "canli": {
        "sing_shard0": "ckpt 387 — yeniden başlatma bekliyor",
        "indirme": "28. tur düzeni — yeniden başlatma bekliyor"
    },
    "kalan_basliklar": [
        "pay türetme KAPALI FORMU: f_A(t), f_B(t) — +222..+5901 arasındaki "
        "~5.700 talimatın cebirsel indirgenmesi (sabit anahtar + t-rotasyonu "
        "→ A/B payları; sembolik yürütme ile)",
        "0x10702f1f image anahtar bölgesinin kopyası: dökümdeki baytların "
        "pay üretimine girdi haritası",
        "Y-tablosu b198-b419 girişleri (ikinci bölge koşulu)",
        "verdikt anahtar soyu (21.304 tekil) · handler gövde semantiği"
    ],
    "v454_onerisi": [
        "A-çizelge bölge-2: b198+ yürüyüş taraması — +39.494 zincir "
        "yasasının b197'de kırılmasından sonraki yeni faz koşulu;",
        "alternatif: pay kapalı formuna sembolik yürütme yaklaşımı.",
        "SING shard-0 + indirme yeniden başlatma."
    ]
}

json.dump(kritik, open(f'{D}/v453_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tamamlanma, open(f'{D}/v453_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('v453_kritik_bulgular.json + v453_tamamlanma_analizi.json yazıldı')
