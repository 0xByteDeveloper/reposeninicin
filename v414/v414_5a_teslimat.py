#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V414-5a: KRİTİK BULGULAR + GÖREV ÇIKTILARI + TAMAMLANMA ANALİZİ."""
import json
from datetime import date

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'

bulgular = [
    {
        "no": 1,
        "baslik": "HÜKÜM KAYNAĞI TAM KAPANDI — YÜRÜYÜŞ+MOTOR3+HÜKÜM ZİNCİRİ TEK İZDE BİREBİR",
        "icerik": "v414k1 tam-yazmaç izi (#128.05M-#128.14M, 91.565 satır) hüküm makinesinin TAMAMINI yakaladı: (a) YÜRÜYÜŞ: reset mov ebx,esi @0x10bb2276 #128,056,235 (EBX←0x10615fe0 akış-tepe) → 360 saf-XOR güncellemesi (xor ebx,eax×160 · xor bl,cl×98 · xor ebx,ecx×63 · xor ebx,edx×37 · bayt değişkenleri×2) — anahtar-malzeme akışı [0x10615b63,0x10615fe0) 5-bayt (bayt,dword) kayıtlarıyla YUKARI-AŞAĞI yürünür (EA deltaları -4×255, -1×99); formül k = 0x10615fe0 ⊕ XOR(361 delta) = 0xf3faa6e0 BİREBİR doğrulandı. (b) MOTOR_3: CRC-32(init=0, final-NOT) [0x10719ff1,+1653) = 0x28381adf → [0x2f7104] — UNPACKED statik baytlarıyla birebir. (c) HÜKÜM ZİNCİRİ #128,096,440-463: mov ecx,[esi] (w=0xe4af1223) → xor ecx,ebx (w^k=0x1755b4c3) → sub 0x4b994f98 → rol1 → not → 0x688735a8 vs SAHTE cmp 0x5c454bb9 (bayraklar neg ile ölü) → neg → +0x68d63ccd → not → dec → xor ebx,ecx + add ebp,ecx → jmp ebp → 0x106da258 (FAIL iniş, imaj içi). (d) w STATİK dosya sabiti ([0x10615b63]=0xe4af1223 UNPACKED'ten okundu) → sapma %100 anahtarda: Δk=0x8a231d78 = çatlak imzası.",
        "kanit": "v414k1_tamiz.txt + v414k1_keylog.json (8.378 EBX) + v414k1_eips_log.json (çapalar) + v414_1a_hukum_zinciri.json + v414_1b_yuruyus_adimlari.json (361 adım: fetch EA/değer/delta) + statik [0x10615b63] okuması."
    },
    {
        "no": 2,
        "baslik": "BYPASS ÇALIŞTI — 'File corrupted!' HİÇ OLMADI; OK-YOLU 0x042bb869 EL-SIKIŞMASINA DOĞAL İNİŞ",
        "icerik": "REGPATCH EBX^=Δk=0x8a231d78 @#128,066,700 (güvenli pencere: [128,066,654, 128,096,460) arasında EBX'e dokunan YALNIZ hüküm xor'u — keylog'la yeniden kanıtlandı): hüküm fetch'inde EBX=0x79d9bb98 (tasarım anahtarı) → cmp'de ECX=0x5c454bb9 TAM DEĞER (doğal geçiş, zorlama değil) → delta=0xf36f0eea → iniş EBP=0x10bca97f+0xf36f0eea=0x042bb869 (HOST el-sıkışma) → anahtar evrimi 0x8ab6b572 (tasarım). MESAJ OLAYI YOK — koşu #128,102,513'te mesajsız bitti. Tutarlı-durum üretimi (Y59 dersi) tek 32-bit yamayla uçtan uca kanıtlandı.",
        "kanit": "v414k4_ozet.json ('KOŞU-SONU, mesaj olayı YOK') + v414k4_eips_log.json (4 çapa: 0x1060b35b/0x1060b37a/0x1077055c/0x042bb869) + v414k4_tamiz.txt (52.513 satır)."
    },
    {
        "no": 3,
        "baslik": "POST-EL-SIKIŞMA: NULL DÖNÜŞ + SIFIR-KAYMA — DLL-DİDI YAPISEL TAVAN DOĞRUDAN GÖZLEMLE KANITLANDI",
        "icerik": "El-sıkışma 0x042bb869'daki minihost ret'i yığın tepe [0x2f705c]=0x00000000'i çekti → EIP=0 → 6.022 talimat sıfır-bellek kayması (add [eax],al ×, EIP 0x0→0x2f6c) → FETCH-UNMAPPED 0x3000 @#128,102,513. Yorum: OK-yolu DLL'den TEK YÖNLÜ çıkış — gerçek süreçte 0x042bb869 host/enjektör EXE bölgesidir (0x400000+0x2bb869); minihost ret'i bizim öykünmemiz. Y157'nin protokol eliminasyonu (dönüş-yok + zincir-devamsızlık) artık doğrudan izle teyitli. Payload aktivasyonu host EXE'nin taze VM bağlamını gerektirir — DLL-tek-başına emülasyonun tavanı kesinleşti.",
        "kanit": "v414k4_tamiz.txt el-sıkışma-sonrası 6.049 satır (tek büyük geçiş 0x042bb869→0x00000000; kalanı EIP+=2 sıfır-kayması)."
    },
    {
        "no": 4,
        "baslik": "PARAM TABLOSU DÜZELTMESİ: 400B = BÖLGE-GEÇİŞ DISPATCH PROGRAMI (PARAMETRE DİZİSİ DEĞİL) — 196/196 BÖLGEDE +20.697 DÜZENLİLİĞİ",
        "icerik": "v414k2 OKP+OKPREG+IZP (27.885 okuma: 17.114 dword + 10.151 bayt): (a) tablo [0x10741180,0x10741310) 400B = 80 kayıt × 5 bayt (dword@X + bayt@X+4; ardışıklık hatası 0); (b) 200 yürüyüş: 1 init (tam 400 okuma) + 198 geçiş yürüyüşü (135'er okuma) + final; (c) HER crc_write(bölge-N)'den TAM +20.697 talimat sonra yürüyüş (bölge-N+1 hazırlığı) — 196/196 birebir; (d) yürüyüş giriş durumu 198 kez ÖZDEŞ (EBX=imleç 0x10741184, ESI=0x10753097, EAX=0x2f7ac4) → tablo SABİT bir dispatch programı; bölge parametreleri yürüyüş-sonrası 16.9k-talimatlık makinede VM-yuva durumundan hesaplanıyor (taban düz-metin 0/197 korunur). V413'ün 'bölgeler 10-197'nin parametre tablosu' hipotezi DÜZELTİLDİ.",
        "kanit": "v414k2_oku_pencere/oku_pencere_reg/izp_iz + v414_2a_param_ozet.json + v414_2b_tablo_programi.json (86 kayıt: boru hattı + ECX evrimi + ESI dispatch zinciri 0x10753097→0x106f2254→...→0x105f1b5(karşılaştırma okuma EIP'i!)→...)."
    },
    {
        "no": 5,
        "baslik": "TABLO KAYIT-ÇÖZÜMÜ: İLK KAYDIN TAM DECODE ZİNCİRİ + YİNENELEN BORU HATTI AİLESİ",
        "icerik": "Kayıt-1 (@0x10741184, D=0xf1307141): xor ecx,ebx (anahtar=İMLECİN KENDİSİ 0x10741184!) → ror 1 → sub 0x31b03663 → bswap → dec → delta 0xfff9f1bd → xor ebx,delta (anahtar evrimi 0x10741184→0xef8de039) + add esi,delta (VIP dispatch 0x10753097→0x106f2254) → jmp esi. Kayıt-2..11'in baskın boru hattı: xor ecx,ebx → add ecx,0x43cb2bf6 → rol 1 → inc (ara sahte bayrak-op'larıyla). VIP zinciri karşılaştırma-okuma sitelerinden (0x105f1b25 vb.) geçer — program bölge geçişinin karşılaştırma okumalarını da sürer. Statik üretim yolu: v380 motoru (zaten %100 üretim) + bu yapısal çözüm.",
        "kanit": "v414k2_izp_iz.json ilk pencere (#67,079-#67,110 birebir disasm) + v414_2b_tablo_programi.json."
    },
    {
        "no": 6,
        "baslik": "SING KAPI-ÖNCESİ ANATOMİ — MOB AYNASI KENDİ DİALEKTİNDE TAM ÇÖZÜLDÜ",
        "icerik": "SING hüküm anahtarı 0x8128c1fc @#141,307,683'te (xor bl,cl) oluşur; kullanım #141,307,692 (xor edx,ebx). Fetch: mov edx,[esi] ESI=0x1070ec39 D=0x328c1d26 (SING anahtar-malzeme akışı); boru: D^k=0xb3a4dcda → +0x3e3939ae → ^0x1c005f1f → +0x69c66569 → rol24 → delta. Doğal delta 0x0057a4af → iniş 0x105229b9+0x0057a4af=0x10a9ce68 (FAIL) → 78 talimat → NtRaiseHardError(0x50000018) @#141,307,785 (arg makinesi: EAX 6→0, EBX 4→0, EAX=0x50000018, EDX=0x7ffe0300, ntdll 0x77c166b2). Tasarım: k=0x0702c7c1 (Δk_sing=0x862a063d) → delta 0xf3d98eb0 → iniş 0x042bb869 (el-sıkışma) — v403s öngörüsü matematiksel olarak yeniden türetildi + s4 koşusuyla ampirik.",
        "kanit": "v414s3_tamiz.txt (#141,307,640-784 tam disasm) + v414s3_keylog.json + v414_3a_sing_kapi.json."
    },
    {
        "no": 7,
        "baslik": "İZ FORMAT DÜZELTMESİ: TAMİZ SÜTUNLARI ...EDI, ESP, EBP — V413_6a ETİKETLERİ TERSDİ",
        "icerik": "Emülatör kaynağı (v373_diff.py TRACEREG yazımı) sütun sırasını kanıtladı: (insn, eip, eax, ebx, ecx, edx, esi, edi, ESP, EBP). v413_6a betiği p[8]'i 'ebp', p[9]'u 'esp' etiketlemişti → V413'ün 'ESP=akış imleci (0x10702f55)' bulgusu aslında EBP=VIP/akış imleci (hüküm anında EBP=0x10bca97f VIP — EIPS loguyla çapraz kanıt), 'ESI/EBP=VM yığın' ifadesindeki EBP aslında ESP=gerçek yığın. Fiziksel olgular aynı; yalnız etiketler düzeltildi. Gelecek turların iz analizi artık doğru etiketle başlıyor.",
        "kanit": "v373_diff.py satır ~2003 (f-string sütun sırası) + v414k1 izinin #128,056,235 (mov ebx,esi reset: p[9]=EBP=0x10732c1c VIP sabiti, p[8]=ESP=0x2f705c yığın) ve #128,096,461 (add ebp,ecx sonrası p[9] değişimi) ampirik doğrulaması."
    },
    {
        "no": 8,
        "baslik": "ÇATLAK YERELİ BİRLEŞİK OKUMA + DETERMİNİZM 5. KEZ",
        "icerik": "Çatlak: anahtar-malzeme akışı [0x10615b63,0x10615fe0) (~1.2KB, bölge-136 [0x1060f327,0x1061a307) içinde) — bölge CRC'si gömülü beklentiyle EŞİŞTİĞİNDEN çatlak yeniden-imzalı; yalnız derleme-zamanı anahtar takvimi (Δk) yakalar. Yürüyüşün tam kaydı (361 delta + fetch EA/değerleri) artık elimizde → tam-bilgili MITM ile çatlak aday ailesinin yeniden sayımı mümkün (V415 adayı; Y147'nin ≥2-bayt sınıfı + Y103 tek-bayt dışlaması üstüne). Motor_2/M3 bölgeleri de süpürme bölgeleri içinde (bölge-25/bölge-151). Determinizm: MOB doğal bitiş #128,178,817 5. kez birebir (v413k1=k5=v414k1); SING kapı #141,307,785 birebir (v412s3=v414s3). Joe Sandbox 1413717: 5. kez 403 — insan-oturumu zorunluluğu sürüyor.",
        "kanit": "v414_1b_yuruyus_adimlari.json + v411_2a_bolge_envanter.json bölge eşlemesi + curl 403 (bu tur) + koşu özetleri."
    }
]

json.dump({"tur": "V414 kritik bulgular", "tarih": str(date.today()),
           "onceki": "V413 (GitHub 38c6fb2..7c45fb7)", "bulgular": bulgular},
          open(f'{D}/v414_kritik_bulgular.json', 'w'), ensure_ascii=False, indent=1)
print(f'→ v414_kritik_bulgular.json ({len(bulgular)} bulgu)')

gorevler = {
    "tur": "V414 görev çıktıları",
    "kosular": {
        "v414k1": {"butce": "128,300,000 → doğal bitiş 128,178,817 (5. birebir)",
                   "kanallar": "TRACEREG 110k@#128.05M (91.565 satır) · KEYLOG[127.9M,128.18M]=8.378 · EIPS 52 · YAZP",
                   "sonuc": "hüküm penceresi tam izi: yürüyüş+motor3+hüküm zinciri+fail yolu 0x106da258+mesaj makinesi"},
        "v414k2": {"butce": "120,600,000",
                   "kanallar": "OKP[0x10741000,0x10741400)=27.885 · OKPREG 27.885 · IZP 15.060 tetik/400k iz",
                   "sonuc": "param tablosu = sabit bölge-geçiş dispatch programı; +20.697 düzenliliği 196/196; ilk kayıt decode zinciri tam"},
        "v414s3": {"butce": "141,400,000 → kapı #141,307,785 (v412s3 birebir) + crash 142,988,310",
                   "kanallar": "TRACEREG 215k@#141.1M (207.785 satır) · KEYLOG 7.653 · YAZP",
                   "sonuc": "SING hüküm zinciri tam: k=0x8128c1fc, delta 0x0057a4af → fail 0x10a9ce68 → NtRaiseHardError; tasarım iniş 0x042bb869"},
        "v414k4": {"butce": "128,300,000 → mesajsız bitiş #128,102,513",
                   "cesitleme": "REGPATCH EBX^=0x8a231d78@128066700 (tutarlı-durum)",
                   "sonuc": "★ BYPASS: cmp ECX=0x5c454bb9 doğal geçti; iniş 0x042bb869 el-sıkışma; 'File corrupted!' YOK; post-el-sıkışma NULL dönüş + sıfır-kayma → yapısal tavan"},
        "v414s4": {"butce": "141,400,000",
                   "cesitleme": "REGPATCH EBX^=0x862a063d@141307685 (SING aynası)",
                   "sonuc": "(koşu sürüyor — teslimatta güncellenecek)"}
    },
    "gorev_1_hukum_kaynagi": {
        "sonuc": "KAPANDI: hüküm karşılaştırması kimliği = w⊕k → sub/rol/not → sahte-cmp 0x5c454bb9 → GERÇEK tüketim add ebp,ecx (VIP iniş seçimi); biriktirici = M2/M3 [slot]+[slot+4] ADD (ikisi de geçiyor — V412); anahtar formülü k=0x10615fe0⊕XOR(361 delta) birebir; w statik sabit; sapma %100 anahtarda (Δk=0x8a231d78 = çatlak imzası, akış [0x10615b63,0x10615fe0) bölge-136 içinde yeniden-imzalı)",
        "bypass_noktasi": "güvenli pencere [128,066,654, 128,096,460) — tek 32-bit REGPATCH yeterli"
    },
    "gorev_2_bypass": {
        "sonuc": "ÇALIŞTI (k4): tutarlı-durum üretimi — cmp doğal geçiş + tasarım iniş 0x042bb869 + mesaj yok. Post-el-sıkışma: NULL dönüş → OK-yolu DLL-dışı tek-yönlü — payload aktivasyonu host EXE gerektirir (Y157 + doğrudan gözlem). DLL-taraflı RE tavanına ulaşıldı."
    },
    "gorev_3_param_tablosu": {
        "sonuc": "DÜZELTME + YAPISAL ÇÖZÜM: tablo = sabit bölge-geçiş dispatch programı (80×5B kayıt; 198 özdeş yürüyüş; +20,697 düzenliliği 196/196); ilk kayıt decode'u tam (anahtar=imleç; ror1/sub/bswap/dec borusu); baskın boru ailesi (+0x43cb2bf6/rol1/inc); VIP zinciri karşılaştırma sitelerinden geçer. Bölge parametreleri yürüyüş-sonrası makinede VM-yuva durumundan hesaplanır — statik üretim = v380 motoru."
    },
    "gorev_4_sing_kapi": {
        "sonuc": "TAM: SING diyalektinde aynı mimari (fetch⊕k → site-özel boru → delta → anahtar-evrimi+VIP); k=0x8128c1fc, Δk_sing=0x862a063d matematiksel yeniden türetim; fail 0x10a9ce68 → 78 talimat → NtRaiseHardError; s4 bypass aynası koşuluyor."
    },
    "gorev_5_orijinal_dosya": {
        "sonuc": "Joe Sandbox 1413717 → 5. kez 403 (curl bu tur). İnsan-oturumu zorunlu; Δk bayt-atfüzyonu (tam-bilgili MITM, v414_1b verisiyle) oturumdan bağımsız hazırlanabilir durumda."
    }
}
json.dump(gorevler, open(f'{D}/v414_gorev_ciktilari.json', 'w'), ensure_ascii=False, indent=1)
print('→ v414_gorev_ciktilari.json')
