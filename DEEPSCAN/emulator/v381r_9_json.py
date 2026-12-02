#!/usr/bin/env python3
"""V381R: kritik bulgular JSON (redo sonuçlarıyla tam yeniden yazım)."""
import json

d = {
    "arac": "V381 (yeniden yapım/redo) — kör pencere %100 + ölüm üretimi + hash2 5/5",
    "tarih": "2025-12-02",
    "onceki_push": "d7429d6 (V380)",
    "redo_gerekcesi": "ilk deneme kayıt 41,707'de (#128,029,181) yarım kaldı; bu tur tüm bulgular yeniden türetildi + eksikler tamamlandı",

    "gorev_1_sabit_faz_ve_f": {
        "iv": {
            "cevrim_yapisi": "I→S geçişleri 35 çevrim (write-log aralığı); mesafe 33,488 talimat",
            "kl_M2": "yazar `xor bl,cl` @0x1056f604 (2B) → EIP0=0x1056f606; EBX=0x822cdc11 ESI=0x106a3fcf EBP=0x2f710c; insn0=#126,779,461",
            "eip0_talimati": "mov edx, dword ptr [esp+ecx] — ilk okuma [0x2f7060]=0 (olay_okuma kanıtı)",
            "tohum": "snapshot #126,750,000 + 1,269 ara yazma",
            "edi": "0x10b86628 ([0x10b86628]=0x9a694be6)",
            "ecx": "0xB8 ([0x2f705c+0xB8]=[0x2f7114]=0 kısıtı)",
            "esp": "0x2f705c"
        },
        "sonuclar": {
            "1_cevrim": "1097/1097 (insn# dahil)",
            "3_cevrim": "3290/3290",
            "sabit_faz": "22864 kayıt birebir"
        },
        "karakter_uretimi": {
            "motor_dizesi": " won't work anymore. (20/20)",
            "uretim_mekanizmasi_iz": [
                "movzx edx, byte ptr [edi]  ; EDI=0x10607b0f akış baytı 0xa3",
                "xor dl, bl                ; 0xa3^0xf6=0x55 (evrimsel anahtar)",
                "ror dl,1 / not dl / inc dl / ror dl,1 / inc dl  ; 0xaa→0x55→0x56→0x2b→0x2c (şekle-özgü boru)",
                "xor bl, dl                ; anahtar güncellemesi",
                "mov word ptr [edx], cx @0x10789d5a  ; karakter tampona"
            ],
            "formul_duzeltmesi": "ilk denemenin char=rol1([edi]^bl) formülü borunun TEK adımı; tam üretim şekle-özgü çok-adımlı (V380 'boru şekle özgü' ile tutarlı)"
        },
        "motor_duzeltmesi_rcr": {
            "belirti": "kayıt 41,707 @#128,029,181 yazar `rcr bx,0x79` — EBX alt-word farkı",
            "koken": "motor sayıyı &0xFF (121%17=2), gerçek x86 &0x1F (25%17=8)",
            "olcum": "unicorn 16/16 vaka: RCR/RCL sonuç+CF=(sayı&0x1F)%halka; sayı=0x20 hiçbir şey yapmaz",
            "not": "ROL/ROR'da 96≡0 (mod 8/16/32) — fark yalnız RCL/RCR'da görünür; talimat-semantiği düzeltmelerinin 7.'si"
        }
    },

    "api_katmani": {
        "cagrilar": [
            {"insn": 127477355, "api": "GetModuleFileNameW", "args": [268435456, 3110940, 260], "ret": 29,
             "iat": "0x105cd070", "thunk": "0x77802b40", "modul": "kernel32",
             "not": "thunk-tohum (gerçek yazım @#120,550,965 — write-log dışı); yol args[1]'e yazılır (harness impl birebir)"},
            {"insn": 128029202, "api": "GetProcessWindowStation", "args": [], "ret": 1,
             "iat": "0x105cd09c", "thunk": "0x77a029f0", "modul": "user32",
             "not": "statik imaj 0x778434 — gerçek thunk görünmez-harness-yazması; else-dalı retv(1)"},
            {"insn": 128042713, "api": "GetUserObjectInformationW", "args": [1, 1, 3111724, 12, 3111740], "ret": 1,
             "iat": "0x105cd0a0", "thunk": "0x77a02a60", "modul": "user32",
             "not": "nIndex=1=UOI_FLAGS → pvInfo'a (0,0,WSF_VISIBLE) 12B; stdcall esp+=24"}
        ],
        "düzeltme": "ilk deneme GWOI tamponlarını 0x2f737c/0x2f738c yazmıştı — gerçek 0x2f7b2c/0x2f7b3c (api_insn kanıtı)"
    },

    "catallanma_ve_olum": {
        "kesif": "kuyruk-delta hücresi [0x10615f1e] koşuya-özgü (TSC-junk türevi): v378a=0x5dbd48fd (statik+1), v378b=0x5dbd48fc (statik)",
        "v378a": "EBX=0x6660c008 @#128,058,017 → add ebp,edx → dispatch 0x50bc3f64 → FETCH-UNMAPPED → KOŞU ÖLDÜ @#128,058,031",
        "v378b": "EBX=0x2660c008 → dispatch 0x10bc3f64 (geçerli) → REGPATCH → el-sıkışma",
        "olum_uretimi": "motor --dogal: 42739/42739 kayıt + 0x50bc3f64 @#128,058,031 — gerçek crash (v378a_ozet) ile bayt-bayt birebir",
        "duzeltmeler": [
            "v378a keylog sonu (#128,058,017) KAP değil koşunun ölümü — 159,939 kayıt",
            "V380 'doğal fail-yolu 0x6f6732' öngörüsü YANLIŞ — doğal koşu verdict'e hiç ulaşmıyor"
        ]
    },

    "gorev_2_hash2": {
        "tsc_tohum": {
            "insan_okunur": "rdtsc @#128,059,696 (0x1076bc3e) → EAX=0x1e8834c7 → [0x2f7104] (@#128,059,706, v378b yaz-log kanıtı)",
            "neden": "motor tsc+=0x10 modeli 0x1500 üretti → yanlış (ptr,len)=(0x1078a194,414) seçimi; tohumla doğru (0x10719ff1,1653)",
            "mekanizma": "cpu.tsc_tohum={insn:değer} — insn-bazlı anlık görüntü enjeksiyonu; ortam-bağımlı değerler tohum alanıdır"
        },
        "dongu": {
            "giris": "#128,066,659 0x10bca97f: mov ecx,[edi] — [0x2f7100]=0x10719ff1 (ptr), [0x2f7104]=0x675 (len=1653)",
            "ptr_yazimi": "#128,066,585 [0x2f7100]←0x10719ff1 (0x10000000+0x719ff1); len @#128,063,946",
            "okuma": "tam 1,653 okuma @0x10719ff1+ (ilk #128,066,675) — V377 iddiası birebir doğrulandı",
            "sonuc_yazimi": "#128,096,433 [0x2f7104]←0x28381adf (eip 0x1060b35b; not edx @0x1060b356)",
            "son_karistirma": "ESI=tablo[ESI*4+0x10572628] yürüyüşü 0↔0x6426319e 2-döngüsüne yakınsar (TSC-junk 1 yinelemede soğurulur); EDX=(EDX>>8)^ESI^0x6426319e"
        },
        "el_sikisma": {
            "adres": "0x042bb869", "insn": 128096464,
            "not": "gerçek v378b koşusunun bittiği talimat (crash FETCH-UNMAPPED) — motor aynı talimatta ulaştı",
            "kontrat": {"EAX": "0x0 ✓", "EBX": "0x8ab6b572 ✓", "ECX": "0xf36f0eea ✓",
                        "EDX": "0x28381adf ✓ (hash2 — motorun kendi üretimi)", "ESI": "0x10615b63 ✓"},
            "kontrat_sonuc": "5/5 — TAMAM"
        },
        "regpatch": {
            "nokta": "#128,066,700 @0x105824ee (`mov esi,[esi*4+0x10572628]`)",
            "zamanlama": "harness kanca-sırası: keylog kontrolünden SONRA, talimat öncesi → değişim sonraki talimatta tespit; yazar=yama talimatı",
            "tsc_junk_kaydi": "klb #128,066,700: EBX ✓ EBP ✓; ESI gerçek=0x3fb7b52 (host-TSC türevi tablo-sonucu) — eşleşme beklenmez, akış soğurur"
        },
        "yazma_dogrulamasi": "54,472 yığın yazması v378b logunun sonuna (#128,096,433) kadar birebir",
        "duzeltme": "ilk denemenin 'hash2 kör pencere sonunda hesaplanıyor' iddiası YANLIŞ — REGPATCH'ten sonra hesaplanıyor; olay_okuma yalnız YIĞIN okur (imaj okumaları hiçbir logda görünmez)"
    },

    "gorev_3_iat_baglama": {
        "tablo": [
            {"insn": 120550965, "api": "GetModuleFileNameW", "iat": "0x105cd070", "thunk": "0x77802b40", "modul": "kernel32"},
            {"insn": 127477355, "api": "GetModuleFileNameW (motor-üretim)", "iat": "0x105cd070", "thunk": "0x77802b40", "modul": "kernel32"},
            {"insn": 128029202, "api": "GetProcessWindowStation (motor-üretim)", "iat": "0x105cd09c", "thunk": "0x77a029f0", "modul": "user32"},
            {"insn": 128042713, "api": "GetUserObjectInformationW (motor-üretim)", "iat": "0x105cd0a0", "thunk": "0x77a02a60", "modul": "user32"},
            {"insn": 227181, "api": "IsWow64Process", "modul": "kernel32"},
            {"insn": 128097875, "api": "LoadLibraryA(user32.dll) — v378c el-sıkışma-sonrası", "modul": "kernel32"},
            {"insn": 128141565, "api": "MessageBoxW(0,0x2f711c,0x2f792c,MB_ICONERROR) — v378c", "modul": "user32"},
            {"insn": 128145477, "api": "FreeLibrary — v378c", "modul": "kernel32"}
        ],
        "duzeltme_v379": "'#128.12M MessageBoxW verdict-öncesi' → #128,141,565, el-sıkışma SONRASI faz (v378c; koşu #128,178,817'ye kadar)",
        "not": "SoftICE-isimleri (ntice/sice/siwvid.sys) VM import planının çözücü-grubu etiketleri; gerçek çözümleme kernel32/user32"
    },

    "toplam_sayilar": {
        "kor_pencere_v378a": "42,739/42,739 kayıt (%100) + ölüm 0x50bc3f64 birebir",
        "kuyruk_v378b": "299/299 kayıt",
        "surekli_uretim": "insn0→el-sıkışma 1,317,003 talimat (saf-python 16 sn)",
        "motor_duzeltmeleri": ["RCR/RCL sayı-maskesi &0x1F (unicorn 16/16)", "TSC-tohum mekanizması"],
        "kaynak_duzeltmeleri": ["REGPATCH kanca-sırası zamanlaması", "TSC-junk kaydı toleransı", "çatallanma mantığı"],
        "tohumlar": ["3 IAT thunk", "1 kuyruk-delta hücresi (koşuya-özgü)", "1 TSC anlık görüntüsü"],
        "yontemler": "Y119-Y123 eklendi → 76 yöntem"
    },

    "re_durumu": {
        "anlayis": "~%99 — kör pencere içeriği ve sonlanmaları iki koşuda da tam çözüldü/üretildi",
        "yeniden_insaa": "~%93-94 — kontrat 5/5 motor-üretimli, hash2 motorun kendi hesabı",
        "kalanlar": ["kör pencere erken ~106 çevrim (#123.2M-#126.78M — write-log yok)", "IAT manifest modül-gruplama düzeltimi", "el-sıkışma-sonrası faz (v378c)", "host/enjektör bağlamı"]
    },

    "v382_onerisi": [
        "kör pencere erken bölümü: erken snapshot + okuma-tohumlama denemesi (yapı çözüldü; kayıt-bazlı %100 için yeni log gerekebilir)",
        "el-sıkışma-sonrası faz (v378c): LoadLibraryA→MessageBoxW→FreeLibrary zincirinin devirt üretimi",
        "IAT manifest modül-gruplama düzeltimi",
        "SING taraması (öncelik düşük)"
    ]
}

json.dump(d, open('/home/z/my-project/download/v381_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print("v381_kritik_bulgular.json yazıldı — doğrulama:")
ok = json.load(open('/home/z/my-project/download/v381_kritik_bulgular.json'))
print(f"  anahtarlar: {list(ok.keys())}")
print(f"  API tablosu: {len(ok['gorev_3_iat_baglama']['tablo'])} çağrı-yeri")
print(f"  kontrat: {ok['gorev_2_hash2']['el_sikisma']['kontrat_sonuc']}")
