#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V413-5b: GÖREV ÇIKTILARI + SING BÖLGE LİSTESİ TESLİMATLARI."""
import json

W = '/home/z/my-project/work/v393'
DL = '/home/z/my-project/download'

# SING kanıtlı bölge listesi (download kopyası)
kanit = json.load(open(f'{W}/v413_3c_sing_bolge_aritilmis.json'))
tekil = kanit['tekil']
liste = sorted(((int(t, 16), v['uzunluk'], v['crc'], v['insn_crc'])
                for t, v in tekil.items()))
sing_teslimat = {
 "tur": "V413 SING tam bölge listesi — CRC-KANITLI FİNAL",
 "yontem": "[0x2f78ec]←CRC@0x10b4988e + [0x2f78ec]←taban@0x10549235 eşleştirme "
           "(s2 yaz_pencere [100k,119.7M] tam + s3 [63.75M,142.75M]) + statik "
           "koşan-CRC uzunluk çözümü (poly 0xEDB88320, init=0, final-NOT, "
           "17 insn/B üst sınırı) + s1 32 bayt-kesin bölge çapraz doğrulaması",
 "sonuc": {
  "bolge_sayisi": len(liste),
  "toplam_bayt": sum(L for _, L, _, _ in liste),
  "runtime_imaj": 7280640,
  "kapsama_yuzde": round(100 * sum(L for _, L, _, _ in liste) / 7280640, 2),
  "mob_ayni_yasa": "MOB da 197 bölge (197 crc_write) — AİLE YASASI: her iki DLL 197 bölgelik süpürme mimarisi",
  "dev_bolge": {"taban": "0x1078a78c", "uzunluk": 3_208_589, "crc": "0x61a8983d"},
  "en_buyuk_10": [{"taban": hex(t), "uzunluk": L, "crc": c, "insn_crc": i}
                   for t, L, c, i in sorted(liste, key=lambda x: -x[1])[:10]]
 },
 "bolgeler": [{"sira": i, "taban": hex(t), "uzunluk": L, "crc": c, "insn_crc": n}
              for i, (t, L, c, n) in enumerate(liste, 1)],
 "v412_duzeltmesi": "'~125 bölge / ~%100' → TAM 197 bölge / %99,90 kanıtlı"
}
json.dump(sing_teslimat, open(f'{DL}/v413_sing_bolge_listesi_final.json', 'w'),
          ensure_ascii=False, indent=1)
print('yazıldı: v413_sing_bolge_listesi_final.json —',
      len(liste), 'bölge,', f"{sing_teslimat['sonuc']['kapsama_yuzde']}% kapsama")

# Görev çıktıları
gorev = {
 "tur": "V413 görev çıktıları",
 "kosular": {
  "v413k1": {"butce": "127.5M→doğal bitiş 128,178,817 (3. birebir)", "kanallar": "KEYLOG[120.5M,127.5M]=161.725 · IMGRING2=2.21M · SAYFAHARITA=1.717 sayfa · TRACEREG 5k@#123.5M · EIPS 2.920 · YAZP 208.563"},
  "v413k2": {"butce": "120,550,000 (birebir durdu)", "kanallar": "IMGRING IMGSZ=1 = 6.072.718 kayıt NPZ · KEYLOG=276.093 · TRACEREG 4k@#3.018M · YAZP 342.809"},
  "v413k3": {"butce": "128,219,149 (doğal)", "cesitleme": "V370_TSC=fast (0.75)", "sonuc": "mesaj AYNI — yol +46.592 sabit ofsetle kaydı"},
  "v413k4": {"butce": "128,3 M", "cesitleme": "V370_TSC=8", "sonuc": "KOŞUYOR"},
  "v413k5": {"butce": "128,3 M", "kanallar": "TRACEREG 120k@#123.3M (tam döngü iterasyonları) + IZP akış-A", "sonuc": "KUYRUKTA"}
 },
 "gorev_1_kaskad_vm": {
  "sonuc": "YAPISAL DEŞİFRE: gizemli faz = 2 alt-faz; 3 paralel (dword,byte) akış bankası "
           "(A/B/C/D ~3.5KB) + ~20 küçük segment (~30KB); ESP=akış imleci; ~127 iterasyon "
           "× ~230 kayıt; polimorfik fetch-site rotasyonu; TSC hükme etkisiz (k3). "
           "Hüküm-yuvası kimliği: k5 tam-döngü iziyle devam.",
  "akislar": {
   "A": "[0x10702d40, 0x10703350) 1.552B ≈ 310 kayıt · 49.027 okuma",
   "B": "[0x10b86200, 0x10b86510) 784B + [0x10b865c0, 0x10b86680) 192B · 41.076",
   "C": "[0x1057cee0, 0x1057d1e0) 768B + [0x1057d290, 0x1057d350) 192B · 40.194",
   "D": "[0x10607a70, 0x10607b80) 272B · 11.592",
   "kucuk_segmentler": "~20 adet 0.7-2.5KB (0x10569940, 0x10571cd0, 0x1059c1e0, 0x105a1810, 0x105ade40, 0x105b7f70, 0x105ba370, 0x105c62a0, 0x105d4b80, 0x105e5aa0, 0x106035f0, 0x106295a0, 0x106b58c0, 0x106cf780, 0x106d1ec0, 0x1076fe00, 0x10778bd0, 0x10b72860, 0x10b82100, 0x10b852a0, 0x10bd62f0, 0x10becc00)"
  }
 },
 "gorev_2_bypass": {
  "sonuc": "TSC-eşiği elendi (k3 fast=0.75 + V375 arşivi 4.5/5: üç çarpan da mesaj veriyor; "
           "yol ofsetleri TSC'ye duyarlı ama hüküm duyarlı değil). Hüküm = VM-program "
           "semantiği; k5 tam-döngü izi → hüküm karşılaştırmasının kimliği (V414 adayı).",
  "tsc_diferansiyeli": {"SVM": "+12.882", "sabit_1": "+18.558", "sabit_2": "+46.592 (süpürme+gizemli faz boyunca SABİT)",
                        "M3_penceresi": "-7.200 (46.592→39.392)", "mesaj": "+40.632"}
 },
 "gorev_3_sing_bolge": {
  "sonuc": "KAPANDI — 197 bölge CRC-kanıtlı; %99,90 kapsama; dev bölge 3.208.589B kesin; "
           "s1 çapraz 31/31; MOB'la aynı bölge sayısı (aile yasası)."
 },
 "gorev_4_param_kaynak": {
  "sonuc": "YAPISAL CEVAP: MOB bölgeler 10-197 parametre tablosu = [0x10741180, 0x10741310) "
           "400B şifreli (16B bloklar, 125'in katları okuma); dev bölge yürüyüşü 3.910.883B "
           "#29.4M-#91.9M; tabanlar düz-metin 0/197. SING dört geçiş akışı tamamen şifreli. "
           "Kayıt-düzeyi çözüm (dword fetch'ler) = k5/V414 iz-pencere işi.",
  "param_tablosu": "[0x10741180, 0x10741310) — 25×16B blok · okuma sayıları 500/375/250/125"
 },
 "gorev_5_orijinal_dosya": {
  "sonuc": "Joe Sandbox 1413717 yine 403 (bot-duvarı; genel erişim açık). İnsan-oturumu zorunlu."
 }
}
json.dump(gorev, open(f'{DL}/v413_gorev_ciktilari.json', 'w'), ensure_ascii=False, indent=1)
print('yazıldı: v413_gorev_ciktilari.json')
