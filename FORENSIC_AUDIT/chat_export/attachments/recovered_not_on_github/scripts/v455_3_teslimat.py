#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V455-3: TESLİMAT — kritik bulgular + tamamlanma analizi."""
import json
import time

D = '/home/z/my-project/download'
now = time.strftime('%Y-%m-%d %H:%M:%S')

kritik = {
    "tur": "V455",
    "zaman": now,
    "surec_topolojisi_cift_kosu": {
        "olay": "eski oturumdan kalan İKİNCİ shard-0 kampanya süreci "
                "tespit edildi — iki süreç AYNI shard'ı tarıyordu (2 "
                "çekirdeğin tamamı tek shard'a gidiyordu)",
        "kanit": "ps: PID 1572 (%83,9 — önceki oturumdan kalan) + PID 5149 "
                 "(%70,7 — V454 restart) · ikisi de v418_2c tara 0 · "
                 "yük ortalaması 2,52/2 çekirdek",
        "onem": "çift koşu kapatıldı; shard-1 paralel başlatıldı → uzay "
                "taraması 2× hızlandı (her çekirdek bir shard)"
    },
    "shard1_paralel_baslatma": {
        "olay": "shard-1 (1303 birim) ilk kez çalışıyor — pozitif kontrol "
                "GEÇTİ (k=0xd2de0f0d beklenen değer)",
        "kanit": "v455_kampanya_sing_s1.log: 's2 POZİTİF KONTROL: "
                 "k=0xd2de0f0d (0xd2de0f0d beklenir) ✓' + 'tarama: 1303 "
                 "birim (shard 1) · hedef k=0x0702c7c1'",
        "onem": "tam uzay kapsamı (2606 birim) artık eşzamanlı ilerliyor"
    },
    "kumulatif_sure_yanilsamasi": {
        "olay": "V455-1'in ETA hesabı 691 saat buldu — HATALI: checkpoint "
                "sure_sn alanı BİRİM süresi değil SÜREÇ-KÜMÜLATİF süre "
                "(9 restart = 10 segment ile kanıtlandı)",
        "kanit": "negatif geçiş sayısı 9 (restart anları) · segment-içi "
                 "artışlar = gerçek birim süreleri: medyan 47 sn · ort 164 "
                 "sn · toplam 19,0 sa CPU (691 sa DEĞİL)",
        "onem": "Y449: checkpoint sayaç alanları yeniden başlatmalarla "
                "sıfırlanır — birim süreleri SEGMENT-İÇİ ARTIŞLARDAN oku"
    },
    "duzeltilmis_eta": {
        "olay": "tam uzay (2 shard × 1303 birim) ~59 saat ≈ 2,5 GÜN — "
                "medyan-tabanlı iyimser senaryo ~17-24 saat",
        "kanit": "gerçek ort 164 sn/birim: shard-0 kalan 877×164 sn = 40 sa "
                 "· shard-1 1303×164 sn = 59 sa (paralel) · dağılım: "
                 "%56 birim <1dk · %37 1-5dk · ağır kuyruk yalnız 9 birim "
                 ">20dk (maks 5495 sn)",
        "onem": "kampanya artık UZUN VADELİ değil — GÜNLER içinde tam uzay "
                "kapanır; k-hit beklentisi (model λ=3,0) bu pencerede "
                "sınanacak"
    },
    "poisson_durum": {
        "olay": "0 hit ALARMSIZ: bugüne kadarki λ=0,49 → P(0)=%61",
        "kanit": "kapsam %16,3 (426/2606) · model λ_tam=3,0 · shard-0 "
                 "tamamlanınca λ=1,5 → P(0)=%22 — hit gelmezse shard-1 "
                 "penceresinde λ→3,0",
        "onem": "istatistiksel olarak tamamen beklenen aralıkta; asıl "
                "sınama tam uzay bitiminde"
    },
    "agir_kuyruk_envanteri": {
        "olay": "yalnız 9 birim 20 dakikadan uzun (maks 91 dk) — ağır "
                "kuyruk tarama süresinin %38'ini oluşturuyor",
        "kanit": "dağılım: 231×<1dk + 155×1-5dk + 21×5-20dk + 5×20-60dk + "
                 "4×>60dk · ağır birimlerin fork3 yoğunluğu normal "
                 "birimlerden ~30×",
        "onem": "ileride birim-sıralama optimizasyonu (hafif önce) "
                "checkpoint görünürlüğünü artırabilir — zorunlu değil"
    },
    "yontem": "süreç-topolojisi denetimi (ps/ckpt çapraz) + segment-"
              "artış süre analizi (Y449) + Poisson kapsanım izleme"
}

tamamlanma = {
    "tur": "V455",
    "katman1_durum": "MOB 100,0 · SING 100,0 · GENEL %99,3 (V454)",
    "katman2_degisim": {
        "MOB": "100,0 → 100,0 (korundu)",
        "SING": "100,0 → 100,0 (analitik eksen korundu — V455 OPERASYONEL "
                "tur: kampanya 2× hızlandı + ETA 2,5 gün)",
        "GENEL": "99,3 → %99,3 (korundu)"
    },
    "seriler": {
        "yasa": "197/197", "denklem": "117/117", "zincir": "90/90",
        "a_cizelge": "65/65", "oracle": "5.901/5.901 (V454)",
        "bagimsiz_uretim": "126/126 (V454)"
    },
    "canli": {
        "sing_shard0": "426/1303 birim · sürecek (~40 sa) · hit 0",
        "sing_shard1": "0/1303 → ÇALIŞIYOR (ilk kez) · ~59 sa · pozitif "
                       "kontrol ✓",
        "tam_uzay_eta": "~59 saat ≈ 2,5 gün (2 çekirdek paralel)",
        "indirme": "28. tur · 429 sürüyor (8+ deneme)"
    },
    "kalan_basliklar": [
        "KAMPANYA: s0+s1 paralel tarama — tam uzay ~2,5 gün; hit izleme + "
        "tamamlanınca λ=3,0 sınaması",
        "ORİJİNAL DOSYA: 429 deseni — arşiv düğüm alternatifleri",
        "UZATMA: handler veri-akış grafiği (L1 105) · yürüyüş dispatch "
        "periyodikliği"
    ],
    "v456_onerisi": [
        "kampanya izleme turu: her iki shard'ın ilerleme + hız profili + "
        "varsa hit analizi;",
        "handler veri-akış grafiği L1 kümesi (V447 önerisinin devamı);",
        "indirme: alternatif arşiv düğümleri + zaman penceresi denemeleri."
    ]
}

json.dump(kritik, open(f'{D}/v455_kritik_bulgular.json', 'w'), indent=1,
          ensure_ascii=False)
json.dump(tamamlanma, open(f'{D}/v455_tamamlanma_analizi.json', 'w'), indent=1,
          ensure_ascii=False)
print('v455_kritik_bulgular.json + v455_tamamlanma_analizi.json yazıldı')
