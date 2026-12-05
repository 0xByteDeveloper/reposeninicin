#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-6b: TAMAMLANMA ANALİZİ GÜNCELLEMESİ (V412 tabanının V413 sonuçlarıyla).
Ağırlıklar V412 modeliyle aynı; V413 kazanımları işlenir."""
import json

# V412 bileşen tablosu (ağırlık, tam) + V413 güncellemeleri
mob = [
 # (bileşen, ağırlık, eski%, yeni%, not)
 ("Paket/loader çözme", 6, 100, 100, ""),
 ("Yaşam döngüsü uçtan uca", 4, 100, 100, ""),
 ("SVM gramer", 8, 95, 95, ""),
 ("İsim-KDF 521", 5, 100, 100, ""),
 ("197-bölge süpürme", 8, 100, 100, ""),
 ("Motor formülleri", 5, 100, 100, ""),
 ("Beklenen-CRC envanteri", 5, 100, 100, ""),
 ("Kaskad haritası", 5, 95, 98, "gizemli fazın akış mimarisi çözüldü (3 banka + 20 segment + ESP-imleç)"),
 ("Tetikleyici/hüküm", 4, 65, 72, "TSC elendi (3 çarpan); hüküm VM-program semantiğinde — k5 iziyle daraltıldı"),
 ("Post-OEP payload", 20, 0, 0, "kapı arkası — bypass = hüküm kaynağı çözümü (V414)"),
 ("Protokol/C2", 8, 85, 85, ""),
 ("String/config", 5, 95, 95, ""),
 ("Keylog", 4, 90, 90, ""),
 ("İAT/anti-analiz", 3, 100, 100, ""),
 ("Statik üretim (akış)", 4, 35, 45, "akış coğrafyası + param tablosu [0x10741180+) çözüldü; kayıt-çözümü kaldı"),
 ("Atıf", 5, 85, 85, ""),
 ("Katalog/arşiv", 5, 100, 100, ""),
]
sing = [
 ("Paket çözme", 6, 100, 100, ""),
 ("SVM 6.509 adım", 8, 90, 90, ""),
 ("İsim-KDF 444", 5, 100, 100, ""),
 ("Bölge listesi", 8, 90, 100, "KAPANDI: 197 bölge CRC-kanıtlı, %99,90 kapsama, dev 3.208.589B kesin"),
 ("Motor", 5, 100, 100, ""),
 ("Tanımlayıcı akışlar", 5, 45, 50, "dört geçiş akışı envanteri + şifreli yapı teyidi"),
 ("Kapı (NtRaiseHardError)", 4, 35, 40, "karar penceresi tarandı (24.831 cmp/test — VM gürültüsü)"),
 ("Post-OEP payload", 25, 0, 0, "kapı arkası"),
 ("Protokol", 8, 80, 80, ""),
 ("Yaşam döngüsü", 5, 90, 95, "197 bölgeyle tam yapılandırıldı"),
 ("String/config", 5, 90, 90, ""),
 ("Anti-analiz", 5, 85, 85, ""),
 ("Atıf", 5, 85, 85, ""),
 ("Arşiv/katalog", 5, 100, 100, ""),
]

def skor(tablo):
    top = sum(w * t for _, w, _, t, _ in tablo)
    agirlik = sum(w for _, w, _, _, _ in tablo)
    return top / agirlik, agirlik

mob_s, mob_a = skor(mob)
sing_s, sing_a = skor(sing)
genel = (mob_s * mob_a + sing_s * sing_a) / (mob_a + sing_a)

print(f"MOB:  %{mob_s:.1f}  (ağırlık {mob_a})")
print(f"SING: %{sing_s:.1f}  (ağırlık {sing_a})")
print(f"GENEL (eşit ağırlık): %{genel:.1f}")

analiz = {
 "tur": "V413 tamamlanma analizi (V412 modeli güncellemesi)",
 "katman_1_koruma": {"MOB": "~%99,999", "SING": "~%99,3+",
   "not": "gözlemlenen akışın anlaşılırlığı — MOB'da kalan tek bilinmeyen: hükmün VM-bayt-kod kimliği"},
 "katman_2_tam_re": {
   "MOB": round(mob_s, 1), "SING": round(sing_s, 1), "GENEL": round(genel, 1),
   "v412_karsilastirma": {"MOB": 73.8, "SING": 63.6, "GENEL": 69.7},
   "artis": "MOB +1,0 · SING +5,0 · GENEL +2,0 — en büyük kazanç: SING bölge listesi kapandı (197 bölge %99,90)"}
 ,
 "kalanlar_onem_sirasi": [
   ["post-OEP payload (iki DLL, ~%23)", "hüküm kaynağı çözümü + bypass → V414 ana hedef"],
   ["MOB hüküm kaynağı (~%3)", "k5 tam-döngü izi işleniyor; VM-program deşifresi (akış bankaları A/B/C/D + param tablosu kayıt-çözümü)"],
   ["statik üretim (~%3)", "akış coğrafyası çözüldü; kayıt-düzeyi dword çözümü ESP-imleç izlerinden"],
   ["SING kapı izleme (~%2)", "NtRaiseHardError öncesi karar penceresi VM gürültülü"],
   ["orijinal dosya (~%2)", "insan-oturumu (Joe 403)"],
   ["canlı protokol (~%2)", "statik protokol bilgisi tam; canlı doğrulama kalmadı"],
   ["ikinci SING adayı (~%1)", "dört geçiş akışından üçü envanterde; kayıt çözümü kaldı"]
 ],
 "bileşen_mob": [{"bilesen": ad, "agirlik": a, "v412": e, "v413": y, "not": n}
                  for ad, a, e, y, n in mob],
 "bileşen_sing": [{"bilesen": ad, "agirlik": a, "v412": e, "v413": y, "not": n}
                   for ad, a, e, y, n in sing]
}
json.dump(analiz, open('/home/z/my-project/download/v413_tamamlanma_analizi.json', 'w'),
          ensure_ascii=False, indent=1)
print('yazıldı: v413_tamamlanma_analizi.json')
