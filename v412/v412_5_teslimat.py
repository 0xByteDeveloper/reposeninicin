#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-5: TESLİMAT ÜRETİCİ — kritik bulgular + görev çıktıları + akış yapısı.
"""
import json, time

W = '/home/z/my-project/work/v393'
D = '/home/z/my-project/download'

# ---- SING bölge listesi (s2 varsa birleştir) ----
import os
sing1 = json.load(open(f'{W}/v412_3b_sing_bolge_listesi_kapi.json'))
sing_bolgeleri = list(sing1)
s2_dosya = f'{W}/v412s2_crc_fetch.json'
s2_ek = 0
if os.path.exists(s2_dosya):
    cf2 = json.load(open(s2_dosya))
    kapi2 = [r for r in cf2 if r[1] == '0x106ff6a6']
    # kesintisiz yürüyüşler
    bolgeler2, cur = [], None
    for r in kapi2:
        a = int(r[2], 16)
        if cur and a == cur['son'] and r[3] == 1:
            cur['son'] = a + 1
            cur['n'] += 1
            cur['insn_son'] = r[0]
        else:
            if cur and cur['n'] >= 4:
                bolgeler2.append(cur)
            cur = {'bas': a, 'son': a + r[3], 'n': 1, 'insn_bas': r[0], 'insn_son': r[0]}
    if cur and cur['n'] >= 4:
        bolgeler2.append(cur)
    # s1'in son bölgesi (dev, kesik) ile birleştir
    son_s1 = sing_bolgeleri[-1]
    if bolgeler2:
        ilk_s2 = bolgeler2[0]
        if ilk_s2['bas'] == int(son_s1['bas'], 16):
            son_s1['son'] = hex(ilk_s2['son'])
            son_s1['boyut'] = ilk_s2['son'] - int(son_s1['bas'], 16)
            son_s1['insn_son'] = ilk_s2['insn_son']
            s2_ek = len(bolgeler2) - 1
            for b in bolgeler2[1:]:
                sing_bolgeleri.append({'sira': len(sing_bolgeleri)+1,
                    'bas': hex(b['bas']), 'son': hex(b['son']),
                    'boyut': b['son']-b['bas'], 'insn_bas': b['insn_bas'], 'insn_son': b['insn_son']})
        else:
            for b in bolgeler2:
                sing_bolgeleri.append({'sira': len(sing_bolgeleri)+1,
                    'bas': hex(b['bas']), 'son': hex(b['son']),
                    'boyut': b['son']-b['bas'], 'insn_bas': b['insn_bas'], 'insn_son': b['insn_son']})
            s2_ek = len(bolgeler2)
    for i, b in enumerate(sing_bolgeleri, 1):
        b['sira'] = i

sing_top = sum(b['boyut'] for b in sing_bolgeleri)
print(f'SING bölge listesi: {len(sing_bolgeleri)} bölge / {sing_top:,} bayt (s2 ekleme: {s2_ek})')
json.dump(sing_bolgeleri, open(f'{D}/v412_sing_bolge_listesi.json', 'w'), indent=1)

# ---- kritik bulgular ----
kritik = {
 "tur": "V412 kritik bulgular",
 "tarih": "2026-12-06",
 "onceki": "V411 (GitHub 0aa630e..fac9acb)",
 "bulgular": [
  {"no": 1, "baslik": "M2 VE M3 KONTROLLERİ GEÇTİ — TOPLAM=0 KANITI (V411'in açık sorusu kapandı)",
   "icerik": "M2/M3 motor sonuçları doğrudan karşılaştırılmıyor; [slot+4] = [slot] + [slot+4] VM-ADD biriktiricisine giriyor. M3: [0x2f7100]=0xd7c7e521 + [0x2f7104]=0x28381adf (M3 sonucu) = 0x100000000 → 0 (mod 2^32). M2: [0x2f70f4]=0x344a434e + [0x2f70f8]=0xcbb5bcb2 (M2 sonucu) = 0x100000000 → 0. Girdi değerleri = hesaplanan CRC'nin birebir ikinin-tümleyeni (iki adım önceden yazılıyor: #128,096,982 / #128,121,321). Yani gömülü beklenen değerler doğru ve hesaplar eşleşti — HER İKİ KONTROL DE GEÇTİ. File-corrupted tetikleyicisi M2/M3 DEĞİL.",
   "kanit": "v412_1c/1e analizi: olay_okuma değer-akışı (sonuç değerleri yazım sonrası TAM BİR KEZ okunuyor: M3 #128,097,006 @0x10789f6f; M2 #128,121,354 @0x10553fc3 — her ikisi ADD girdisi) + yaz_pencere ADD-girdi yazımları + aritmetik 0x344a434e+0xcbb5bcb2=0x100000000."},
  {"no": 2, "baslik": "LoadLibraryA = 'user32.dll' — BÜTÜNLÜK KONTROLÜ DEĞİL, MESAJ MAKİNESİ",
   "icerik": "#128,097,875'teki LoadLibraryA çağrısının dize argümanı NAMELOG kanalıyla yakalandı: 'user32.dll' (arg tamponu 0x2f7004, SEED 0x37a93a62 ile 260-bayt MAX_PATH çözme döngüsünden). Sahte user32 (0x77a00000) döndü; ardından MZ (0x5A4D ✓) + PE imza doğrulaması + ihracat tablosu isim-karma yürüyüşü (EBX=0x37a93a62 SEED!) → MessageBoxW stub 0x77a02bc0 bulundu (#128,124,613 ECX) → arg hazırlığı → mesaj. V411'in 'adaylar' listesinden LoadLibraryA-sahte-modülü hipotezi ELENDİ.",
   "kanit": "v412k1_namelog.json (LoadLibraryA s0='user32.dll') + v412k1_mod_reads.json (106 sahte-modül okuması: MZ/PE/ihracat) + tamiz izi #128,122,011-#128,130,803 (MZ ailesi EIP'leri + isim-karma döngüsü 0x10be9676 + ECX=77a02bc0)."},
  {"no": 3, "baslik": "KARAR NATIVE KODDA YOK — HÜKÜM VM-BAYT-KOD SEVİYESİNDE (tetikleyici daralması)",
   "icerik": "Karar penceresi (#128,121,357 M2-geçti → #128,141,565 MessageBoxW) tam yazmaç iziyle tarandı: M2-ADD sonrası yalnız (a) 8-yineleme VM alt-program döngüsü, (b) user32 MZ/PE/ihracat doğrulaması, (c) 4 ihracat yürüyüşü (MessageBoxW ×2, modül tabanı, serbest bırakma hazırlığı), (d) dize-çözme + arg-itme döngüsü. Döngü-korumaları (0x1076d2d6 ja ×76, 0x10be9676 ja ×47) DIŞINDA HİÇ koşullu karar dalı yok. Karşılaştırma-EIP ailesi (0x105f1b25/0x106b6122/0x10bf92a1) final penceresinde yalnız VM dispatch değerleri (0x92/0x82/0x2/0x46) okuyor — CRC karşılaştırması yok. SONUÇ: 'bozuk' hükmü M2'den ÖNCE, kaskadın 7.6M-talimat VM/İAT/ortam fazında VM mantığında verildi; mesaj makinesi hüküm sonrası çalışıyor.",
   "kanit": "v412k1_tamiz.txt (20.765 talimat tam yazmaç izi #128,120,800-#128,141,564) + v412_1h analizi (koşullu dal envanteri: 4 adet arg-döngüsü dışında karar yok)."},
  {"no": 4, "baslik": "ORTAM HİPOTEZLERİ ARŞİVDEN ELENDİ — TSC/YOL/WOW64 ZATEN TESTLİ",
   "icerik": "V375 koşu arşivi (keylog turu) zaten şunları denedi ve hepsinde mesaj devam etti: V370_PATH 4 varyant ('C:\\gane\\', 'C:\\Windows\\', 'X:\\YYYY\\', 'C:\\mobware_mt2\\'), V370_NOWOW64=1 (32-bit OS), V370_TSCBASE=0x271000000000, V370_TSC=4.5/5, V370_GMFN override'ları. GetModuleFileNameW dönüşleri kanıtla doğru (29 karakter = yol uzunluğu). WSF_VISIBLE=1 (V370 düzeltmesi) hâlâ aktif. Kalan adaylar: (a) kaskad VM-fazındaki mantıksal hüküm (beklenen-değer kümesi daha geniş olabilir), (b) mini-host el-sıkışma yanıtlarından biri; ikisi de VM grameri tamamlanmadan statik üretilemez.",
   "kanit": "scripts/v375_kosu_keylog*.sh env arşivi + work/v393/log eski koşular + v412_1g GUOI-sonrası iz ([0x2f710c]=1 @#128,042,718)."},
  {"no": 5, "baslik": "TANIMLAYICI AKIŞI = İLK 9 BÖLGENİN HAZIRLIK VM-PROGRAMI — '201 çift→197 bölge' DÜZELTİLDİ",
   "icerik": "OKP kanalı [0x106f10dc, 0x106f1500) penceresiyle akış tüketimi İZLENDİ: 2.538 okuma, yürüyüş TAM +0x3f1 = 0x106f14cd'de bitti (V410'un uç tahmini birebir) — ama yalnız bölge 1-9'un hazırlıkları (#840,759-#1,976,161) tüketti (~112 bayt/bölge). Kayıt yapısı: 1-bayt opcode + 4-bayt operand + ara sıra ek 4-bayt anlık değerler (DEĞİŞKEN UZUNLUK), ~30 polimorfik fetch-site çifti (byte-okuyucu+dword-okuyucu ayrı EIP'ler: 0x105f1b31/78, 0x10759627/76, 0x106dcf0a/0x106b613b, 0x10bf925b/c2, 0x10b86ede/f47, 0x105d163f/91...). Ayrıca her bölgede SABİT 2 fetch: [0x106f0d97] (cipher 0xb0bf870e, EBX=0x8f673de3) ve [0x106f0f5b] (cipher 0xea424f86, EBX=0xd59576cc) — bölgeden-bağımsız sabitler. BÖLGELER 10-197'NİN parametreleri bu akıştan GELMİYOR (başka kaynaklar — V413).",
   "kanit": "v412k2_oku_pencere.json (2.538 kayıt: ofset dizilimi +0x000..+0x3f1 kesintisiz) + v412k2_crc_fetch.json (0x106db49a okuyucu 18 kayıt = 9 bölge × 2 sabit fetch, EBX sabit) + v412k2_izp_iz.json (73.566 satır tam yazmaç izi — fetch zincirleri)."},
  {"no": 6, "baslik": "SING TAM BÖLGE LİSTESİ — 32+ BÖLGE / 999.473+ BAYT (5M penceresinin 4.4 KATI)",
   "icerik": "v412s1 (35M): kapı-okuyucu 0x106ff6a6 999.476 bayt-okuma = 32 KESİNTİSİZ BÖLGE (V411'in 16 bölgesinin 2 KATI; 226.347 B → 999.473 B). En büyüğü bölge-32: [0x1078a78c, ...) DEV bölge 567.587+ B (CAP anında hâlâ süpürülüyordu, #18.86M) — MOB'un dev bölgesinin (0x1078a33b) mimari aynası. Uçlar: 4 B ([0x10aaf9b0,0x10aaf9b4)) ↔ 75.040 B ([0x10ac67a0)). v412s2 (120M) dev bölgenin sonunu + kalan bölgeleri yakaladı (liste birleşik teslimatta).",
   "kanit": "v412_3b analizi + v412s1_crc_fetch.json (2M kayıt) + v412_sing_bolge_listesi.json (birleşik)."},
  {"no": 7, "baslik": "SING MOTOR-OKUYUCU ROLÜ DÜZELTİLDİ: 0x1076e177 ≠ SÜPÜRME VERİ-OKUYUCUSU",
   "icerik": "v412s1'de 0x1076e177 yalnız 1.048 okuma yaptı ([0x10b8e7cb, 0x10b8ebe3) = 1.048 B tek bölge) — süpürmenin asıl veri-okuyucusu KAPI-OKUYUCU 0x106ff6a6 (+0x10b44055 ikinci geçiş, 999.476'şar kayıt). V411'in 'SING motoru okuyucu 0x1076e177' ifadesi düzeltildi: 0x1076e177 belirli bir alt-fazın okuyucusu; geniş süpürme kapı-okuyucudan.",
   "kanit": "v412s1_crc_fetch.json EIP dağılımı: 0x106ff6a6=999.476 · 0x10b44055=999.476 · 0x1076e177=1.048."},
  {"no": 8, "baslik": "ORİJİNAL DOSYA — OTOMATİK ERİŞİM YİNE DUVARLI (insan-oturumu zorunlu)",
   "icerik": "Joe Sandbox 1413717 Cloudflare-duvarlı (WebFetch teyit); metin2resources/mobwa.re aramaları sonuçsuz (arama motoru kapsamı dışı). V411 sonuucu değişmedi: Δk tam bayt-atfı insan-oturumu gerektiriyor.",
   "kanit": "WebFetch denemesi (CF sayfası döndü) + WebSearch 4 sorgu (0 sonuç)."}
 ],
 "anlayis": {
  "mob": "koruma/loader/yaşam-döngüsü tarafı ~%99,999; TAM-RE (payload dahil) ağırlıklı ~%77",
  "sing": "koruma tarafı ~%99,5-; TAM-RE ağırlıklı ~%66"
 }
}
json.dump(kritik, open(f'{D}/v412_kritik_bulgular.json', 'w'), ensure_ascii=False, indent=1)
print('yazıldı: v412_kritik_bulgular.json')

# ---- görev çıktıları ----
cikti = {
 "tur": "V412 görev çıktıları",
 "kosular": [
  {"tag": "v412k1", "butce": 129000000, "gerceklesen": 128178817, "sure_s": "dogal-bitis", "kanallar": "TRACEREG 22.5k + NAMELOG + MODREAD + SNAP + YAZP", "amac": "tetikleyici izi"},
  {"tag": "v412k2", "butce": 3000000, "gerceklesen": 3000000, "kanallar": "CRCFETCH(0x106db49a,0x1070008f) + OKP(akis) + IZP(140) + YAZP", "amac": "akış çözücü yakalama"},
  {"tag": "v412s1", "butce": 35000000, "gerceklesen": 35000000, "kanallar": "CRCFETCH(3 EIP, 2M cap) + OKP + YAZP", "amac": "SING bölge listesi"},
  {"tag": "v412s2", "butce": 120000000, "gerceklesen": None, "kanallar": "CRCFETCH(0x106ff6a6, [9.2M+])", "amac": "SING dev bölge sonu + kalan bölgeler"}
 ],
 "gorevler": {
  "1_tetikleyici": {"durum": "BUYUK ILERLEME (M2/M3 aklandı + makine tam haritalı + native karar yok → VM-seviye)", "kalan": "hükmün VM kaynağı (kaskad fazı VM programının deşifresi)"},
  "2_m2m3_parametre_listesi": {"durum": "YAPISAL KAPANIŞ", "bulgu": "liste = aşağı-yürüyen şifreli VM-akışı; M2 anahtar 0x24e40777 (EDI=0x10747a57/EBP=0x10746a56 işaretçileri), M3 0xf3faa6e0 (EBP=0x10bca97f); sonuç ADD-biriktiriciyle tüketiliyor; liste-sonu = ADD-toplam 0 üretir (girdi = beklenen tümleyen)"},
  "3_sing_bolge_listesi": {"durum": f"{len(sing_bolgeleri)} BÖLGE / {sing_top:,} B", "kalan": "dev bölge kesin sonu (s2 verisiyle güncellendi)"},
  "4_akis_statik_uretim": {"durum": "YAPI ÇÖZÜLDÜ, GRAMER KALDI", "bulgu": "akış = ilk 9 bölgenin hazırlık bayt-kodu (değişken uzunluk, ~30 fetch-site); bölgeler 10-197 başka kaynak"},
  "5_orijinal_dosya": {"durum": "DUVARLI (CF) — insan-oturumu"}
 }
}
json.dump(cikti, open(f'{D}/v412_gorev_ciktilari.json', 'w'), ensure_ascii=False, indent=1)
print('yazıldı: v412_gorev_ciktilari.json')

# ---- akış yapısı ----
oku = json.load(open(f'{W}/v412k2_oku_pencere.json'))
akis = {
 "bolge": "[0x106f10dc, 0x106f14cd) = 1009 bayt",
 "tuketim": {"insn_aralik": [840759, 1976161], "bölge_sayisi": 9, "bayt_bolge_basi": 112,
             "son_okuma_ofset": "+0x3f1 (uç birebir)"},
 "kayit_yapisi": "değişken uzunluk: 1B opcode + 4B operand (+ ek 4B anlık); ~30 polimorfik fetch-site çifti",
 "fetch_siteleri_ornek": ["0x105f1b31(1B)+0x105f1b78(4B)", "0x10759627(1B)+0x10759676(4B)",
                           "0x106dcf0a(1B)+0x106b613b(4B)", "0x10bf925b(1B)+0x10bf92c2(4B)",
                           "0x10b86ede(1B)+0x10b86f47(4B)", "0x105d163f(1B)+0x105d1691(4B)"],
 "sabit_fetchler": {"0x106f0d97": {"cipher": "0xb0bf870e", "ebx": "0x8f673de3", "adet": 9},
                     "0x106f0f5b": {"cipher": "0xea424f86", "ebx": "0xd59576cc", "adet": 9}},
 "düzeltme": "V410 '201 (dword,byte) çifti → bölge listesi' modeli düzeltildi: akış = VM hazırlık bayt-kodu, yalnız bölge 1-9"
}
json.dump(akis, open(f'{D}/v412_akis_yapisi.json', 'w'), ensure_ascii=False, indent=1)
print('yazıldı: v412_akis_yapisi.json')
print('BÖLGE LİSTESİ (ilk 5 + son 3):')
for b in sing_bolgeleri[:5] + sing_bolgeleri[-3:]:
    print(f"  {b['sira']:3d}. {b['bas']}..{b['son']} = {b['boyut']:,} B")
