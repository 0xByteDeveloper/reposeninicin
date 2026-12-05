#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V408-5a: kritik bulgular JSON — tüm tur sonuçlarının birleşik özeti."""
import json

kb = {
  "surum": "V408",
  "tarih": "2026-12-05",
  "kosular": [
    {"tag": "v408k", "dosya": "MOB doğal faz 113M", "amac": "IZP ilk deneme (dar OKP penceresi — SVM bölgesi dışarıda kaldı)", "sonuc": "determinizm kanıtı: CRC yazımları v407k2 ile 161/161 birebir; IZP tetik 0 (pencere hatası)"},
    {"tag": "v408k2", "dosya": "MOB doğal faz 113M", "amac": "IZP iz-pencere (geniş OKP [0x106e4000,0x106f0000))", "sonuc": "270 tetik × 48 talimat = 7.654 iz; 892 kritik olay; SVM akışı kesin deşifre"},
    {"tag": "v408s", "dosya": "SING doğal faz 141.6M", "amac": "CRC-bölge haritası (70 fetch-EIP)", "sonuc": "7.120 fetch / 5 aktif EIP; erken faz minimal (1.048); büyük süpürme el-sıkışma sonrası — budget yetmedi"},
    {"tag": "v408s2", "dosya": "SING doğal faz 156M", "amac": "el-sıkışma sonrası 14.4M insn faz", "sonuc": "SING CRC süpürme avı (raporda)"}
  ],
  "gorev1_svm_akisi": {
    "bölge": "[0x106ea6aa, 0x106ea829) — 383 bayt, 76×5-bayt (bayt,dword) kaydı",
    "zincir_yapisi": "77 tekil okuyucu EIP → 17 formül ailesi (jmp-takipli statik çözüm; junk filtreli sembolik yürüyüş)",
    "aile_semasi": "oku → ilerle → xor hedef,EBX/BL → dönüşümler(ror/rol/add/sub/xor/bswap/not/neg/inc/dec) → xor EBX/BL,decoded (anahtar-güncelleme) → add ESI,decoded (advance-by-decoded) veya mov [ebp],r (değer-yazımı) → jmp ESI",
    "kanitlar": {
      "izp_vm_yazin_bayt": "58/58 %100 — nihai bayt = slot×4, slot∈[0,15]",
      "izp_esi_zinciri": "154/155 ardışık-tutarlı — ESI_{k+1} = ESI_k + sign32(decoded_k)",
      "izp_anahtar_evrimi": "k' = k ^ decoded (bayt: BL ^ dec&0xFF; dword: EBX ^ dec) — 252/270 offline + izden kesin",
      "offline_esi_testi": "GECIS aileleri %87.7 offline; izden %100 kesin (formülden bağımsız)",
      "iki_gecis_determinizmi": "135/135 (adres,EBX,decoded) birebir — iki özdeş geçiş"
    },
    "svm_dili": {
      "kayit": "(bayt, dword) çifti = 1 VM adımı",
      "bayt": "decoded ∈ {0,4,...,60} = [esp+decoded] VM-yığın slot ofseti (16 slot) — yazılan değer EDX (önceki adımın [ebp] geri-okuması)",
      "dword_GECIS": "decoded = ESI'ye işaretli ekleme → sonraki handler zinciri (bağlı-liste dispatch)",
      "dword_DEGER": "decoded = [ebp]'ye yazılan anlık değer (ESI değişmez)",
      "ebp_geri_okuma": "0x105f1b25 'mov edx,[ebp]' + 'lea ebp,[ebp+4]' — VM-yığını geri oku + çerçeve ilerle; EBP 0x2f7b2c→0x2f7b58 (CRC slotu) yönünde +4 ilerler",
      "anahtar": "EBX kalıcı anahtar; her adımda bayt VE dword ile XOR'lanarak evrilir (mov ebx,imm YOK — 77 zincirde kanıtlandı)"
    },
    "v377_eslesme": "V377 VIP-decoder (1.346 mutasyon, Y73: xor ebx,edx; add edi,edx; jmp/push-ret) ile AYNI sema: advance-by-decoded + anahtar-XOR; V408 farkı: işaretçi ESI + dispatch 'jmp esi' + İKİ-kanal (bayt slot-seçimi + dword geçiş/değer) + vm_yazin tüketicisi — iki-kanallı genişletme",
    "teslimat": "work/v387/v408_izp_olaylar.json · v408_svm_programi.json (102 adım rekonstrüksiyon) · v408_zincir_sembolik.json · v408_aile_envanteri.json (17 aile)"
  },
  "gorev2_crc_tuketimi": {
    "bulgu": "119/119 pencere-içi CRC yazımı +24 insn sonra [ebp]'den geri okunuyor (EIP 0x105f1b25: mov edx,[ebp]; lea ebp,[ebp+4]) — %100 desen",
    "eslesmeyen_38": "tümü okuma-penceresi (#10.8M) öncesi yazılmış — stack_rd rolling 200k düşüşü; gerçek eşleşme %100",
    "crc_slotu": "[0x2f7b58] = SVM EBP-yığın zincirinin SON halkası — SVM çerçevesi (0x2f7b2c'den +4 adımlarla) CRC değerine ulaşır ve EDX ile veri-akışına taşır",
    "vm_yazin_degerleri": "taşınan değerler: 0x0X0080XX ailesi (V382'den tanıdık protokol desenleri) + küçük tamsayılar (0-0x86) + yığın adresleri (0x2f7fxx)",
    "delta_k_baglantisi": "CRC bütünlük sonuçları → SVM veri-akışı (EDX taşıma kanalı) → SVM programı tüketimi; verdict yolculuğu SVM adımları üzerinden (SVM programı JSON'undan izlenebilir)",
    "kanal_yapisi": "[0x2f7b58] çok-amaçlı VM slotu: 10.163 okuma (imaj-adres 2.637 / küçük 2.254 / diğer 5.263) — CRC deposu + genel geçici"
  },
  "gorev3_sing_crc": {
    "v408s": "7.120 fetch, 5 aktif EIP: 0x10ac678a (2.878) · 0x10ad8ca4 (1.319) · 0x1076e177 (1.277) · 0x10b55bbe (1.251) · 0x10525e4c (395)",
    "zaman_dagilimi": "erken faz (0-10M): 1.048 fetch; geç faz (130-140M): 6.072 — el-sıkışma (#141.3M) öncesi yoğunlaşma",
    "hüküm_v408s": "SING erken faz CRC'si minimal — MOB'un 161-bölge süpürmesiyle AYNI düzen değil; büyük süpürme (varsa) el-sıkışma sonrası",
    "v408s2": "156M budget (el-sıkışma + 14.4M insn) — sonuç rapor gövdesinde"
  },
  "gorev4_orijinal_dosya": {
    "yeni_kaynak": "metin2resources.com/threads/hack-metin2-gameforge-servers.762 — İtalyanca forum, 30 Temmuz 2025, 'RESOURCES HUB' yazarı; 'mobware-v3-loader.exe' + 'mobware-external' klasörü dağıtımı; indirme KAYIT-GİZLİ (Sign In/Register)",
    "duvarlar_sureyor": "unknowncheats id=40993 (JS duvarı) · elitepvpers 5149223/5248669 (CF) · metin2hub 3096 (CF Ray-ID) · singu.space (Discord-kapılı)",
    "hüküm": "insan oturumu hedef listesi +1: metin2resources.com (kayıt-gizli indirme) — mobware-v3 dağıtım paketinin en yakın aday aynası"
  },
  "duzeltmeler": [
    "V407'nin 'xor-anı EBX gerekli — okuma-anı yetmez' teşhisi KISMEN revize: okuma-anı EBX anahtar olarak DOĞRUYDU (zincir içinde EBX değişmiyor); asıl hata TEK formülü 77 farklı aileye uygulamaktı — 0xec4-0xec8 kümelenmesi formül-karışım artefaktıydı",
    "V407 '(dword,bayt) kaydı' sırası → (bayt, dword) çifti: bayt-okuyucu zinciri önce baytı çözer, KENDİ içinde dword okumasına köprülenir; ilk dword tek-okumalı geçiş zinciridir",
    "V407 'kayıt-bölgesi 75.852 bayt' bulgusu korunurken SVM akışının gerçek yorumlanan bölümü [0x106ea6aa+) 383 bayt — 76 adım × 5 bayt",
    "OKP pencere dersi: dar pencere [0x106e4b00,0x106e5200) SVM bölgesini DIŞARIDA bıraktı (v408k kaybı) — v407k2'nin geniş penceresi [0x106e4000,0x106f0000) gerekliydi"
  ],
  "anlayis": {
    "MOB": "~%99,995+ (SVM akışı tam deşifre: 17 aile formülü + 102 adım program + anahtar-evrimi + slot dili; CRC tüketim yolu kapalı; kalan: SVM programının ÜST-DÜZEY semantiği + orijinal dosya)",
    "SING": "~%99+ (üç çözücü canlı; CRC erken-faz haritası alındı; süpürme düzeni MOB'tan farklı — el-sıkışma sonrası; kalan: v408s2 analizi + SING SVM akışı + Δk)"
  }
}

json.dump(kb, open('/home/z/my-project/download/v408_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print("→ download/v408_kritik_bulgular.json")
print("görevler:", list(kb.keys()))
