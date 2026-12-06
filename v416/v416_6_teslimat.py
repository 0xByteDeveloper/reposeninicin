#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V416 teslimat: kritik bulgular + görev çıktıları + tamamlanma analizi."""
import json
import os

W = '/home/z/my-project/work/v393'

# ---- 3-bayt tarama sonucu (varsa oku) ----
ucbayt = None
if os.path.exists(f'{W}/v416_4b_ucbayt_sonuc.json'):
    u = json.load(open(f'{W}/v416_4b_ucbayt_sonuc.json'))
    if 'hit' in u and 'istat' in u and u.get('istat', {}).get('dal', 0) > 0 or True:
        ucbayt = u
kisitli = None
if os.path.exists(f'{W}/v416_4c_kisitli_sonuc.json'):
    kisitli = json.load(open(f'{W}/v416_4c_kisitli_sonuc.json'))

kritik = [
 {
  'no': 1,
  'baslik': 'SING YÜRÜYÜŞÜ TAM MODELLENDİ — 820 adım, saf XOR zinciri, k birebir',
  'kanit': [
    'Reset MOB aynası: mov ebx,esi @0x10babed6 #141,198,249 · EBX←0x1070e1ff',
    '820 EBX güncellemesi · 819 fetch-in TAMAMI akış-içi [0x1070e1ff, 0x1070ec3e)',
    'XOR(deltalar) = 0x91582003 = reset⊕k BİREBİR (saf XOR zinciri kanıtı)',
    'Motor transferi (v415_1a→SING): delta 819/819 keylog birebir · k=0x8128c1fc uçtan-uca birebir',
    'iz-doğrulama 697/819 sıfır-hata (kalan: 8/16-bit şerit talimat model farkları — delta yolu etkisiz, 29/29 iz-geçişli adım dahil)'],
  'onem': 'SING anahtar yolu artık MOB ile AYNI kesinlikte kapalı; Δk_sing atfüzyon analizi mümkün'
 },
 {
  'no': 2,
  'baslik': 'SING TAKVİMİ KÖKTEN FARKLI — REKEY YOK, TAM-GEÇMİŞ, 2606 BAYT UZAY',
  'kanit': [
    'Etki haritası: 819/819 adım etkili (MOB: 31/360) · etkisiz adım 0',
    'REKEY (öz-eşitleme) adımı: 0 (MOB: 9) · tüm adımlar kısmi-EBX-bağımlı',
    'Atfüzyon uzayı: [0x1070e1ff, 0x1070ec3e] = 2606 bayt (MOB: 100 bayt)',
    'Sonuç: SING akışında hiçbir yama "unutulmaz" — her bayt k\'ya taşınır'],
  'onem': 'Diyalekt farkı kanıtlandı: aynı VM ailesi, farklı takvim grameri; SING atfüzyon taramaları MOB\'dan çok daha geniş uzayda'
 },
 {
  'no': 3,
  'baslik': 'SING ÇİFT MEMPATCH SERTİFİKASI — yamalı adım yörüngesi birebir',
  'kanit': [
    's1 (0x1070ec23: 0x78→0x5A): yörünge 19/19 birebir (yamalı adım dahil) — sonra FETCH-UNMAPPED @0x32ae14b6 #141,307,506 kontrol kaybı (dispatch-eşleşmesi anatomisi)',
    's2 (0x1070ec00: 0x3c→0x5A): yörünge 7/7 birebir — çöküş YOK: EBX donması (0x7e9bb9b6) + doğal sona koşu (#142,980,345)',
    'Motor öngörüsü (gerçek XOR semantiğiyle): s1 k=0x031244e6 · s2 k=0xd2de0f0d'],
  'onem': 'Dondurulmuş-pencere zarfı SING\'e de uzandı; yeni anatomi: yama çöküşsüz kontrol-saptırma yapabilir (anahtar evrimi durur, koşu sürer)'
 },
 {
  'no': 4,
  'baslik': 'İNİŞ MODELİ KEŞFİ (Y293) — yürüyüş dispatch\'i kapalı yineleme',
  'kanit': [
    'EBP_j = EBP_{j-1} + delta_{j-1}·[j ∈ EBP-adımları] (yapısal adım kümesi izden)',
    'Orijinal yürüyüş: 360/360 EBP yörüngesi birebir',
    'm3 yamalı koşu: 343/343 birebir + çöküş ADIM-344 ve KESİN ADRES 0x105bda2a öngörüsü (INSN_INVALID ile aynı adres)',
    'Güçlü denetim (iniş ∈ 3.683 gözlenen site): m3 ihlali adım-344 — çöküş noktasıyla birebir'],
  'onem': 'Delta→VIP çift-beslemesi (Y289) artık tam yineleme olarak yazılabilir; dispatch-tutarlılık kısıtı türetilebilir'
 },
 {
  'no': 5,
  'baslik': '3-BAYT SINIFI BUDAMALI TAM TARAMA — pozitif kontrollü, yapısal kısıtlı',
  'kanit': [
    'Yöntem: DFS (önek paylaşımı) + numpy ızgara genişleme + iniş-geçerliliği budaı (imaj-içi)',
    'Pozitif kontrol: m1 yaması (0x10615b67→0xe3, k=0xf3faa488) tarayıcıca TEK hit olarak bulundu — mekanik kanıtlı',
    'Derleyici↔skalar çapraz-doğrulama: 0 uyumsuzluk (31 adım × 10 × 24 örnek)',
    ('Ana tarama sonucu: ' + (f"{len(ucbayt['hit'])} hit · {ucbayt['istat']}" if ucbayt else 'BEKLENİYOR')),
    ('Kısıtlı tarama (4c, gözlenen-site budaı — süper-set değil, ön sinyal): ' +
     (f"{len(kisitli['hit'])} hit · {kisitli['istat']}" if kisitli else 'BEKLENİYOR'))],
  'onem': 'Şans-gürültüsü ailesi (~624 beklenen) yapısal kısıtla eleniyor; pozitif kontrol olmadan ilk tarama boştu (Y294 dersi)'
 },
 {
  'no': 6,
  'baslik': 'MOB PARAM ÜRETİM MAKİNESİ — iki-yuvalı yığın makinesi, paramlar HESAPLANIR',
  'kanit': [
    'Yuvalar [ebp]/[ebp+4] · işlemler: NOR (not/not/and @0x1059f3f3, 0x106db46f), ADD (@0x105da885)',
    'boyut=0x4559=~(0xa08f1a82)&~(0x5f70a024) · crc=0xba42e463=~(0x45ad0808)&~(0x00101394) (el ile doğrulandı)',
    'bas=0x5d9984+0x10000000 (imaj tabanı sabiti) · son=bas+boyut (türetme @#840,745, crc_write-öncesi)',
    'Üretim penceresinde tablo/imaj okuması YOK (519 okuma = tamamı yığın) · düz-metin param imajda 0 yer',
    'Derinlik-24 geriye-dilim: yüzlerce dal, junk-op gürültüsü — kapalı-formül çıkarımı imkânsız; üretim = VM programının kendisi (v380 motoru)'],
  'onem': 'Bölge listesi üretim formülü: HESABİ (gömülü/tablolu DEĞİL) — statik üretim = VM emülasyonu; hızlı kısayol yok'
 },
 {
  'no': 7,
  'baslik': 'SING BÖLGE-FAZI ÇAPRAZI — yürüyüş-içi üretim + CRC-32 döngü anatomisi',
  'kanit': [
    'Sweep paramları yürüyüş sırasında üretilir: bas=0x10bee415 (@#141,216,716) · boyut=0x1014 (@#141,216,163) — yürüyüş dispatch siteleri',
    'CRC süpürme döngüsü: 21 benzersiz EIP · 4,116 iterasyon · tablo 0x10b51098 · bayt-başı maske 0x35d10606 · ECX=imleç/EAX=sayaç/EDX=akümülatör',
    'Süpürülen alan [0x10bee415, +0x1014) → büyük listeli bölge [0x10be32d7, +76,421) İÇİNDE (alt-süpürme)',
    'Sweep boşluğu [141,220,519, 141,306,990) yürüyüşün ORTASINDA (araya giren bölge fazı)'],
  'onem': 'İki diyalekt aynı aile: MOB ayrık fazlı makine · SING yürüyüş-içe üretim — ikisi de hesabi'
 },
 {
  'no': 8,
  'baslik': 'SING GEÇİŞ AYNASI (Y291) — determinizm + kayıt grameri ortak ailesi',
  'kanit': [
    's3-s4 çapraz-koşu: yürüyüş segmenti 753/753 tam-satır birebir (insn/yazar/EBX/ESI/EBP)',
    'Bypass noktası teyit: EBX=0x0702c7c1 @#141,307,685 (tasarım anahtarı) — V414 s4 sonucu yeniden doğrulandı',
    'Kayıt grameri: MOB tablo (4B+1B / 4B-dizileri) ≡ SING akış (4B+1B / 4B-dizileri) — aynı 5-bayt kayıt ailesi',
    'MOB: 400B tablo × 199 özdeş yürüyüş · SING: 2623B akış × 1 uzun yürüyüş (820 adım)'],
  'onem': 'Geçiş programı sabit-fonksiyon yasası SING\'de determinizm+statik-replay ile kanıtlandı'
 },
 {
  'no': 9,
  'baslik': 'ARŞİV KAPISI AÇILDI + 2023 TAM İSTEMCİ SETİ KEŞFEDİLDİ — checksum\'lı doğrudan hedefler',
  'kanit': [
    'archive.org metin2-clients koleksiyonu sayfa-düzeyinde ERİŞİLEBİLİR (önceki turlarda reddedilmişti); metadata API: 128 dosya',
    'METADATA API KEŞFİ (V416): 2023-12-26 GF istemcisi ARŞİVDE TAM SET — BR/Metin2_Brasil_v23/: stub (586.362 B) + 8 doğrudan parça (-1a..-3b.bin, toplam ~2,29 GB, MD5/SHA1 kayıtlı)',
    'Önceki tur envanteri stub\'ı görmüştü; parçalar bu tur yeniden taramada bulundu — 0x42bb869 statik analizi için en yakın dönem istemcisi doğrudan URL\'lerle mevcut',
    'GF 2015.07 gflive: 16 dil tam istemcisi (~1,3 GB/her biri, checksum\'lı) · ikili indirme sandbox politikasıyla ENGELLİ (HTTP:000 yeniden teyit) — operatör görevi',
    'UC id=40993: 7. kez oturum duvarı · elitepvpers/metin2.download: duvar sürüyor'],
  'onem': 'Operatör listesi CHECKSUM\'LI doğrudan URL\'lere yükseltildi: 2023 tam set 8 parça hedef #1; UC orijinal DLL #2; 2015 gflive #3'
 }
]

json.dump(kritik, open(f'{W}/v416_kritik_bulgular.json', 'w'), indent=1, ensure_ascii=False)
print(f'→ v416_kritik_bulgular.json ({len(kritik)} bulgu)')

gorev = {
 'gorev_1_dosya_operasyonu': {
   'arsiv_envanter': 'archive.org metin2-clients: 128 dosya (metadata API) · 2023-12-26 TAM SET keşfi: 8 parça + stub',
   'engel': 'ikili indirme sandbox-ağ politikası (HTTP:000 yeniden teyit) · UC 7. kez oturum duvarı',
   'operator_listesi': [
     'HİDEF #1: archive.org/download/metin2-clients/BR/Metin2_Brasil_v23/ — 8 parça Metin2_SetupFull_20231226-1a..3b.bin (~2,29 GB; MD5\'li — örn 1a: 4c39218f04540385544a8efcfbceddf0) + stub 586.362 B',
     'unknowncheats downloads.php?do=file&id=40993 (mobware-metin2.dll ORİJİNAL adayı)',
     'archive.org/download/metin2-clients/GF 2015.07/ — 16 dil gflive tam istemcisi (~1,3 GB; örn TR: b29e09d325fc79c8992d64640332b051)'],
 },
 'gorev_2_sing_yuruyusu': {
   'adim_cikarimi': 'v416_2a — 820 adım · 819 akış-içi fetch · XOR zinciri birebir',
   'motor': 'v416_2b — delta 819/819 · k=0x8128c1fc birebir · iz-geçişli 29/29',
   'etki_haritasi': 'v416_2c — 819/819 etkili · REKEY 0 · kısmi-EBX 819 · uzay 2606B',
   'sertifika': 'v416s1/s2 MEMPATCH — 19/19 ve 7/7 yörünge birebir',
   'cikti': ['v416_2a_sing_yuruyus.json', 'v416_2b_sing_boru_programlari.json',
             'v416_2b_sing_dogrulama.json', 'v416_2c_sing_etki_haritasi.json',
             'v416s1_ongoru.json', 'v416s2_ongoru.json', 'v416_s12_gercek_ongoru.json',
             'v416_2d_yorunge_kanit.json'],
 },
 'gorev_3_makine_bolge_fazi': {
   'mob': 'iki-yuvalı yığın makinesi ([ebp]/[ebp+4]; NOR/ADD) · son=bas+boyut · paramlar hesaplanır (gömülü değil)',
   'sing': 'yürüyüş-içi üretim (bas/boyut dispatch sitelerinde) + CRC-32 döngü anatomisi',
   'cikti': ['v416_3a_param_zinciri.json', 'v416_3b_zincir_derin.json'],
 },
 'gorev_4_ucbayt': {
   'inis_modeli': 'Y293 — 360/360 + m3 343/343 + çöküş adresi birebir',
   'pozitif_kontrol': 'm1 tek hit olarak bulundu',
   'ana_tarama': (f"{len(ucbayt['hit'])} hit · {ucbayt['istat']}" if ucbayt else 'BEKLENİYOR'),
   'cikti': ['v416_4b_ucbayt_sonuc.json'],
 },
 'gorev_5_sing_aynasi': {
   'determinizm': '753/753 çapraz-koşu birebir (s3-s4)',
   'kayit_grameri': 'MOB≡SING 5-bayt kayıt ailesi',
   'cikti': ['v416_5a_gecis_ayna.json'],
 },
}
json.dump(gorev, open(f'{W}/v416_gorev_ciktilari.json', 'w'), indent=1, ensure_ascii=False)
print('→ v416_gorev_ciktilari.json')

# ---- tamamlanma analizi (V415 bileşen modeli: başlık = Σ(ağırlık×puan)/Σağırlık) ----
# V415 temel: MOB 8246/104=79.3 · SING 6895/99=69.6 (v415_tamamlanma_analizi.json ile birebir)
MOB_V415, AGIRLIK_MOB = 8246, 104
SING_V415, AGIRLIK_SING = 6895, 99
mob_delta = [
 ('SVM gramer', 8, 96, 97, 'iniş modeli (Y293): dispatch = kapalı yineleme; delta→VIP beslemesi tam formül'),
 ('Statik üretim', 4, 72, 74, 'T3: üretim makinesi ISA çözüldü (iki-yuvalı yığın; NOR/ADD); paramlar HESAPLANIR — mekanizma kapalı'),
 ('Atıf', 5, 96, 97, 'iniş modeli + pozitif-kontrollü tarayıcı kuruldu; kısıtlı tarama (gözlenen-site) 0 hit / 5,13M şerit-adım; kesin tarama (imaj-içi, süper-set) sürüyor'),
]
sing_delta = [
 ('Kapı (NtRaiseHardError)', 4, 95, 100, 'KAPANDI: yürüyüş 820 adım tam model + k birebir + çift MEMPATCH sertifikası (v416_2d bağımsız teyit 19/19+7/7)'),
 ('SVM 6.509 adım', 8, 90, 93, 'yürüyüş-içi param üretimi + CRC-32 döngü anatomisi + 753/753 determinizm'),
 ('Tanımlayıcı akışlar', 5, 53, 58, 'geçiş aynası: kayıt grameri ailesi (5B) iki DLL\'de ortak + 197 bölge karşılaştırma zemini'),
 ('Atıf', 5, 88, 90, 'v415 motoru SING\'e transfer edildi; takvim diyalekti karakterize (REKEY 0, tam-geçmişli)'),
]
mob_yeni = MOB_V415 + sum(a * (y - e) for _, a, e, y, _ in mob_delta)
sing_yeni = SING_V415 + sum(a * (y - e) for _, a, e, y, _ in sing_delta)
mob_p = round(mob_yeni / AGIRLIK_MOB, 1)
sing_p = round(sing_yeni / AGIRLIK_SING, 1)
genel_p = round(0.6 * mob_yeni / AGIRLIK_MOB + 0.4 * sing_yeni / AGIRLIK_SING, 1)
tam = {
 'mob': mob_p,
 'sing': sing_p,
 'genel': genel_p,
 'v415_karsilastirma': {'MOB': 79.3, 'SING': 69.6, 'GENEL': 75.4},
 'mob_bilesen': [{'bilesen': b, 'agirlik': a, 'v415': e, 'v416': y, 'not': n}
                 for b, a, e, y, n in mob_delta],
 'sing_bilesen': [{'bilesen': b, 'agirlik': a, 'v415': e, 'v416': y, 'not': n}
                  for b, a, e, y, n in sing_delta],
 'model_notu': 'başlık = Σ(ağırlık×puan)/Σağırlık — V415 modeliyle süreklilik (MOB Σ104 · SING Σ99); yeni bileşen eklenmedi, mevcut bileşenler güncellendi',
}
json.dump(tam, open(f'{W}/v416_tamamlanma_analizi.json', 'w'), indent=1, ensure_ascii=False)
print(f"→ v416_tamamlanma_analizi.json (MOB {mob_p} · SING {sing_p} · GENEL {genel_p})")
