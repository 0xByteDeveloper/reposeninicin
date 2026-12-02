#!/usr/bin/env python3
"""V380 kritik bulgular JSON — makine-okur özet."""
import json

bulgular = {
    "surum": "V380",
    "tarih": "2026-12-02",
    "ana_kazanimlar": {
        "saf_python_yuruyus": {
            "betik": "scripts/v380_motor.py",
            "girdi": "statik imaj + IV(EBP=0x10bd2aab, EBX=0xe9103b4b, ESI=0x10b87f42, EDI=0x2f70fc, ESP=0x2f705c @#128,050,025) + 112 bayt VM-yığını tohumu",
            "dogal_kosu": {"deger_eslesme": "576/578", "insn_dahil": 576, "son_eip": "0x6f6732", "son_insn": 128068894,
                           "not": "2 fark = v378b REGPATCH kayıtları; doğal verdict-FAIL yolu öngörüsü"},
            "yamali_kosu": {"regpatch": "EBX ^= 0x8a231d78 @#128,066,700", "deger_eslesme": "577/578", "insn_dahil": 576,
                            "son_eip": "0x042bb869", "son_insn": 128067484,
                            "not": "el-sıkışma dispatch hedefi motorla üretildi; v378b'deki 30k hash döngüsü motor yolunda atlandı (TSC-junk yol farkı)"},
            "insn_ilk_fark_indeksi": 576,
            "kanit": "insn# hizalaması = junk yollar dahil tam determinizm"
        },
        "kor_pencere_kimligi": {
            "pencere": "#123.2M-#128.05M (~4.8M talimat)",
            "sonuc": "DİZE ÇÖZÜCÜ (segment-hash DEĞİL — V379 hipotezi düzeltildi)",
            "uyari_dizesi": {
                "metin": "File corrupted! This program has been manipulated and maybe it's infected by a Virus or cracked. This file won't work anymore.",
                "kodlama": "UTF-16LE", "karakter": 126, "tampon": "0x2f711c",
                "sifreli_kaynak": "0x10ba4c69 (.retard1, ofset 0x654c69)",
                "sure": "#123.33M-#127.47M", "cevrim": "33,488 talimat/karakter, ~121 çevrim",
                "kaynak_kimligi": "VMProtect standart bütünlük-uyarı mesajı"
            },
            "yol_dizesi": {
                "metin": "C:\\game\\metin2-mobware-v3.dll",
                "tampon": "0x2f791c", "nt_biçimi": "\\??\\C:\\game\\metin2-mobware-v3.dll @0x2f7b6c",
                "kaynak": "~0x10702ec6+", "sure": "#127.47M-#128.05M"
            }
        },
        "cevrim_yapisi": {
            "yazar_cevrim": 1096, "talimat_cevrim": 33488, "bloklar": [27, 688, 381],
            "degismevezlik": {"EBX": "1096/1096", "ESI": "1096/1096", "EBP": "1096/1096"},
            "okuma": "1.156 okuma/çevrim: 1.154 sabit adres, 2 okuma +2 ilerleyen (şifreli kaynak)",
            "yazma": "1.423 yazma/çevrim: 1.422 birebir, 1 ilerleyen (+2, dize tamponu)",
            "yigin_penceresi": "0x2f70e0-0x2f7b4c (37 hücre okuma seti)"
        }
    },
    "mimari_yeni_kanitlar": {
        "handler_anatomisi": "[EDI opcode dword (+4)] + [opsiyonel ESI bayt adımı: xor al,bl + şekle-özgü boru → bl] + [VM-yığın: [esp+bayt_çıktısı]=opcode] + [ESI dword adımı: xor edx,ebx + boru → delta → ebx, ebp] + [add ebp,delta; push ebp; ret]",
        "keylog_ebp_semantigi": "kayıt EBP'si = MEVCUT handler girişi; dispatch hedefi = EBP+delta",
        "noop_yazici": "bayt adımı her ziyarette çalışır; boru çıkışı 0 (zehir baytı=bl^0xFE) → bl^=0 → keylog'a kayıt düşmez; 7 görünmez no-op",
        "determinizm": "164 handler: 156 tam deterministik; 8 'çakışan' = 7 no-op/bileşik artefakt + 1 hash döngüsü",
        "ja_mekanizmasi": "lea edx,[esp+0x60]; cmp edi,edx; ja dispatch — 6 mutasyon-kopyası; çıkış: EDI≤ESP+0x60 (son yazmaçlar EDI=0x2F6B64 < 0x2F6BBC kanıt)",
        "faz_gecisi": "mov esi,[edi] @0x10bd5c93 (VM yığınından) + mov ebx,esi @0x1061a300 (anahtar reset)",
        "dispatch": "add ebp,delta; push ebp; ret (veya jmp ebp); ja hedefi = dispatch noktaları (0x10613cd9=push ebp;ret vb.)"
    },
    "geriye_donuk_duzeltmeler": [
        {"v379_bulgu": "232 EBP→site çakışması = koşullu dallanma", "duzeltme": "ARTIFAKT: bileşik handler (2 yazar/ziyaret) + no-op filtresi; motor 576 kaydı insn#-dahil üretince akış-determinizmi KANITLANDI"},
        {"v379_bulgu": "kör pencere = segment-hash fazı", "duzeltme": "DİZE ÇÖZÜCÜ: VMProtect uyarı mesajı + DLL yolu; bölge-hash yok"},
        {"v379_bulgu": "faz sırası slot→bytecode", "duzeltme": "bytecode FAZI önce (#128.05M), slot fazı sonra (#128.056M)"},
        {"v379_bulgu": "bytecode fazında dword zincirleri anahtarsız", "duzeltme": "EDI opcode akışı anahtarsız; ESI dword adımları ANAHTARLI (xor edx,ebx)"},
        {"kesilen_oturum": "ja hep 0x1076153c'te (95 adet)", "duzeltme": "6 mutasyon-kopyası var (734 ja, 6 site); sayı eksikti"}
    ],
    "motor_bug_defteri": [
        "rol anında '1' özel-durumu CL yazmacını okutuyordu (rol ecx,1 no-op oluyordu)",
        "sub/sbb aynı dal — düz sub CF borcunu alıyordu (0x8d-0xfa=0x92≠0x93)",
        "cmov önek dilimi [5:] boş koşul — [4:] olmalı",
        "hücre-tohumu çakışması (2-bayt hizalı dword okumaları) → kronolojik bayt-tohumu",
        "tanımsız-x86 (66-bswap16, shld/shrd sayı≥bits, shift taşması) unicorn-ölçümüyle aynalandı"
    ],
    "yuzdeler": {
        "anlayis_re": "~%97 (+1)",
        "tam_yeniden_insa": "~%86-88 (+4)",
        "vip_statik_devirt": "%85 (kuyruk fazı çözüldü; mega-çevrim f() + hash döngüsü kaldı)",
        "kor_pencere": "%95 (kimlik+çevrim yapısı; f() kaldı)"
    },
    "sonraki_adimlar": [
        "mega-çevrim f() çıkarımı (motor + 25 gözlenmiş (enc,char) çifti)",
        "hash döngüsü içi statik çıkarım (EDX=hash2-sonucu üretimi)",
        "v380a doğrulama koşusu (doğal fail-yolu 0x6f6732 canlı test)",
        "IAT üretim-bağlama",
        "SING iki-bayt tarama (maliyet/yarar sonrası)"
    ]
}

with open('/home/z/my-project/download/v380_kritik_bulgular.json', 'w', encoding='utf-8') as f:
    json.dump(bulgular, f, ensure_ascii=False, indent=1)
print("v380_kritik_bulgular.json yazıldı")
