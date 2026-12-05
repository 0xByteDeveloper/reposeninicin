#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-5a: KRİTİK BULGULAR JSON — V413 turunun kanıtlı başlıkları."""
import json

bulgular = {
 "tur": "V413 kritik bulgular",
 "tarih": "2026-12-06",
 "onceki": "V412 (GitHub fac9acb..38c6fb2)",
 "bulgular": [
  {
   "no": 1,
   "baslik": "SING = TAM 197 BÖLGE — MOB'LA AYNI SAYI (AİLE YASASI) + İMAJIN %99,90'I CRC-KANITLI",
   "icerik": "SING'in tam süpürme bölge listesi CRC-kanıtlı çıkarıldı: tam 197 bölge (MOB'un 197 crc_write'ıyla AYNI SAYI — iki DLL aynı bölge-sayı mimarisi). Yöntem: [0x2f78ec] yuvasuna yazılan bölge CRC'leri (@EIP 0x10b4988e) + bölge tabanları (@EIP 0x10549235) s2+s3 yaz_pencere'lerden eşleştirildi; uzunluklar statik koşan-CRC taramasıyla (motor: poly 0xEDB88320, init=0, final-NOT; süpürme hızı 17 insn/B üst sınırı) çözüldü. BİRLEŞİM: 7.273.450 bayt / 7.280.640 runtime imaj = %99,90. Dev bölge kesin: 0x1078a78c × 3.208.589 B (CRC 0x61a8983d). V412'nin '~125 bölge' tahmini düzeltildi.",
   "kanit": "v413_3a/3b/3c analizi + v413_3c_sing_bolge_aritilmis.json (197 kanıtlı üçlü) + s1 çapraz doğrulama 31/31 birebir (32. = dev, CRC'si #63.75M'de yazılmış)."
  },
  {
   "no": 2,
   "baslik": "GİZEMLİ FAZIN VM MİMARİSİ ÇÖZÜLDÜ — ESP = AKIŞ İMLECİ, ÜÇ PARALEL AKISHAVUZU",
   "icerik": "MOB'un iki GMFN arasındaki 6.93M-talimat fazı (#120.55M-#127.48M) haritalandı: (a) Alt-faz 1 (#120.55M-#123.25M, 2.7M talimat): ~20 küçük şifreli akış segmenti (~30KB) yürünür; (b) Alt-faz 2 (#123.25M-#127.3M, 4.05M talimat): ÜÇ paralel (dword,byte)-kayıt akışı sabit tempoda okunur — A=[0x10702d40,0x10703350) 1.552B/310 kayıt · B=[0x10b86200,0x10b86680) 976B · C=[0x1057cee0,0x1057d350) 960B · D=[0x10607a70,0x10607b80) 272B — hepsi V410 tanımlayıcı-akış 5-bayt kayıt formatında. ~127 döngü iterasyonu × ~230 kayıt. VM YAZMAÇ ROLLERİ TAKAS EDİLMİŞ: ESP = akış imleci (kayıt başına +4/+1 ilerler), ESI/EBP = VM yığın yuvaları (0x2f7xxx). Fetch'ler [esp+küçük-ofset] polimorfik dönen sitelerde (~26 site / 5000 talimat).",
   "kanit": "v413k1 img2_okuma 2.21M kayıt (167.903 faz-okuması; akış adres coğrafyası + 4:1 boyut oranı) + v413k1_tamiz.txt 5000-talimat tam iz (ESP=0x10702f55 = akış-A içi; lea eax,[esp+0x60] 39×) + keylog 161.725 EBX değişimi (1.913 polimorfik yazan-EIP)."
  },
  {
   "no": 3,
   "baslik": "TSC DİFERANSİYELİ — HÜKÜM TSC ÇARPANINA DUYARSIZ; SVM'DEN İTİBAREN YOL DIVERJANSI",
   "icerik": "V413k3 (TSC=0.75 'fast'): mesaj YİNE 'File corrupted!' ama zaman çizelgesi kaydı: SVM fazında +12.882 talimat diverjansı (GMHA#1), +46.592'de SABİTLENİYOR — süpürme + gizemli fazın YOLU TSC değerinden bağımsız (127M talimat boyunca sabit ofset!) — M3 penceresinde -7.200 değişir, mesaj +40.632'de. Yani: (a) TSC değerleri VM döngü sayılarını etkiliyor (SVM + M3 penceresi), (b) ama hüküm iki çarpanda da aynı → hüküm TSC-eşiği DEĞİL. V375'in yavaş çarpanlarıyla (4.5/5) birleşik sonuç: hüküm TSC-çarpanından bağımsız.",
   "kanit": "v413k3_api_insn vs v413k1_api_insn satır-satır fark: +0/+12.882/+18.558/+46.592(sabit×5)/+39.392/+40.632. v413k3_ozet (MessageBoxW @#128.182.197, metin aynı)."
  },
  {
   "no": 4,
   "baslik": "GİZEMLİ FAZDA 10 rdtsc OKUMASI — 0x10BE1949 ZAMANLAMA ÖZ-DENKLEMİ ÜÇLÜSÜ",
   "icerik": "KEYLOG rdtsc sitesi kanalı fazda 10 okuma yakaladı: 0x107019E7 (#121.34M), 0x105EEBC9 (#121.36M), 0x1059619A ×4 (#121.37M-#123.06M, döngüsel), 0x10706880 (#123.09M), ve KRİTİK: 0x10BE1949 ×3 — sabit faz BAŞI (#123.216M) + kalibrasyon (#123.219M) + faz SONU (#127.466M) = faz-sarıcı zamanlama ölçümü. Bu üçlünün TSC-diferansiyelinde yolu değiştirmemesi, hükmün mutlak-zaman eşiği olmadığını gösterir (değer VM durumuna akar ama eşik karşılaştırması hüküm vermiyor).",
   "kanit": "v413k1_rdtsc.json (10 kayıt: insn × EIP) + k1-k3 API farkı (faz boyunca sabit +46.592 ofset)."
  },
  {
   "no": 5,
   "baslik": "MOB BÖLGE 10-197 PARAMETRE KAYNAĞI — 400B'LIK TABLO [0x10741180, 0x10741310)",
   "icerik": "Süpürme fazındaki (IMGSZ=1, 6.07M kayıt) bölge veri-yürüyüşleri çıkarıldı: 94 yürüyüş ≥100B; DEV bölge 3.910.883 bayt [0x1078a33b, 0x10b4501d) #29.4M-#91.9M arasında (~16 talimat/bayt — SING'in 17'siyle aile-tutarlı). Yürüyüş-DIŞI 1-bayt okumalar (=parametre fetch'leri) tek sayfada yoğunlaşıyor: [0x10741180, 0x10741310) 400 baytlık tablo — 16B'lik bloklar halinde, okuma sayıları 125'in katları (500/375/250/125). Bölgeler 10-197'nin (taban,uzunluk) parametreleri bu şifreli tablodan + dword-fetch'lerden (ESP-imleçli, IMGSZ=1 dışında) geliyor. Tabanların imajda düz-metin varlığı: 0/197 (hepsi şifreli/hesaplanmış). SING aynası: dört geçiş akışı (0x10ae344f/0x10603f6a/0x10baeb49/0x1060491c) da tamamen şifreli (dword-taban eşleşmesi 0/197).",
   "kanit": "v413k2_img_okuma.npz (6.072.718 kayıt) + v413_4b/4c/4d analizleri + v413_4a (0/197 düz-metin) + v411_3e geçiş slot-yazımları (SING akış adresleri)."
  },
  {
   "no": 6,
   "baslik": "M2/M3 ALANI GİZEMLİ FAZIN AKIŞ-IŞARETÇİ MERKEZİ + DETERMİNİZM 3. KEZ",
   "icerik": "M2/M3 sonucu yuvaları (0x2f7100-0x2f710c) gizemli faz boyunca 50.000+ kez yazılıyor — içlerinde akış adresleri taşıyor ([0x2f710c]=0x1057d291 = akış-C uydusu!, [0x2f7108]=0x1057d1dc = akış-C). Faz-sonu değerleri VM makine-durumu (işaretçiler/opkodlar); ADD-biriktirici deseni sızıntılı taramada gürültüye karışıyor — kesin hüküm-yuvası kimliği tam VM çözümünü gerektiriyor. Doğal bitiş #128,178,817 üçüncü kez birebir tekrar (determinizm; unicorn 2.1.4 geçişi sonrası da — LocalAlloc #59,079 argümanları dahil birebir).",
   "kanit": "v413k1_yaz_pencere (208.563 yazım; M2/M3 alanı değer akışı) + v413duman_api_insn == v411k1_api_insn (birebir)."
  },
  {
   "no": 7,
   "baslik": "JOE SANDBOX YİNE DUVARLI — İNSAN-OTURUMU ZORUNLU (Görev 5)",
   "icerik": "joesandbox.com/analysis/1413717 403 (Cloudflare) — genel internet erişimi açıkken (google 200) duvar bot-korumaya özgü. Δk bayt-atfı insan-oturumu gerektirmeye devam ediyor.",
   "kanit": "curl HTTP 403 (bu tur) + V411/V412 arşivi."
  }
 ]
}

json.dump(bulgular, open('/home/z/my-project/work/v393/v413_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print('yazıldı: v413_kritik_bulgular.json —', len(bulgular['bulgular']), 'bulgu')
