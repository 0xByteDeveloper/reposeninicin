#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-6: TAM TAMAMLANMA ANALİZİ — bileşen bazlı yüzde modeli (kullanıcı talebi).
İki DLL + çapraz bileşenler; her satır: ağırlık, tamamlanma %, kanıt, kalan iş.
"""
import json

D = '/home/z/my-project/download'

MOB = [
 # (bileşen, ağırlık%, tamamlanma%, kanıt/kalan notu)
 ("Paket çözme / VMP loader açılması", 6, 100, "UNPACKED bölüm-eşlemeli; retard0/1 runtime inşası çözüldü"),
 ("Uçtan uca yaşam döngüsü", 4, 100, "giriş→SVM→süpürme→kaskad→MessageBox→epilogue+ret #128,178,817 doğal bitiş"),
 ("SVM/VM mimarisi + gramer", 8, 95, "1.475 adım / 22 segment / 13 alt program; kalan: hazırlık-dialekti tam semantiği"),
 ("İsim-KDF + 521 isim", 5, 100, "521/521 yuva; SEED 0x37a93a62 cebiri kapalı"),
 ("197-bölge süpürme envanteri", 8, 100, "197/197 [başl,son)+boyut+CRC-kanıtlı; 7.011.992 B"),
 ("CRC motor formülleri (M1/M2/M3/SING)", 5, 100, "CRC-32(init=0,final=NOT); tablo⊕maske; statik birebir"),
 ("Gömülü beklenen-CRC envanteri", 5, 100, "197/197 erken yazım + zamanlama modeli (hata %0,03)"),
 ("Kaskad haritası", 5, 95, "SONLU 7.69M; 2 VM-kod kontrolü; ADD-biriktirici kanıtlandı; kalan: VM hüküm mantığı bayt-kodu"),
 ("File-corrupted tetikleyicisi", 4, 65, "V412: M2/M3 GEÇTİ (toplamlar 0) + LoadLibraryA=user32 (kontrol değil) + native karar YOK → VM-seviye; kalan: hükmün VM kaynağı"),
 ("Post-OEP fazı (asıl hile payload'ı)", 20, 0, "kapı arkası — bypass/VM-program deşifresi gerekiyor (V413+)"),
 ("Protokol / C2 ailesi", 8, 85, "0x0X0080XX ailesi + tohum cebiri + IZP; kalan: canlı oturum doğrulama"),
 ("String/config deşifre", 5, 95, "envanter çıkık; kalan: nadir bloklar"),
 ("Keylog bileşeni", 4, 90, "tohum 0x10615fe1 + kanal; kalan: tam kayıt formatı"),
 ("İAT / anti-analiz envanteri", 3, 100, "11 API çağrısı + 4 İAT turu + MZ/PE/ihracat doğrulama makinesi tam izlendi"),
 ("Tanımlayıcı akışı statik üretim", 4, 35, "V412: akış=ilk 9 bölgenin hazırlık bayt-kodu (uç +0x3f1 birebir); fetch-site envanteri; kalan: gramer + bölge 10-197 kaynakları"),
 ("Atıf / yazar / dağıtım", 5, 85, "'Mobware by back'·v2.mobwa.re·UC/metin2hub; kalan: orijinal dosya insan-oturumu"),
 ("Yöntem kataloğu + arşiv disiplini", 5, 100, "Y1-Y268 → Y269+; her tur GitHub"),
]

SING = [
 ("Paket çözme", 6, 100, "UNPACKED eşlemeli"),
 ("SVM 6.509 adım / 43 alt akış", 8, 90, "gramer büyük ölçüde çözülü; kalan: dar alt akış semantiği"),
 ("İsim-KDF + 444 isim", 5, 100, "444/444; SEED 0x343c3dc2; δ_sing 0xf3d98eb0"),
 ("Bölge süpürme listesi", 8, 85, "V412: 32 bölge bayt-kesin + DEV ~3.4M B + 73+ faz (s3'te doğal bitiş); kalan: tam liste + CRC kanıtları"),
 ("CRC motoru", 5, 100, "aile üyesi: okuyucu 0x1076e177 düzeltmesiyle birlikte; tablo 0x10bc4210/maske 0x384a30e7"),
 ("Tanımlayıcı akışları (76+328 çift)", 5, 45, "birinci aday=bölge tanımlayıcı akışı kanıtlı; ikinci aday 0x10603f6a+ 328 çift çözülmemiş"),
 ("File-corrupted kapısı (NtRaiseHardError)", 4, 35, "SING'in kendi tetikleyicisi henüz izlenmedi (MOB motoru V412'de kapandı)"),
 ("Post-OEP fazı (payload)", 25, 0, "kapı arkası"),
 ("Protokol", 8, 80, "0x0X0080XX ailesi ayna; kalan: SING'e özgü oturum doğrulama"),
 ("Yaşam döngüsü / doğal bitiş", 5, 60, "s3 koşusu (165M) bitişi yakalıyor"),
 ("String/config", 5, 90, "isim envanteri 1.172 yuva"),
 ("Anti-analiz", 5, 85, "kapı-okuyucular + gecikme bölgeleri"),
 ("Atıf", 5, 85, "elitepvpers/UC kaynakları; kalan: orijinal dosya"),
 ("Arşiv/katalog", 5, 100, "her tur GitHub + Yontemler"),
]

def skor(tablo):
    return sum(a*g/100 for _, a, g, _ in tablo), sum(a for _, a, _, _ in tablo)

mob_s, mob_w = skor(MOB)
sing_s, sing_w = skor(SING)
print(f'MOB:  {mob_s:5.2f} / {mob_w}  = %{100*mob_s/mob_w:.1f}')
print(f'SING: {sing_s:5.2f} / {sing_w} = %{100*sing_s/sing_w:.1f}')
genel = 0.6*mob_s/mob_w + 0.4*sing_s/sing_w
print(f'GENEL (MOB %60 + SING %40): %{100*genel:.1f}')

analiz = {
 "tarih": "2026-12-06", "tur": "V412 tamamlanma analizi",
 "not": "Yüzdeler iki katmanlı bildirilir: (1) KORUMA/LOADER TARAFI (gözlemlenen her şeyin anlaşılırlığı — raporların 'anlayış payı'), (2) TAM-RE (payload dahil tüm DLL'in tersine mühendisliği — ağırlıklı model).",
 "mob_koruma_tarafi": "~%99,999 (gözlemlenen akışın tamamı açık; kalan: hüküm VM-bayt-kodunun kimliği)",
 "sing_koruma_tarafi": "~%99,0+",
 "mob_tam_re": round(100*mob_s/mob_w, 1),
 "sing_tam_re": round(100*sing_s/sing_w, 1),
 "genel_tam_re": round(100*genel, 1),
 "kalan_isler_onem_sirasi": [
  {"is": "Post-OEP payload (iki DLL)", "pay": "%23", "neden": "kapı arkası — toplam işin en büyük bloğu; bypass = hüküm VM-programının deşifresi veya değer-yaması"},
  {"is": "MOB hüküm kaynağı (kaskad VM fazı)", "pay": "%3", "neden": "7.6M talimatlık VM programının bayt-kod deşifresi — tetikleyicinin kesin kimliği"},
  {"is": "SING tam bölge listesi + CRC kanıtları", "pay": "%2", "neden": "s3 doğal bitiş + bölge-başı adres kesinleştirme"},
  {"is": "Tanıflayıcı akış grameri + statik üretim", "pay": "%3", "neden": "ilk 9 bölge çözüldü; bölge 10-197 kaynakları + beklenen-CRC dosyadan üretimi"},
  {"is": "SING kapısı (NtRaiseHardError) izleme", "pay": "%2", "neden": "MOB motor analizi SING'e taşınacak"},
  {"is": "İkinci SING tanımlayıcı adayı (328 çift)", "pay": "%1", "neden": "0x10603f6a+ semantiği"},
  {"is": "Orijinal dosya insan-oturumu → Δk", "pay": "%2", "neden": "Joe Sandbox 1413717 + metin2resources CF-duvarlı"},
  {"is": "Canlı protokol doğrulama", "pay": "%2", "neden": "emüle ortamda kapalı; gerçek oyun istemcisi gerekli"},
 ],
 "mob_bilesenler": [{"bilesen": b, "agirlik": a, "tamamlanma": g, "not": n} for b, a, g, n in MOB],
 "sing_bilesenler": [{"bilesen": b, "agirlik": a, "tamamlanma": g, "not": n} for b, a, g, n in SING],
}
json.dump(analiz, open(f'{D}/v412_tamamlanma_analizi.json', 'w'), ensure_ascii=False, indent=1)
print('yazıldı: v412_tamamlanma_analizi.json')
