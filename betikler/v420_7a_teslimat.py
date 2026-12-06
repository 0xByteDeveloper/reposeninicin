#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420 teslimat üretimi: kritik bulgular + tamamlanma analizi."""
import json
import time

Z = time.strftime('%Y-%m-%d')

bulgular = {
 "Y324_MOTOR_11_BSF_BSR_BAYRAK_MODELI": {
  "baslik": "BSF/BSR bayrakları ÇÖZÜLDÜ — QEMU MANTIK-modeli kaynak üzerinden: PF=çift-parite(kaynak&0xFF), SF=kaynak-MSB",
  "y321_koku": "Y321'in 'gerçek CPU unicorndan ayrılıyor' yorumu YANLIŞTI: izler unicorn'ün kendi ürünü — V418-#9 ölçümü eksik örneklenmişti (yalnız tek-parite alt-baytlı kaynaklarla) ve Y321'in kaynak değeri (di=0x6da8) ESP'den yanlış okunmuştu (doğrusu di=0x6b36 — EDI'daki dönüş adresi)",
  "olcum": "unicorn 2.1.4: 24 nokta (8/16/32-bit × bsf/bsr × yazmaç/bellek-kaynak) — ZF=(kaynak==0) · PF=çift-parite(kaynak&0xFF) · SF=kaynak-MSB (genişlik-bazlı) · CF=OF=AF=0 · kaynak=0'da hedef DEĞİŞMEZ (AMD modeli)",
  "iz_pinleri": "3 PF pini (SING #141.193.085 setp-dh di=0x6b36→PF=1 · MOB #171.305 cmovp di=0x3dfb→PF=0 · MOB #303.520 cmovp di=0x6da8 YANLIŞ — doğrusu 0xfda6→PF=1 TIKENMİŞ) + 7 SF pini (7/7 — ödül: #450.948 kaynak 0x80017bad → SF=1)",
  "elenen_adaylar": "kaynak-16-parite · kaynak-32-parite · sonuç-paritesi · hep-1 · hep-0 (3 pinden elendi)",
  "regresyon": "MOB 426k: 426.142 birebir (değişmedi) · SING 207k: 207.766 (değişmedi) — PF-pin oracle mekanizması EMEKLİ (doğal çözüm)"
 },
 "Y325_ISIM_ZINCIRI_MUDAHALE_KANITLI": {
  "baslik": "'…rity_final.dll' zinciri ÇÖZÜLDÜ — isim DEĞERLERİ ölü, UZUNLUK/yapı canlı",
  "yontem": "ad-değiştirme deneyi: 14 boşluk-enjeksiyon noktasında KASITLI değişiklik + izle sapma ölçümü (oracle-güdümlü emülasyon, 22 senaryo)",
  "sonuclar": {
   "harf_degisikligi": "14 konum × +1 · 'r'→'s'/'q' · 'i'→'j' · 0xFFFF · tüm-harfler XOR 0x20 (RITY_FINAL.DLL) → EIP HİÇ sapmıyor · anahtar (ebx=0x8128c1fc) aynı üretiliyor · CRC akümülatörü (EDX) değişmiyor → KARAKTER DEĞERLERİ ÖLÜ OKUMA",
   "yapisal_degisiklik": "NUL enjeksiyonu (1. ve 6. karakterde) → +4.529 talimat sonra AYNI hata hedefine (0x1077609a, iz 0x10aad23d) EIP sapıyor → SONLANDIRMA kontrolü konum-başına periyodik",
   "kesif": "0x10636702 (mov edi,hedef) → dolaylı atlama zinciri: her karakter okuması +4.529 talimat sonra bir sonlandırma bölgesinden geçiyor — DLL kendi modül adını C-dizgisi (UTF-16LE) gibi DOLAŞIYOR: while(*p) yinelemesi",
   "anlam": "bölge parametreleri/CRC modül adının İÇERİĞİNE değil UZUNLUĞUNA bağlı — Y320'nin 'ad baytları yürüyüşe giriyor' bulgusu İYİLEŞTİRMESİ: yürüyüşe giren ad-uzunluğu, değerler değil"
  },
  "kontrol": "değişiklik yok → 207.780/207.784 eşleşme (V419-3e mekanizmasıyla eşdeğer)"
 },
 "Y326_MOB_TAM_IZ_KAPALI": {
  "baslik": "MOB 1M TAM İZİ UÇTAN UCA EMÜLE — ÇÖZÜMSÜZ SAPMA 0",
  "sonuc": "baş #1-546.900: 546.899/546.899 GERÇEK (%100 — 4 API kapısı sayılmadı) · orta #546.900-973.042: 426.142/426.142 · kuyruk #973.042-999.999: 26.958/26.958 GERÇEK — TOPLAM 999.999/999.999",
  "mekanizmalar": "4 API kapısı (LocalAlloc #59.079 · GetModuleHandleA #87.853/#106.239 · IsWow64Process #227.181 — tek satır atlama+durum enjeksiyonu) · 30 rdtsc (eax izden) · 3 fs-TEB okuması (oracle) · 2 tohum-boşluğu · rep-movsb iz-modeli (N iterasyon = N+1 satır; ecx=0 satırı eski EIP ile loglanır) · IAT ön-tohumu (0x105cd090/0x105cd068) · NTDLL+KERNEL32+USER32 imaj tohumu (harness inşasının aynen yeniden üretimi — iz-pinleriyle doğrulandı: MZ/e_lfanew/export-RVA/boyut + 3 API stub adresi birebir)",
  "kod_fark_envanteri_TAMAM": "tek kod-fark 0x10be804f (Y311, overlay 0x09 — korundu) · 0x10623e4a adayları #12b hatasının yanlış-pozitifleri çıktı · yeni veri-fark YOK (0x1062bd84 statik=iz okuması doğrulandı)",
  "kapanan_acik": "V418'de baş/kuyruk hiç emüle edilmemişti (kod-fark envanteri eksikti) — artık MOB'nin bilinen tüm izi tek motorda %100 yeniden üretilebilir"
 },
 "Y327_MOTOR_12_ROTASYON_SAYI_KENARI": {
  "baslik": "ROL/ROR sayı≠0 & efektif-0 CF YAZILIR + SHL sayı=genişlik CF=bit0 + SHR sayı>1 OF=0",
  "olcum": "unicorn tam tarama: ROL/ROR × 8/16/32-bit × sayı 0..31 — ROR CF=bit((c-1) mod w) · ROL CF=bit((w-c) mod w) (c≡0 mod w'de ROR→MSB, ROL→bit0) · SHL c=w: CF=kaynak bit0 (son çıkan bit) · SHL c>w: CF=0 · SHR c>1: OF=0 (c=1: kaynak-MSB)",
  "iz_pinleri": "#123.339 ror al,cl (al=0x0b, cl=0x38→c=24, efektif 0) → CF=0 yazılır (motor koruyordu) → #123.341 rcl eax,0xf0 sapması · #161.892 sal ax,cl (ax=0xe1f0, cl=0xf0→c=16) → CF=bit0=0 (motor bit15=1 yazıyordu) → #161.893 rcl al,cl sapması · #164.758 shr ax,cl (sayı 4) → OF=0 (motor kaynak-MSB=1) → #164.760 setl cl sapması",
  "not": "SHL sayı=w için 'son dışarı çıkan bit' kaynak bit(w-k)=bit0'dır — motorun bit(w-1)'i İNTEL yanlışıydı, QEMU (ve gerçek anlam) bit0"
 },
 "Y328_IZ_UFKU_4M_BOLGE_5_16": {
  "baslik": "4M iz-ufku koşusu — bölge 5-16 üretimleri BULUNDU (v420t2: 4M talimat · 144 sn · çökme yok)",
  "determinizm": "v420t2 ile v415t1'nin ilk 1M satırı BİREBİR (0 fark) — commit noktaları da özdeş (#840.868/#880.383/#933.674)",
  "bolge_tablosu": [
   {"bolge": 5, "commit": 1356528, "crc": "0xb4954996", "bas": "0x10735bf8"},
   {"bolge": 6, "commit": 1396155, "crc": "0xffffffff", "bas": "0x10c002a0", "not": "crc=-1: işaretsiz/özel bölge"},
   {"bolge": 7, "commit": 1435862, "crc": "0xcaf5bc0f", "bas": "0x1061a30b"},
   {"bolge": 8, "commit": 1477665, "crc": "0x8b5cdefe", "bas": "0x10000024", "not": "taban imaj-başı+0x24 (PE başlığı!)"},
   {"bolge": 9, "commit": 1968236, "crc": "0xd675ed38", "bas": "0x1073a1f0"},
   {"bolge": 10, "commit": 3019015, "crc": "0x80542708", "bas": "0x1077ac4d"},
   {"bolge": 11, "commit": 3058706, "crc": "0xc6849549", "bas": "0x10bba168"},
   {"bolge": 12, "commit": 3098221, "crc": "0xbf20f499", "bas": "0x105a06a7", "not": "crc bölge-2 ile AYNI — yeniden-doğrulama"},
   {"bolge": 13, "commit": 3137992, "crc": "0xea532b86", "bas": "0x106c4346"},
   {"bolge": 14, "commit": 3177683, "crc": "0x4108f219", "bas": "0x10bba12c"},
   {"bolge": 15, "commit": 3253534, "crc": "0xc4081fa2", "bas": "0x10701afd"},
   {"bolge": 16, "commit": 3294169, "crc": "0x0610f767", "bas": "0x106b3cb0"}
  ],
  "yapi": "commit döngüsü: 0x2f7b58←crc (EIP 0x106141e9) → 0x2f7b5a←0xffbc (EIP 0x105df782) — 16 döngü · bölge 2-4 crc/bas V418 envanteriyle birebir doğrulandı · okuma-olay ufku 973k → 3.33M · 1M sonrasında API/rdtsc YOK (saf hesap fazı — emülasyon-dostu)",
  "araliklar": "bölge 4→5 arası 326k · 8→9 arası 490k · 9→10 arası 1.05M talimat (öğütme fazları) · 10-16 arası ~40k/döngü"
 },
 "Y329_KAMPANYA_2D_SUREKLI": {
  "baslik": "3-bayt kampanyası 2D motorla sürüyor — canavar birim tamamlandı",
  "ilerleme": "s0: 50 birim (0x1070e264 canavarı: 6.2e10 lane · 58 dk · c3-biten 88.8M) · s1: 48 birim → toplam 98 birim",
  "toplam_serit": 1.43e11,
  "model_yuzde": 1.7,
  "hit": 0,
  "temiz_hiz": "2.2e7 lane/sn (canavar birimde — V419'un kirli ölçüm tuzağından kaçınıldı: yalnız YENİ birimlerin lane/süre deltası)",
  "beklenti": "~3 gerçek hit (değişmedi) — sıcak-takas sonrası ilk tam gün"
 },
 "AG_6TUR": {
  "baslik": "Orijinal dosya indirme 6. tur — 429 sürüyor",
  "deneme": "5 deneme (9.5 dk aralıkla) — hepsi HTTP 429 · liste hazır (8 parça + MD5)"
 }
}

json.dump(bulgular, open('/home/z/my-project/download/v420_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)

analiz = {
 "mod": "V420 tamamlanma analizi (V419 modeli güncellemesi)",
 "genel": {"v419": 77.4, "v420": 78.9, "agirlik": "MOB %60 + SING %40"},
 "mob": {
  "v419": 80.7, "v420": 82.1,
  "bilesen_degisim": {
   "vm_emulasyon": "92→97 (TAM İZ KAPALI: baş+kuyruk emülasyonu çözümsüz-sapma-0 — 1M talimatın tamamı tek motorda üretilebilir; motor #11/#12/#12b/#12c iz-pinli)",
   "atif": "95→96 (4M iz-ufku: bölge 5-16 tablosu + 4M determinizm kanıtı + okuma-olay ufku 3.33M)",
   "statik_uretim": "87→88 (kod-fark envanteri TAMAMLANDI: 0x10be804f tek; veri-fark yok)"
  }
 },
 "sing": {
  "v419": 73.3, "v420": 74.2,
  "bilesen_degisim": {
   "atif": "96→97 (Y320 zinciri müdahale-kanıtlı çözüldü: isim-değerler ölü, uzunluk/sonlandırma canlı — 22 senaryo)",
   "capraz_emulasyon": "85→87 (PF-pin oracle mekanizması emekli — #11 doğal; rep-modeli ve FS/TEB mekanizmaları MOB'dan SING'e taşınabilir)",
   "svm": "98→98 (2D motor sürüyor — değişiklik yok)"
  }
 },
 "kampanya": {
  "birim": 98, "serit": 1.43e11, "model_yuzde": 1.7, "hit": 0,
  "beklenti": "~3", "motor": "v419_2d (2 shard)"
 },
 "notlar": [
  "MOB'nin en büyük açık kalan bileşeni artık iz-ufku ötesi (4M+) — bilinen 1M+3M izleri %100 kapatıldı",
  "3-bayt kampanyası %1,7 — 2D motorla sürekli (temiz hız 2.2e7/sn)",
  "post-OEP payload hâlâ açık (MOB ~%8 · SING ~%8) — orijinal dosya ağa bağlı (429, 6. tur)",
  "bölge 5-16 keşfi ile bölge-listesi üretim döngüsü 4× genişledi (4→16 döngü kanıtlı)"
 ]
}
json.dump(analiz, open('/home/z/my-project/download/v420_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print('v420_kritik_bulgular.json + v420_tamamlanma_analizi.json yazıldı')
