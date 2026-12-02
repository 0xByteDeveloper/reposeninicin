#!/usr/bin/env python3
"""V382: kritik bulgular JSON — doğrulamalı yazım."""
import json

d = {
    "arac": "V382 — kör pencere tamamı %100 + v378c kanalı + IAT düzeltimi",
    "tarih": "2025-12-02",
    "onceki_push": "14adf47 (V381 redo)",

    "gorev_1_kor_pencere_erken": {
        "cevrim_delta_modeli": {
            "delta_hucre_sayisi": 12,
            "sayac": "[0x2f708c]=[0x2f70ec] 0x6a'dan +1/çevrim (karakter pozisyonu; gerçek yazma-logu 0x67→0x6c ile doğrulandı)",
            "tampon_ptr": "[0x2f706c]=[0x2f7088]=[0x2f70fc] +2/çevrim (taban 0x2f711c)",
            "yardimci_ptr": "[0x2f7068]=[0x2f7070] +1/çevrim (0x2f7f69-k; log 0x2f7f66→69 doğrulandı)",
            "junk": "[0x2f7074]=[0x2f70f8] 0x83/0x87/0x93 değişmeli — çevrim-başı değerleri gerçek logdan okunabilir",
            "akislar": "[edi] (0x10b86630) ve key (0x10607b01) ÇEVRİM-DEĞİŞMEZ; yalnız enc +2/çevrim (0x10ba4c69+2×sayac)",
            "cevrim_basi_yazmaclar": "ESP=0x2f705c EDI=0x10b86630 ECX=0x10702ec6 EAX=0x162eb EDX=0x10702ec6 (6/6 çevrim sabit)",
            "kl_yapisi": "126 çevrim-başı-2 kaydı (yazar 0x1056f604, EBX=0x822cdc11, ESI=0x106a3fcf, EBP=0x2f710c), mesafe 125×33,488 TAM UNIFORM"
        },
        "geri_uretim": {
            "test_k1": "C(-1): 3,289/3,289 kayıt + 4,270/4,270 yazma insn — 0 fark",
            "tam_k105": "C(-105) (karakter 1, kl[2119] #123,263,220) sürekli koşu",
            "sonuc": "157,819/157,819 kayıt %100 (insn# dahil, 58 sn) + ölüm 0x50bc3f64 birebir",
            "yazma": "60,000/60,000 insn birebir (yazma-logunun TAM kapsamı, 0 fark)",
            "okuma": "187,831/187,862 (%99.98 — 31 fark ilk ~3,600 talimatta: junk-ECX emilim penceresi, [esp+ecx] farklı adresten aynı değer=0)",
            "mesaj": "125 karakter motor üretimi + gerçek 'F' = 126 karakter TAM mesaj",
            "enc_akisi": "126 benzersiz pozisyon (0x10ba4c6b→0x10ba4d65)",
            "redo_cakisma": "kl[M-1] (#126,779,461) noktasında redo üretimiyle tam örtüşüm"
        },
        "kalan_yuzde_1_3": {
            "kurulum": "kl[0..1026] = 1,027 kayıt (#123,200,025-#123,229,780)",
            "c106": "kl[1027..2120] = 1,094 kayıt (karakter 0 geçiş çevrimi; EBP imaj 0x10702e8x yol-dizesi)",
            "iv_turetimi": "EDX=0x00025c16 (kl EBX-xor denklemi), ESP=0x2f7058 (ret okuması), EDI=0x1054853b (add edi,edx + push edi;ret dispatch zinciri)",
            "kalan": "EAX/ECX junk zinciri — iz-iterasyon V383"
        }
    },

    "gorev_2_v378c_kanali": {
        "kanal_kimligi": {
            "kesif": "v378c = REGPATCH'SİZ koşu (logda REGPATCH yok); kuyruk-delta statik → 0x10bc3f64 kolu",
            "eips_kanit": "#128,096,451 (0x10702ec6) tek-nokta yazmaç dökümü — motor 6/6 birebir",
            "yazmaclar": "EAX=0 ✓ EBX=0xf3faa6e0 ✓ (REGPATCH-öncesi doğal) EDX=0x28381adf ✓ (hash2!) ESI=0x10615b63 ✓ EDI=0x2f7104 ✓ EBP=0x10bca97f ✓"
        },
        "onemli_kesif": {
            "hash2_bagimsizligi": "hash2 sonucu (EDX=0x28381adf) ve kontrat yazmaçları REGPATCH'siz de aynı — REGPATCH yalnız kontrat-EBX'ini (0x8ab6b572) düzeltiyor",
            "el_sikisma_uzerine": "v378c el-sıkışma dispatch'ine (0x042bb869 = yamalı EBP) UĞRAMIYOR — doğal EBP ile MessageBoxW fazına akıyor",
            "0x6f6732_kimligi": "V380'in 'doğal fail-yolu' sandığı 0x6f6732 = [0x105cd08c] statik junk = LoadLibraryA'nın çözülmemiş IAT hücresi (nihai kapanış)",
            "tsc_determinizmi": "v378c TSC anlık görüntüsü v378b ile BİREBİR (0x1e8834c7) — harness deterministik"
        },
        "uretim": {
            "kayit": "157,818/157,818 (son kayıt v378a ölüm-koluna özgü — beklenen çatallanma)",
            "yazma": "59,117/60,000 insn birebir (kalan 883: post-handshake junk, 2 görünmez rdtsc)",
            "okuma": "1,219 birebir (çatallanma sonrası bölümde)",
            "api": ["GMFNW #127,477,356→29", "GPWS #128,029,203→1", "GWOI #128,042,714→1", "LoadLibraryA #128,097,876→0x77a00000"],
            "kesintisiz": "insn0'dan #128,132,935'e 4,869,714 talimat (61 sn)",
            "kalan": "akış #128,122,032'de 2 tohumsuz rdtsc'nin görünmez değerleriyle saptı; MessageBoxW (#128,141,565) ve son 46k talimat üretilmedi — canlı koşu rdtsc-kancasıyla çözülebilir"
        },
        "post_handshake_mekanizma": "LoadLibraryA(user32.dll) → modül taraması (MZ/PE @0x77a00000) → MessageBoxW(0, 0x2f711c, 0x2f792c, MB_ICONERROR) @#128,141,565 → FreeLibrary @#128,145,477 → son #128,178,817 (ret)",
        "tsc_tohum_tablosu": {"128059696": "0x1e8834c7 (kuyruk)", "128107971": "0x1e8b2716 (post-LLA#1, rdtsc=yazma-7)", "128126565": "0x1e3ae115 (post-LLA#2, tahmini)"}
    },

    "gorev_3_iat_duzeltimi": {
        "bulgu": "V376 manifest grupları çözücü-grubu ayraçları; SoftICE adları gerçek modül üyeliği değil (kanıt: GetModuleFileNameW ntice.sys+siwvid.sys'te, FreeLibrary syser.sys+GDI32.dll'de)",
        "kanitli_atamalar": {
            "GetModuleFileNameW": "kernel32", "GetProcessWindowStation": "user32",
            "GetUserObjectInformationW": "user32", "LoadLibraryA": "kernel32",
            "FreeLibrary": "kernel32", "MessageBoxW": "user32",
            "IsWow64Process": "kernel32", "LocalAlloc": "kernel32", "GetModuleHandleA": "kernel32"
        },
        "iat_slot_tablosu": "27 slot'un tamamı gerçek DLL!API atamalarıyla mob_iat_rebuild.json'a işlendi (v378c IAT-doldurma kaydından)",
        "iat_junk_sinifi": "statik junk değerleri çağrı anında API-adresi: 0x57d880→GMFNW, 0x778434→GPWS, 0x6f6732→LoadLibraryA"
    },

    "motor_gelisimi": {
        "duzeltme_8_mul": "qemu mul TÜM bayrakları hesaplar: CF=OF=(yüksek yarı≠0), AF=0, PF=parity(sonuç düşük bayt), ZF/SF=sonuç — kanıt: mul edx @#128,110,040 → pushfd [0x2f7020] gerçek 0x6 / motor 0x12; unicorn 9 vaka",
        "duzeltme_9_cmp": "cmp/test par[0] bellek-operand olabilir ('wordptr[edi]', ax) — deger() genel çözücü (ilk karşılaşma @0x106e1f78)",
        "kosucu_katmani": ["junk-API adres emülasyonu (Y127)", "TSC-tohum tablosu (3 anlık görüntü)", "rdtsc-fetch izleme", "yazma-orak kapsam filtresi", "iz-pencereli hata ayıklama"]
    },

    "geriye_donuk_duzeltmeler": [
        "V380 '0x6f6732 doğal fail-yolu' NİHAİ kAPANIŞ: LoadLibraryA statik IAT junk'u — dispatch değil",
        "V381 'v378c yamalı koşu' varsayımı yanlış: REGPATCH'siz",
        "V380 'erken bölüm üretilemez' aşıldı: çevrim-delta ile %100",
        "IAT statik junk değerleri sınıfı genelletildi (3 hücre)"
    ],

    "toplam_sayilar": {
        "kor_pencere_kayit": "157,819 + 42,739 (redo) = kör pencere TAMAMI üretildi",
        "v378c_kayit": "157,818",
        "kesintisiz_uretim": "4,869,714 talimat (61 sn saf-python)",
        "mesaj": "126/126 karakter",
        "motor_semantik_duzeltme": "toplam 9",
        "yontemler": "Y124-Y129 → 82 yöntem",
        "kalan_uretilemeyen": "kurulum+C(-106): 2,121 kayıt (%1.3); post-handshake son ~46k talimat (2 görünmez TSC)"
    },

    "re_durumu": {
        "anlayis": "~%99.5 — kör pencerenin üretilebilir kısmı %100; üç koşu kanalının yapısı çözüldü",
        "yeniden_insaa": "~%96-97",
        "kalanlar": ["kurulum+C(-106) IV junk zinciri", "post-handshake son 46k talimat (rdtsc kancası gerekli)", "SING taraması", "host/enjektör bağlamı"]
    },

    "v383_onerisi": [
        "kurulum + C(-106): iz-iterasyonla IV (kör pencere %100'ün tamamlanması)",
        "post-handshake tamamı: canlı koşu + rdtsc-değer kancası → MessageBoxW üretimi (devirt son kullanıcı görünümü)",
        "SING iki-bayt taraması (öncelik düşük)",
        "host/enjektör bağlamı"
    ]
}

json.dump(d, open('/home/z/my-project/download/v382_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
ok = json.load(open('/home/z/my-project/download/v382_kritik_bulgular.json'))
print("v382_kritik_bulgular.json yazıldı — doğrulama:")
print(f"  anahtarlar: {list(ok.keys())}")
print(f"  kanıtlı IAT ataması: {len(ok['gorev_3_iat_duzeltimi']['kanitli_atamalar'])}")
print(f"  yöntem sayısı: {ok['toplam_sayilar']['yontemler']}")
