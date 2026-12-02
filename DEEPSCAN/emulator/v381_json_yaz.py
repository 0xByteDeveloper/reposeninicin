#!/usr/bin/env python3
"""V381 kritik bulgular JSON üretimi."""
import json

d = {
    "arac": "V381 — kör pencere tam-motor üretimi + karakter şifresi + API katmanı",
    "tarih": "2025-12-02",
    "onceki_push": "d7429d6 (V380)",
    "gorev_1_mega_cevrim": {
        "sabit_faz_motoru": {
            "iv_kalibi": "kl[M-2] yazar-talimatı-sonrası EIP; EBP/EBX/ESI keylog'dan; EDI=0x10b86628 (kdf ilk-okuma); ESP=0x2f705c; ECX junk=0xB8 ([0x2f705c+ecx]=0 kısıtından türetildi)",
            "tohum": "snapshot #126.75M (8KB@0x2f6000) + write-log snapshot→insn0 arası 1,269 yazma (bayt-bazlı kronolojik)",
            "sonuc_1_cevrim": "1097/1097 kayıt birebir (insn# dahil)",
            "sonuc_3_cevrim": "3290/3290",
            "sonuc_tam_sabit_faz": "22,864 kayıt (95.6 çevrim, 360 benzersiz yazar-site)",
            "ebp_not": "sabit fazda EBP dispatch hedefi DEĞİL — yığın-slot göstergesi; kod imajda"
        },
        "karakter_sifresi": {
            "formul": "char = rol1([edi] ^ bl)",
            "edi_akisi": "0x10b86628+ bayt akışı (çevrim başına +1)",
            "bl_key_akisi": "her boru adımında xor bl,dl ile güncellenen evrimsel anahtar",
            "boru_sekiller": ["xor dl,bl; ror1; not; inc; ror1; inc", "mutasyon-kopyası başına şekle-özgü"],
            "fan_out": "10 kopya hücresi + 8 bağımsız üretim kopyası (aynı formülün mutasyonları)",
            "kanit_ciftleri": 20,
            "poz_eslemesi": "poz = (enc_adres - 0x10ba4c69)/2 — enc-word kanalı birebir (106→' ', 107→'w', 116→'k', 117→' ')",
            "motor_uretimi": " won't work anymore. — 20/20 karakter write-log kuyruğuyla satır-satır birebir",
            "düzeltme": "V380 'char = enc_low ^ K' modeli eksikti: enc-word ayrı kanıt kanalı, üretim EDI bayt akışından"
        },
        "bayrak_sadakati": {
            "kesif": "pushfd FLAGS'i yığına yazıp POINTER üretimine giriyor — bayrak hatası değer hatası olur",
            "duzeltmeler": {
                "pushfd_TF_IF": "0 (kanca davranışı; eski sabit 0x300 idi)",
                "TEST_AND_OR_XOR_AF": 0,
                "shift_ailesi_AF": 0,
                "imul_bsf_AF": 0,
                "SHLD_OF": "CF ^ MSB(sonuç) — 17 unicorn vakasıyla",
                "SHLD_16bit_tanimsiz_bolge": "değer YAZILMAZ, bayraklar hesaplanır",
                "SHRD_OF": 0
            }
        },
        "api_katmani": {
            "kesif": "#127,477,355 GetModuleFileNameW(0x100000000?, 0x2f711c, 260) → 29 — geçiş fazı DLL kendi yolunu API'den alıyor",
            "thunk": "0x77802b40 (harness emüle-API) ← [0x105cd070] imaj IAT-hücresi",
            "ilk_cagri": "#120,550,965 (kör pencere öncesi — thunk-tohumu write-log dışı, kanca kaydından enjekte)",
            "stdcall_temizligi": "esp += 4 + 4×arg_sayısı",
            "cift_buffer": "yol hem kanca adresine (0x2f711c) hem motor-push adresine (0x2f791c) yazılır — iz-sapması toleransı"
        },
        "nihai": {
            "kor_pencere_birebir": "41,706/42,739 kl kaydı (%97.6, insn# dahil)",
            "uretim_araligi": "#126,779,461 → #128,029,182 (1.25M talimat, 16 sn saf-python)",
            "kalan_1033_kayit": "GetProcessWindowStation fazı (V382)"
        }
    },
    "gorev_2_hash": {
        "durum": "kısmi — yapı çözüldü, üretim V382",
        "hash_dongusu": "0x10bca97f gövdesi (6 talimat) motorca işlendi",
        "hash2_yeri": "kuyrukta DEĞİL — kör pencere sonu (#128.029M-#128.050M) fazında hesaplanıyor",
        "el_sikisma_kontrat": "4/5 yazmaç motorla üretildi (EAX=0, EBX=0x8ab6b572, ECX=0xf36f0eea, ESI=0x10615b63)",
        "edx_farki": "motor 0x64321a13 vs gerçek 0x28381adf — hash2 sonucu yığından yükleniyor, hesap kalan fazda",
        "yeni_apis": {
            "GetProcessWindowStation": "#128,029,202 — dönüş 1",
            "GetUserObjectInformationW": "#128,042,713 — (1, 1, 0x2f737c, 12, 0x2f738c) — anti-sandbox zinciri"
        }
    },
    "gorev_3_iat": {
        "durum": "tamamlandı — çağrı-yeri bağlama tablosu",
        "baglamalar": [
            {"insn": 120550965, "api": "GetModuleFileNameW", "thunk_hucresi": "0x105cd070", "gercek_modul": "kernel32", "tablo_notu": "manifest'te ntice.sys/siwvid.sys altındaydı — düzeltildi"},
            {"insn": 127477355, "api": "GetModuleFileNameW (motor üretti)", "thunk_hucresi": "0x105cd070", "gercek_modul": "kernel32"},
            {"insn": 128029202, "api": "GetProcessWindowStation", "gercek_modul": "user32", "tablo_notu": "sice.sys altındaydı"},
            {"insn": 128042713, "api": "GetUserObjectInformationW", "gercek_modul": "user32"},
            {"insn": 216000, "api": "IsWow64Process", "gercek_modul": "kernel32"},
            {"insn": 128120000, "api": "MessageBoxW (FAIL yolu)", "gercek_modul": "user32"}
        ],
        "bulgu": "V376 manifest modül-atamasında SoftICE-grubu (ntice.sys, sice.sys, siwvid.sys) yanlış gruplamalar var — çağrı-zamanı kanıt tablosuyla düzeltilecek (V382)"
    },
    "gorev_4_sing": {
        "karar": "ertelendi",
        "gerekce": "maliyet ~saatler-günler (1M+ deneme × koşu); yarar düşük (REGPATCH tek-yazmaç yaması zaten doğal-geçiş üretiyor; SING çalışma engeli değil)"
    },
    "geriye_donuk_duzeltmeler": [
        "V380 'char = enc_low ^ K' eksikti — üretim EDI bayt akışından (Y118)",
        "V380 motor bayrak-varsayımı yanlıştı — pushfd→pointer yolu bayrak sadakatini zorunlu kıldı (Y115)",
        "V380 '0x10bca97f hash döngüsü (ptr,len) tüketir' netleştirme: hash2 HESABI ayrı fazda (kör pencere sonu)",
        "V380 kör pencere 4.8M talimat sayımı: üretim 1.25M (write-log kısıtı); ilk ~87 çevrim yapı-ca çözüldü, üretim V382"
    ],
    "re_durumu": {
        "anlayis": "~%98",
        "yeniden_insaa": "~%90",
        "degismeden": "MOB verdict tek-yazmaç yamasıyla geçiyor"
    },
    "yontemler": "Y114-Y118 eklendi → toplam 71",
    "v382_onerisi": [
        "hash2 üretimi: 2 API emülasyonu + kalan 1,033 kayıt → EDX=0x28381adf → kontrat 5/5",
        "kör pencere ilk 87 çevrim: erken snapshot + motor-geçmiş-tohumlama",
        "IAT manifest modül-atama düzeltmesi",
        "SING taraması (öncelik düşük)"
    ]
}
json.dump(d, open('/home/z/my-project/download/v381_kritik_bulgular.json', 'w'), indent=1, ensure_ascii=False)
print('v381_kritik_bulgular.json yazıldı')
print('anahtar bulgular:', len(d['gorev_1_mega_cevrim']), 'bölüm')
