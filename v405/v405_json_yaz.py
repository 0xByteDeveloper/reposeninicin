#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V405 kritik bulguları JSON'a yazar (DURUM_RAPORU_V405.md ile eşzamanlı)."""
import json

B = {
 "tur": "V405",
 "tarih": "5 Aralık 2026",
 "onceki": "V404 (commit 6f1e84b)",
 "kosular": {
  "v405a": "524 senaryo (2 fn2-iz + fn1-ctrl + 521 fn1 süpürmesi): 522 LoadLibraryA çağrısı NAMELOG+FN1DUMP ile yakalandı; fn2 izleri TRACEDUMP kapanış-hatası nedeniyle yazılamadı (fn1 verisi temiz)",
  "v405b_1": "fn2 izleri — TRACE döküm hatası (aynı kapanış sorunu) — kayıp",
  "v405b_2": "fn2 izleri TEMİZ: fn2-iz 10.591 eip + 426 yazma + 165 yazmaç; fn2-eax-edi-iz 39.294 eip + 1.378 yazma + 613 yazmaç"
 },
 "gorev1_fn2_algoritma": {
  "kimlik": "fn2 (0x106e4c96) = SVM PROGRAM GİRİŞİ: push 0x6cce46ee; call 0x105590ba → tam yazmaç-bağlamı VM yığına itilir → anahtar-çizelgesi yorumlayıcısı → 12-dword görev kaydı → API ÇAĞIRMAZ (hazırlık/kayıt kodu)",
  "vm_prologu_canli": "0x105590ba: push ebx; pushfd; push eax; push edi; push edx; push esi; push ebp; push ecx; mov edx,0; push edx — izdeki 11 yığın yazması el-sıkışma yazmaçlarıyla BİREBİR (0x8ab6b572, 0x17-eflags, 0x2f7104, 0x28381adf, 0x10615b63, 0x106e4c96-ebp=VIP, 0xf36f0eea-ecx=δ, 0)",
  "yorumlayici": "movzx esi,[eax] (iş-listesi baytı opcode) → xor esi,edx (yuvarlanan anahtar) → and 0xff → mov esi,[esi*4+0x10780a9c] (256×4B ANAHTAR-MUTASYON sabit tablosu — rastgele görünümlü dword'lar, handler adresi DEĞİL) → shr edx,8; xor edx,esi; inc eax; dec ecx → dispatch: push reg;ret / jmp edi gadget'ları; ikinci tablo 0x10b46d28 (ECX-anahtar: shr ecx,8; xor ecx,esi) — çoğaltılmış çizelgeler V393 '1.346 kopya decoder' ailesiyle uyumlu",
  "durdurma": "yığın-sınırı: lea edx,[esp+0x60]; cmp ebp,edx; ja → dispatch (fn2-iz'de 57× ve 27× alt-döngüler) + sayaç (dec ecx); VM yığını 0x2f6f00-0x2f7100, ESI ±4 slot push/pop",
  "gorev_kaydi": "12 dword [0x106e4c6e..0x106e4c9a] EBP alçalan imleçle: +0=çalışma-alanı 0x441ae86c, +4=0, +8=δ 0xf36f0eea (eax-edi: 0x1073a2c9), +0xc=VM-yığın-ptr 0x2f7218, +0x10=hash2 0x28381adf, +0x14=user32.dll 0x1058d892, +0x18=0|1, +0x1c=0xce46ee68 (giriş sabiti), +0x20=0x46, +0x24=0, +0x28=self/fn2|user32, +0x2c=0x46|2",
  "iz_profilleri": {
   "fn2_iz": "10.591 insn · 4.342 tekil EIP · 426 yazma (12 imaj + 414 VM-yığını) · sıcak: 57× yığın-sınır (0x1072bcff), 27× cmp ebp,edx;ja (0x105d393a→0x1076d2d4→0x106d677f push esi;ret), 6× fetch (0x106d644d: movzx eax,[edi]; xor al,bl — EDI imleç = doğal iş-listesi sözleşmesi)",
   "fn2_eax_edi_iz": "39.294 insn · 9.565 tekil EIP · 1.378 yazma (12 imaj + 1.366 VM-yığını) · sıcak: 370× anahtar-çizelgesi (0x10b77b24-0x10758678 zinciri — iş-listesi baytları akış olarak tüketildi)"
  },
  "isim_tablosu_duzeltmesi": "'isim-tablosu yürüyüşü' DÜZELTİLDİ: iki senaryoda da isim-oku 0 — 0x1055xxxx'teki EIP'ler isim VERİSİ değil o sayfalara dağılmış HANDLER CHUNK'ları; yürüyüş = VM program yürütmesi; fn2 API çağırmaz (IAT erişimi 0)"
 },
 "gorev2_cozucu_tablosu": {
  "mimari": "ÜÇLÜ-ÇÖZÜCÜ = İMPORT ÜÇLÜSÜ {LoadLibraryA, GetModuleHandleA, GetProcAddress} — her dosyada her API için bir tembel-isim çözücüsü; KDF çekirdeği (rol/add/xor + dosya-bazlı SEED) altısında ortak",
  "cozuculer": {
   "MOB-LLA_fn1":  {"giris": "0x106c4817", "seed": "0x106c4840", "arg": "EAX (mov edi,eax)", "cerceve": "0x104", "xor": "[edi+esi]", "donus": "0x1073a1d6 jb→SEED", "cikis": "push buffer; mov eax,[0x105cd08c]=LLA; 0x1078756a call eax"},
   "MOB-GMHA":     {"giris": "0x10b7fdf3 (sub esp,0x104 @0x10b7fe0a)", "seed": "0x10b7fe35", "arg": "EAX (mov edi,eax @0x10b7fe1e)", "cerceve": "0x104", "xor": "[edi+esi]", "donus": "0x105d7074 jb→SEED", "cikis": "push buffer; mov eax,[0x105cd090]=GMHA"},
   "MOB-GPA":      {"giris": "0x107180bc (VM-thunk: mov ebx,[ebp+0xc]; ebp yeniden kullanılır)", "seed": "0x107180d9", "arg": "YIĞIN: [ebp+8]=handle→edi, [ebp+0xc]=şifreli-isim→ebx", "cerceve": "0x114", "xor": "[ebx+esi]", "donus": "0x10b6e560 jb→SEED", "cikis": "lea eax,[ebp-0x114]; push eax; push edi; mov eax,[0x105cd094]=GPA; call eax"},
   "SING-LLA":     {"giris": "0x10b45994 (temiz 55 8B EC)", "seed": "0x10b459c4", "arg": "EAX (mov edi,eax @0x10b459af)", "cerceve": "0x104", "xor": "[edi+esi]", "donus": "0x10b7bba4 jb→SEED", "cikis": "push buffer; mov eax,[0x105050b8]=LLA; 0x10bd103f call eax"},
   "SING-GMHA":    {"giris": "0x10b920ba (leave; sub esp,0x104)", "seed": "0x10b920ea", "arg": "EAX (mov edi,eax @0x10b920d1)", "cerceve": "0x104", "xor": "[edi+esi]", "donus": "0x10775bf7 jb→SEED", "cikis": "push buffer; mov eax,[0x105050bc]=GMHA"},
   "SING-GPA":     {"giris": "0x1058ed5a (VM-thunk: mov ebx,[ebp+0xc]; isim-bölgesinde!)", "seed": "0x1058ed7e", "arg": "YIĞIN: [ebp+8]=handle, [ebp+0xc]=şifreli-isim", "cerceve": "0x114", "xor": "[ebx+esi]", "donus": "0x10b6f0e7 jb→SEED", "cikis": "lea eax,[ebp-0x114]; push eax; push edi; mov eax,[0x105050c0]=GPA; call eax"}
  },
  "aile_kaniti": "ikiz eşleşme MOB↔SING: fn1↔SING-2 (LLA), MOB-3↔SING-3 (GMHA), MOB-2↔SING-1 (GPA); SEED MOB=0x37a93a62 SING=0x343c3dc2; üç prologue stili: gizli (55 [junk] 8b ec), temiz (55 8b ec), leave-uzantılı; GPA ailesi prologue'suz thunk",
  "duzeltme": "V404'ün '0x10b7fe35 birebir çözücü kopyası' DÜZELTİLDİ: GMHA çözücüsü (kardeş, kopya değil) — aynı KDF çekirdeği ≠ aynı işlev; API-çıkış hedefi zincirin sonuna dek izlenmeden 'kopya' denmez"
 },
 "gorev3_orijinal_dosya": {
  "denemeler": {
   "elitepvpers_5149223_5248669": "CF 'Verify You're Human' — içerik yok (WebFetch + arama-önbelleği + amp.html)",
   "unknowncheats_id40993": "'Checking your browser' JS-kontrolü (printthread dahil)",
   "metin2hub_3096": "CF Ray-ID duvarı",
   "4metin_ro_t804": "anti-DDoS 'Verificăm că ești om'; arama-önbelleğinden MOB komut yüzeyi: /wallhack /hack F6 — multihack, auto potting, skill bot, /attacksel attacksel_off",
   "wayback": "SING konusu anlık görüntülenmiş AMA içeriksiz (CF çekimde de aktif); 4metin+UC arşivlenmemiş",
   "github paste-co_de": "mobware/singularity kaynak kodu YOK; paste-co.de CF-kapılı"
  },
  "yeni_yollar": {
   "singu_space": "SING yapımcı markası AKTİF ('Singularity — Premium Gaming Tools', Metin2→Deadlock; Advanced DLL Loader, External Python Loader, STMod, HX Bot, WBot sızıntıları) — Discord-oturum kapılı",
   "lalaker1_baglantisi": "SING konusu lalaker1.app.v3 konusundan bağlantılı (lalaker1 = kapalı-kodlu Metin2 hile platformu) — aile-paylaşımlı mimarinin ekosistem bağlamı"
  },
  "hukum": "otomatik temin bu kumboxtan olanaksız; en verimli insan-oturumu yolu: singu.space (Discord) + elitepvpers kayıtı; Δk tam bayt-atfı orijinal kopyaya bağlı (dürüst sınır değişmedi)"
 },
 "gorev4_fn1_supurme": {
  "sonuc": "521/521 TAM EŞLEŞME (%100): her envanter adresi canlı fn1 çağrısıyla statik ismi üretti (LoadLibraryA arg0 = statik isim + NUL); 0 önek/0 farklı/0 boş",
  "nul_sonlandirma": "döngü İLK NUL'dA DURUR: xor al,[edi+esi] → ZF → je 0x1073a1dc (çıkış); cmp edx,0x104 yalnız üst sınır; tampon kuyruğu = okunmamış YIĞIN baytları (sıfırlar + [232..259] bayat veri: 0x10b8b814, 0x2f7b2c...), tablo verisi DEĞİL",
  "nul_sifreleme_kaniti": "tablo biçimi: her yuva = enc(isim)+enc(NUL); enc[slot+uz-1]==ks(uz-1) 521/521 (uz=NUL dahil)",
  "istatistik": "insn/senaryo min 128 ort 278 maks 828; bitiş 521/521 minihost-dönüş (push_ret — null-gezinti YOK; v404b'de 9.010-11.355 insn idi); isim-oku 2-40/senaryo (kendi isim+NUL okumaları); EIP çeşit 53",
  "kontrol_eax0": "kaynak null-sayfa=TEB → ilk bayt 0xd6 = ks(0)⊕TEB[0]=0x62⊕0xb4 ✓ — KDF formülü + TEB eşlemesi canlı doğrulandı",
  "gurultu_yuvalari": "'KkW65','Y1I.','BYi9' gürültü kayıtları da aynı SEED'le çözülür (gerçek tablo girdileri) — 'ikinci tablo yok' (Y173) ile tutarlı"
 },
 "duzeltmeler": [
  "V404 '0x10b7fe35 birebir çözücü kopyası' → GMHA çözücüsü (import üçlüsü; kopya değil kardeş)",
  "V404 'fn2 isim-tablosu yürüyüşü' → isim verisi gezintisi yok (isim-oku 0); yürüyüş = VM handler-chain yürütmesi",
  "V404 'fn1 260-bayt çözüm' modeli → NUL-sonlandırmalı; tablo biçimi enc(isim)+enc(NUL); tampon kuyruğu yığın artığı",
  "V405 iç: TRACEDUMP üreteç-kapsamı hatası (dış _n) — v405b iki kez koşuldu, izler üçüncüde temiz"
 ],
 "emulator_kanallari": {
  "push_ret": "senaryo-bazlı: mini-host sayfa-başı yığına itilir → yapay çağrı TEMİZ döner (null-gezinti yok)",
  "butce_trace": "senaryo-bazlı butce/trace override (fn2 120k, fn1 20k)",
  "TRACEDUMP": "senaryo başına EIP dizisi (≤250k) + tüm yazmalar (≤300k) + 64-talimatta yazmaç örnekleri",
  "FN1DUMP": "senaryo içi isim-API çağrısında 260-bayt arg0 + senaryo adı NAMELOG kaydına eklenir"
 },
 "anlayis_payi": "MOB ~%99,99+ (tembel-isim fazı uçtan uca canlı: çözücü zincirleri + tablo biçimi + 521/521; kalan: çoklu-slot tasarım evreni — orijinal dosya) · SING ~%98,5+ (üçlü-çözücü zincirleri çözüldü; SING fn1-eşdeğeri 0x10b45994 adres+sözleşme düzeyinde; kalan: k_design hedef kanıtı + OK-yol doldurma — host kodu)",
 "v406_onerisi": [
  "GPA/GMHA çözücülerinin canlı süpürmesi (işlev-adı yuvaları GPA ile, modül-adı yuvaları GMHA ile — hangi yuva hangi çözücüye ait?)",
  "SING fn1-eşdeğerinin (0x10b45994) SING envanteriyle canlı çağrısı (yapısal erişilmezlik sınırını senaryo yöntemiyle aşma)",
  "fn2 görev kaydının tüketici avı ([0x106e4c6e..0x106e4c9a] okuyucuları → kaydın anlamı)",
  "orijinal dosya temini (insan oturumu: singu.space + elitepvpers) → Δk tam bayt-atfı"
 ]
}

json.dump(B, open('/home/z/my-project/download/v405_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)
print("yazildi: download/v405_kritik_bulgular.json ·",
      len(json.dumps(B, ensure_ascii=False)), "karakter")
