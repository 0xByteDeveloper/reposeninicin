#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V396 kritik bulgular JSON derleyicisi."""
import json

WORK = '/home/z/my-project/work'

BULGULAR = {
    "surum": "V396",
    "tarih": "2026-12-04",
    "kosu": {
        "tag": "v396a",
        "surusn": 543.2,
        "crash": "FETCH-UNMAPPED 0x00003000 @ insn 141.315.897 (v395a/v392c ile birebir)",
        "olay": "NtRaiseHardError(0x50000018) @ insn 141.307.785 (birebir)",
        "determinizm": ("keylog 141M+ alt-kümesi 7.659/7.659 birebir · sayfa-okuma "
                        "1.785 sayfa 0 farklı sayaç · img-okuma kuyruğu 12,25M kayıt "
                        "birebir (ilk 3 kayıt farkı = ring öne-kesme parça-artefaktı)"),
    },
    "gorev1_uza1": {
        "kimlik": "SING IAT — 236 adet 8-bayt-adımlı slot (RVA 0x505000, 1.892 bayt, entropi 0,558)",
        "runtime_fark": "120 bayt = 25 slotun çözülmesi (11 sahte-DLL stub + 9 API shim + 5 diğer)",
        "okuyucular": ("6 okuma · TAMAMI .UzA2 VM kodu call-through (LocalAlloc 0x10758912 · "
                       "GetModuleHandleA 3× 0x10775c0a · GetModuleFileNameW 2× 0x1063f5f3/0x105b7719) "
                       "— api_insn 7 çağrıyla uyumlu"),
        "supurme": "0 dispatch + 0 mutasyon sitesi — bölüm salt VERİ",
        "hukum": "üçüncü bölüm kapatıldı: devirt katkısı 0; rol = tembel-çözümlemeli IAT",
    },
    "gorev2_vmp394_tuketim": {
        "tablo": "345.925 giriş × 6-bayt {u32 RVA, u16} — .qWo+0x3f424-0x239fc2 (V395-3 teyit)",
        "u16_yapisi": ("faz-yerel monoton sayaç: %90,1 artan · 48.204 faz (ort 7,2 giriş) · "
                       "aynı-bayt koşularında artan (adım 4-25) · 65.224/65.536 tekil değer"),
        "elemeler": ("sarılı konum-sayacı RED (%0,01) · index-mod RED · tur-atlamalı tarama RED · "
                     "küme-histogram orantısı RED (Pearson 0,44-0,55) · SON-yazma==.text-bayt RED (%0,00)"),
        "tuketici_aramasi": (".pdata 0 geçerli işlev (silinmiş) · .text→tablo rip-göreli 0 · "
                            ".qWo→tablo 4 (gürültü) · .rdata 1 (dize yanlış-pozitifi) · "
                            "sabit-imm32 0 → tüketim bağlam-işaretçileriyle (motor işlevleri "
                            ".qWo+0x0-0x2c000, thunk bölgesi +0x2c000-0x3f424'ten çağrılı)"),
        "kayit_bicimi_aile": ("SING mesaj-yazıcı handler 0x10781cf3: mov ecx,[edi]; mov ax,[edi+4]; "
                              "add edi,6; mov [ecx],ax = 6-bayt {u32 hedef, u16 değer} YAZ-KAYDI "
                              "tüketicisi — VMP394 tablosu AYNI biçim → aile-yazı-kaydı mimarisi KANIT"),
        "hukum": ("statik-başvurusuz tüketim (mutasyonlu motor + bağlam-göstericileri) = dürüst sınır; "
                  "biçim-sürekliliği değer-düzeyinde kapatıldı"),
    },
    "gorev3_rezerv_harita": {
        "yontem": "Y163 aktarımı: 4KB ızgara × (site/entropi/sıfır/runtime-okuma) — v396a bulgularıyla kalibrasyon",
        "kalibrasyon": ("bilinen akış blokları doğrulandı: 0x10aa1000 (29.532 okuma) · mesaj şifreli-şablon "
                        "sayfası 0x10ae1000 (4.350 okuma) · mesaj-fazı 3 sayfası (44-61K okuma) — "
                        "hepsi akış-tüketilen sınıfında ✓"),
        "uza0": ("847 blok: 757 okunmamış-rezerv (3.028 KB, 41 bölge, en büyük 244 KB, ent 7,81-7,89) · "
                 "41 handler-havuzu (164 KB) · 47 ara · 2 dolgu — rezerv bloklarının 512'sinde "
                 "commit-yazarı (xor_eip) var: kod-akış ince-ölçek ayrışımı"),
        "uza2": "1.777 blok: 1.438 akış-tüketilen (5.752 KB) · 338 handler-havuzu (1.352 KB) · 0 rezerv",
        "mob_karsilastirma": ("MOB tek-parça 3.845 KB ↔ SING parçalı 3.028 KB (.UzA0) — benzer ölçek; "
                              "SING .UzA2'si bu koşuda tüketilmiş (%80,8 — V395-2); MOB dersi "
                              "(kod/akış coğrafi ayrışımı) SING'de ikiz-çiftlik varyantıyla geçerli"),
    },
    "gorev4_mesaj_koprusu": {
        "mesaj_yeri": "YIĞIN 0x2f6eac (heap değil) — NtRaiseHardError UNICODE_STRING param-1",
        "uretim": ("#135.500.250'den itibaren KARAKTER BAŞINA BİR 33.934-talimat çevrimi "
                   "(V394-2 T-çevrimi = 5-alt-faz) — 126 çevrim × 126 karakter; "
                   "son karakter ~#139.742.000"),
        "yazici": "0x10781cf3-d01 (.UzA2 handler): 6-bayt yaz-kaydı tüketicisi",
        "sifreli_sablon": ("0x10ae1b4a'dan 126 u16 — STATİK DOSYADA (birebir) · imleç "
                           "çevrim-başı +2 bayt · çevrim-1↔2 img-okuma farkı: 1.217 ortak + "
                           "TAM 1 ilerleyen adres"),
        "anahtar": ("keylog çevrimler-arası TAM periyodik (1.157 kayıt/çevrim birebir) → fark "
                    "girdiden; ks=ct^pt faz-yerel-monoton + 8-çevrim-yakın-yineleme; "
                    "basit biçimlerin hepsi RED (sabit-XOR, rotl-KDF, 8-bit şerit, tek-op)"),
        "heap_kanali": ("1.080 imaj-dışı-yazma (KSD 952 · TEB 115 · 0x401000-24 VM defterleri 12 · "
                        "sahte-DLL 1) — mesaj-yazması 0 (yığın-üretim teyit)"),
        "0x10aa_iliskisi": ("mesaj-fazı (135,5-139,75M, 126 çevrim) ve 0x10aa fazı (140-141,3M, ~78 "
                            "çevrim) AYNI 33.934-çevrim makinesi, farklı kaynak; 0x10aa fazı = "
                            "dosya-bütünlük kapısı denetimi; #67-72M'de 57.440 erken tablo okuması"),
        "hukum": ("T8 köprüsü DEĞER-DÜZEYİNDE POZİTİF KAPANDI: şifreli şablon bu kopyada mevcut; "
                  "üretim tamamen yeniden-üretilebilir; formül = anahtar-evrimi yeniden-oynatımı "
                  "(V397 önerisi: TRACE-pencereli koşu + Y180 emülatörü)"),
    },
    "envanter_guncelleme": {
        "sing_bolumler": ".UzA0 (3.389 site + rezerv 3.028 KB) · .UzA1 (0 site — IAT) · .UzA2 (3.416 site + tüketilmiş akış)",
        "aile_kayit_bicimi": "{u32 adres, u16 değer} yaz-kaydı — SING handler ↔ VMP394 345.925 giriş tablosu",
    },
    "yontemler": ["Y184 insn-pencereli yaz-kanalı", "Y185 çevrim-diferansiyeli (akış imleci avı)",
                  "Y186 çapraz-örnek kayıt-biçimi sürekliliği", "Y187 aktarılmış rezerv haritası kalibrasyonu"],
}

json.dump(BULGULAR, open(f'{WORK}/v380/v396_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ work/v380/v396_kritik_bulgular.json')
print(json.dumps(BULGULAR['gorev4_mesaj_koprusu']['uretim'], ensure_ascii=False))
