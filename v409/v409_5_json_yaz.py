#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-5: TESLİMAT JSON'LARI — kritik bulgular + akış haritası + semantik.
Tüm V409 analiz çıktılarını tek yerde özetler (download/ altına)."""
import json
from collections import Counter

D = '/home/z/my-project/download'

# ================= v409_kritik_bulgular.json =================
kritik = {
 'surum': 'V409',
 'tarih': '2026-12-05',
 'kosular': {
   'v409k1': 'MOB OKP=.retard1 tam + IZP 400k-8.5M (24.153 tetik; iz 400k kayıt insn 400k-800k — CRC tablo-okuma EIP hariç tutulmadığından 556k+ CRC-gürültüsü)',
   'v409k2': 'MOB CRC-faz orkestrasyonu: IZP 800k-9M, IZPMAX=900k (48.079 tetik; iz insn 800k-1.7M; tablo-okuyucu 0x10721d7f tespiti)',
   'v409s1': 'SING keşif: OKP=tüm .UzA + IZP 150k-4.9M (20.169 tetik; iz insn 150k-551k)',
   'v409s2': 'SING ana: IZP 150k-11.5M, IZPMAX=1M, 8 toplu-geçit EIP hariç (18.935 tetik; iz insn 150k-1.47M, 503.571 kayıt)',
 },
 'ana_bulgular': {
   'B1_svm_cok_akisli': {
     'ozet': 'MOB SVM fazı TEK akış değil: 22 akış-segmenti (1.369 (bayt,dword) çifti) + tanımlayıcı-akışı [0x106f10dc,0x106f14cd) — 13 farklı alt-program (51/61/50/49/29/22/56/71/94/88/64/184-adımlık), bazıları 2 kez okunuyor (S1a/S1b, S6a/S6b, S12a/S12b; S2==S4 farklı adreste aynı program)',
     'kanit': 'OKP tetik kümeleme + IZP adım rekonstrüksiyonu (v409_svm_tam_program.json: 1.103 adım)',
   },
   'B2_v408_102_adim_duzeltmesi': {
     'ozet': "V408'in '102 adımlık SVM programı' aslında S1 akışının (0x106ea6aa, 51 adım) İKİ geçişi (S1a #406k + S1b #421k); adım 50==101 tekrarının açıklaması budur",
     'kanit': 'S1a/S1b adım tabloları birebir (51 adım, aynı slot dağılımı); v408k2 iz penceresi her iki geçişi de içeriyordu',
   },
   'B3_svm_kalici_cekirdek': {
     'ozet': 'SVM bootstrap yükleyici değil KALICI ÇEKİRDEK YORUMLAYICI: aynı polimorfik zincir düğümleri (0x1074b147, 0x10b69a8a, 0x105f1b25...) erken fazda (400k-556k) VE geç fazda (#10.8M-112.9M) çerçeveyi okuyor; [0x2f7b58] geç fazda 10.163 kez okunuyor',
     'kanit': 'v408k2 son_okuma EIP analizi + v409k2 CRC-faz orkestrasyon izi',
   },
   'B4_crc_motoru_tam_cozum': {
     'ozet': 'CRC-32 motoru 3 kod-bloklu polimorfik döngü: 0x10721d6d (movzx esi,byte[eax]) → 0x10721d70 (xor esi,ecx) → 0x10721d73 (and esi,0xff) → 0x10721d7f (mov esi,[esi*4+0x1075d7e0] MASKED tablo) → 0x105813c2 (shr ecx,8) → 0x105813c5 (xor ecx,esi) → 0x105813cb (xor ecx,0x23824eda — maske kaldırma = tablo[0]) → 0x105813d1 (dec edx) → 0x106141d9 (jne). Bölge-1 tablo-okuyucusu 0x105813c2, bölge-2+ 0x10721d7f',
     'kanit': 'v409k2 iz talimat-talimat çözümü; maske=tablo[0]=0x23824eda (V407 S[0]-yasası canlı doğrulama)',
   },
   'B5_tanimlayici_alani_vm_akisi': {
     'ozet': 'CRC bölge listesi [0x106f10dc, 0x106f14cd) ŞİFRELİ tanımlayıcı-akışı da (bayt,dword) VM diliyle işleniyor: bölge geçişlerinde VM tanımlayıcı baytını çözüyor (bayt-ailesi formülü), anahtarı güncelliyor, slot-a değer yazıp CRC motorunu çağırıyor; sonuç [0x2f7b58]',
     'kanit': 'v409k2 #880,012-880,056 talimat dökümü (bayt-çözme zinciri + xor bl,al + mov [esp+eax],edx); tanımlayıcı okuyan EIPler = VM zincir düğümleri (0x105f1b31, 0x10759627...)',
   },
   'B6_vm_crc_sirali': {
     'ozet': 'S13 akışı (88 adım) ile 2.364-B CRC geçidi (#474k-514k) İÇ İÇE DEĞİL — sıralı (20 çift önce, 85 sonra); VM alt-yordam olarak CRC çağırıyor',
     'kanit': 'çift-zamanlaması analizi (v409_1g)',
   },
   'B7_sing_svm_ayni_dil': {
     'ozet': 'SING kendi SVM ailesine sahip: 43 alt-akış / 6.509 adım / 5.684 çift (MOB 1.369). Slot-değer sözlüğü ÖRTÜŞÜYOR: 23 ortak değer (0x200800a/0x3008016 protokol ailesi, 0x1db0/0x1db1, 0x2f7fa4/0x2f7fc4 yığın, 0x46/0x82/0x86/0x13/0x92/0x96 sabitleri) — iki DLL AYNI VM yazılımını çalıştırıyor',
     'kanit': 'v409s2 program rekonstrüksiyonu + sözlük kesişimi; EBP çerçevesi her ikisinde 21 konum',
   },
   'B8_sing_orkestrasyon_farkli': {
     'ozet': 'SING mimarisi farklı: 83.001-okumalı dev bütünlük geçidi (0x106ff6a6 veri + 0x10b44055 tablo 0x10563f3c) VM akışlarıyla DÖNGÜSEL-iç içe (segment #875k-914k ve #1.35M+ geçit SIRASINDA); MOB sıralı (akışlar → süpürme)',
     'kanit': 'v409s2 segment tablosu + v409s1 OKP geçit zamanlaması',
   },
   'B9_vm_dilinde_kosullu_opcode_yok': {
     'ozet': 'Akış kısmında 3.292 koşullu dal: 3.289 döngü-devam (ALINDI), 3 düşüş (döngü çıkışı). 808 dispatch (jmp esi×608/edi×146/ebp×54, 145 benzersiz EIP). Veri-bağımlı KARAR dalı YOK — karar hesaplanan değerlerde (V402 cmp-dışı yasası VM geneline genişledi)',
     'kanit': 'v409_4c geçiş sınıflandırması (156.925 kayıt, talimat-çözümüyle çapraz doğrulamalı)',
   },
   'B10_akislar_statik': {
     'ozet': 'Tüm SVM akış baytları statik dosyada (S1/S4/S15 120/120 bayt birebir) — akışlar .retard1/.UzA içine gömülü; şifreli tanımlayıcı tablosu da statik (0x106f10dc+ rastgele görünümlü dwordlar)',
     'kanit': 'OKP çalışma-anı değerleri vs dosya baytları karşılaştırması',
   },
   'B11_orijinal_dosya': {
     'ozet': 'metin2resources.com thread 762 herkese açık okunuyor (HTTP 200): başlık HACK METIN2 GAMEFORGE SERVERS, yazar RESOURCES HUB, 30 Tem 2025, ÇOK-DİLLİ (EN/IT/ES/AR); dağıtım: maps_points.zip (C:\\mobware_mt2) + mobware-external/mobware-v3-loader.exe (YÖNETİCİ olarak, DLL adı değiştirilmez); İNDİRME kayıt-gizli (Sign In or Register); kullanıcı raporu: yükleyici penceresi Mobware by back (yazar imzası back). YENİ duvarlı kaynaklar: inforge.net 615742 (CF), cheatglobal.com 47913 (CF, 151 sayfa, v3-EOL notu), v2.mobwa.re (CF — yazarın v2 ürün alan adı!), UC dosya id=40993 adı mobware-metin2.dll; özellik seti (inforge başlığından): WaitHack, AutoPickup, Radar, GM Detector, SpeedHack, Auto Login',
   },
 },
 'determinizm': {
   'mob_v408k2_vs_v409k1': '7.597/7.597 kayıt birebir (%100) — örtüşen 406k-424.8k penceresi',
   'sing_v409s1_vs_v409s2': '322.444/322.444 kayıt birebir (%100) — örtüşen 150k-550k penceresi',
   'crc_yazim_32lik': '32/32 insn+CRC değeri birebir (v408k2, v409k1, v409k2 — üç bağımsız koşu)',
 },
 'kod_ortam': 'unicorn 2.1.4 + capstone 5.0.7 yeniden kuruldu (sandbox geri-dönüşümü yine silmiş — V408 Y249 tekrarı); emülatöre V373_IZPMAX kanalı eklendi (iz sınırı yapılandırılabilir)',
 'anlayis': 'MOB ~%99,997+ · SING ~%99,2+ (SVM dili + orkestrasyon + CRC motoru kapandı; kalan: SVM alt-programların iş-semantiği (ne YAPIYORLAR — slot etkilerinin anlamı), bölge-161-sonrası tüketici, orijinal dosya)',
}
json.dump(kritik, open(f'{D}/v409_kritik_bulgular.json', 'w'),
          ensure_ascii=False, indent=1)

# ================= v409_akis_haritasi.json =================
# MOB segment tablosu (1f çıktısından) + SING makro-segmentler (2b çıktısından)
mob_seg = [
 ('S0', '0x105732af-0x105734f8', 69, '#400,012-406,018'),
 ('S1a', '0x106ea6aa-0x106ea829', 51, '#406,061-409,841'),
 ('S2', '0x105a4fa8-0x105a531b', 63, '#409,907-414,979'),
 ('S2b', '0x105a526e-0x105a531e', 29, '#415,041-416,840'),
 ('S3', '0x105af504-0x105af6c7', 64, '#416,914-420,990'),
 ('S1b', '0x106ea6aa-0x106ea829', 51, '#421,053-424,810'),
 ('S4', '0x10b8bfd6-0x10b8c1e2', 63, '#424,876-429,938'),
 ('S4b', '0x10b8c29c-0x10b8c34c', 29, '#430,001-431,786'),
 ('S5', '0x10b533a5-0x10b535b4', 76, '#431,862-437,543'),
 ('S6a', '0x10bd2b8c-0x10bd2d0d', 50, '#437,612-441,376'),
 ('S7', '0x10b87143-0x10b8740e', 94, '#441,441-448,491'),
 ('S8', '0x10608ca7-0x10608dce', 40, '#448,552-451,392'),
 ('S6b', '0x10bd2b8c-0x10bd2d0d', 50, '#451,458-455,222'),
 ('S9', '0x106f7bdc-0x106f7da3', 56, '#455,286-459,614'),
 ('S10', '0x106b0549-0x106b06ca', 50, '#459,676-463,434'),
 ('S11', '0x106de63c-0x106de8b2', 71, '#463,496-469,404'),
 ('S12a', '0x10741188-0x1074130c', 49, '#469,472-473,225'),
 ('S13', '0x10bc3152-0x10bc346b', 88, '#473,294-521,067 (2.364-B CRC geçidi #474k-514k arada)'),
 ('S13b', '0x10bc3525-0x10bc35d5', 29, '#521,131-522,903'),
 ('S14', '0x105d1319-0x105d14d8', 64, '#533,684-537,859'),
 ('S12b', '0x10741188-0x1074130c', 49, '#537,930-541,683'),
 ('S15', '0x106f0ae8-0x106f10db', 184, '#541,750-556,660 (bitiş→CRC bölge-1 0x105d9984 başlar)'),
]
sing_seg = [
 ('M1', '150,021-154,285', 36, 0, 'başlatma (slot-yazım yok)'),
 ('M2', '165,570-184,082', 222, 1, '560-geçit (#154k) ve 1048-geçit (#184k) çevresinde'),
 ('M3', '203,023-451,274', 3172, 249, 'ana akış ailesi (43 alt-akışın çoğu)'),
 ('M4', '497,438-575,179', 1023, 83, '2424-geçit (#451k) + 83K-geçit (#535k) başlangıcıyla iç içe'),
 ('M5', '875,382-914,367', 514, 9, '83K-geçit sırasında (döngüsel-iç içe)'),
 ('M6', '1,351,080-1,468,647', 1542, 29, 'iz sonu — akış fazı sürüyor; 1.47M sonrası tetik yok (faz sonu ya da hariç-tutulan okuyucular)'),
]
akis = {
 'mob_segmentler': [dict(ad=a, bolge=b, cift=c, insn=d) for a, b, c, d in mob_seg],
 'mob_tanimlayici_akisi': dict(bolge='0x106f10dc-0x106f14cd (1.009 B)',
                               okuma=2538, rol='CRC bölge tanımlayıcıları — (bayt,dword) VM diliyle işlenir'),
 'mob_crc_bolgeleri': dict(bolge1='[0x105d9984,0x105ddeae) 17.707 B #556,704-840k',
                           toplam=161, ilkyazim='#840,757', tablo='0x1075d7e0 (maskeli CRC-32, maske 0x23824eda)'),
 'sing_makro_segmentler': [dict(ad=a, insn=b, adim=c, slot_yazim=d, nott=e)
                            for a, b, c, d, e in sing_seg],
 'sing_gecitler': [
   dict(ad='560', veri_eip='0x10ab64a3', tablo_eip='0x10ab64b8', insn='#154,345'),
   dict(ad='1048', veri_eip='0x1076e177', tablo_eip='0x1076e18b', insn='#184,133'),
   dict(ad='2424', veri_eip='0x10764761', tablo_eip='0x1058723f', insn='#451,341'),
   dict(ad='83K', veri_eip='0x106ff6a6', tablo_eip='0x10b44055', tablo='0x10563f3c', insn='#535,950-2.14M+'),
 ],
 'not': 'MOB 22 segmentte 1.369 çift; SING 43 alt-akışta 5.684 çift — aynı (bayt,dword) dili',
}
json.dump(akis, open(f'{D}/v409_akis_haritasi.json', 'w'),
          ensure_ascii=False, indent=1)

# ================= v409_svm_semantigi.json =================
mob_prog = json.load(open('/home/z/my-project/work/v390/v409_svm_tam_program.json'))
sing_prog = json.load(open('/home/z/my-project/work/v391/v409_sing_svm_program.json'))

def slot_tablosu(prog):
    from collections import defaultdict
    sp = defaultdict(list)
    for a in prog['adimlar']:
        for eax, dv in a.get('slot_yaz', []):
            if eax % 4 == 0 and eax < 64:
                sp[eax // 4].append(dv if isinstance(dv, int) else int(dv, 16))
    return {str(k): dict(yazim=len(v), benzersiz=len(set(v)),
                         en_sik=[[f'0x{x:x}', c] for x, c in
                                  Counter(v).most_common(5)])
            for k, v in sorted(sp.items())}

def cerceve(prog):
    from collections import defaultdict
    poz = defaultdict(list)
    for insn, pos, dv in prog['ebp_yaz']:
        poz[pos if isinstance(pos, int) else int(pos, 16)].append(
            (dv if isinstance(dv, int) else int(dv, 16),
             insn if isinstance(insn, int) else int(insn)))
    return {f'0x{p:08x}': dict(yazim=len(v), ornek=[[f'0x{x:x}', f'#{i:,}']
                                                     for x, i in v[:3]])
            for p, v in sorted(poz.items())}

semantik = {
 'vm_dili': {
   'adim': 'bayt → dec=slot×4 (0-15) · dword → GECİŞ (ESI+=sign32(dec), jmp esi) | DEĞER ([ebp]←dec)',
   'anahtar': 'EBX kalıcı; her adımda bayt VE dword ile XOR (izden 3.702 MOB / 18.333 SING güncelleme)',
   'deger_tasima': '[ebp] geri-oku → EDX → [esp+slot×4] (yazmaç-yazmaç izle)',
   'crc_koprü': 'çerçevenin SON halkası [0x2f7b58] ← CRC sonucu; VM tanımlayıcı-akışından bölge (başlangıç,uzunluk) kurar → CRC motoru → sonuç çerçeveye',
   'kontrol_akisi': 'dispatch = jmp esi/edi/ebp (koşulsuz); koşullu opcode YOK — karar değerlerde',
 },
 'mob_slot_rolleri': slot_tablosu(mob_prog),
 'mob_ebp_cercevesi': cerceve(mob_prog),
 'sing_slot_rolleri': slot_tablosu(sing_prog),
 'sing_ebp_cercevesi': cerceve(sing_prog),
 'sozluk_kesisimi': {
   'slot_degerleri_ortak': 23,
   'ornekler': ['0x0','0x1','0x2','0x3','0x6','0x7','0x13','0x16','0x17','0x46','0x57',
                 '0x82','0x86','0x92','0x96','0x1db0','0x1db1','0x10000000','0x200800a',
                 '0x3008016','0x2f7fa4','0x2f7fc4','0xffffffff'],
   'yorum': 'protokol ailesi (0x0X0080XX), yığın adresleri (0x2f7fa4/0x2f7fc4) ve sabitler — AYNI VM yazılımı',
 },
 'ebp_ebb_kapanis': 'MOB çerçevesi 0x2f7b24-0x2f7b58 (21 konum) · SING 0x2f78c4-0x2f78f0 (21 konum) — aynı yapı, farklı yığın derinliği',
}
json.dump(semantik, open(f'{D}/v409_svm_semantigi.json', 'w'),
          ensure_ascii=False, indent=1)

print('→ download/v409_kritik_bulgular.json')
print('→ download/v409_akis_haritasi.json')
print('→ download/v409_svm_semantigi.json')
