#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V426-8: tamamlanma analizi + kritik bulgular."""
import json

W = '/home/z/my-project/work/v393'

# ---- hesap doğrulaması ----
MOB_ONCEKI, SING_ONCEKI = 89.0, 77.0
MOB_ARTIS, SING_ARTIS = 1.6, 1.0
MOB = MOB_ONCEKI + MOB_ARTIS
SING = SING_ONCEKI + SING_ARTIS
GENEL = MOB * 0.6 + SING * 0.4
print(f'MOB {MOB_ONCEKI}→{MOB} · SING {SING_ONCEKI}→{SING} · '
      f'GENEL = {MOB}×0,6 + {SING}×0,4 = {GENEL:.2f}')

TAMAMLANMA = {
 "tur": "V426 tamamlanma analizi",
 "mob": {
  "onceki": MOB_ONCEKI, "yeni": MOB, "artis": MOB_ARTIS,
  "gerekce": [
   "b114 CRC TAM İSABET — yasa 114/114 (v426u1, 4 çapa birebir, Δ≠1=0)",
   "TAM KONUM DENKLEMİ (Y362): commit = yürüyüş-başı + 16×boyut + 5 — "
   "35/35 sıfır fark; hız-bandı (Y355/Y359) kesin denkleme indirgendi",
   "b115 aynı koşuda doğrulandı: @#98.177.210 crc 0x0f7d04dd — YASA 115/115",
   "b116 ÖRNEK-DIŞI sinama (v426u2): konum denklem farkı +0 TAM + crc "
   "SIFIR FARK — YASA 116/116 · denklem 36/36; b117 keşfi + V428 "
   "öngörüsü (@#100.248.576, crc 0xc47251fc) hazır",
   "Y363: Y361 semantiği İZ-PROVA — 3.494.659 CRC adımı 1:1, 0 uyumsuz "
   "(b84 ikinci yarısı + b85-b113 tam yürüyüşleri) — mikro-temel üç "
   "katmanlı kanıtlı (statik tablo + iz-yürütme + commit değeri)",
   "Y364: bölge-başı ECX=0 yasası (30/30) — bölgeler arası zincir yok",
   "Y365: commit üretim + bölge-yükleyici mekanizması çözüldü (0x2f7b58 "
   "slotu, obfuscasyon zinciri, statik tablo yok — runtime programı)"
  ]},
 "sing": {
  "onceki": SING_ONCEKI, "yeni": SING, "artis": SING_ARTIS,
  "gerekce": [
   "VM-PROGRAM HARİTASI (Y366): iç çevrim 21 handler × 12 tur — TAM 2 "
   "kalıp SIKI A/B dönüşümlü; 6-handler dairesel kuyruk 2-pozisyon "
   "kayması (dönüş-kanıtıyla)",
   "fetch mekanizması: tüm .UzA2 girişleri movzx edx,[ebp]; omurgada "
   "2× add ebp,1 → tur başına 2 bytecode baytı",
   "dış gövde: her uzunluk-sınıfında TEK kalıp (400:5/5, 490:4/4, "
   "525:2/2, 576:1) + sabit 5-handler prolog — katmanlı VM programı",
   "v414s3 birebir regen (Y367): 7/7 günlük + olay imzası özdeş — SING "
   "iz-ufku determinizmi yeniden kanıtlandı"
  ]},
 "genel": {
  "onceki": 84.2, "yeni": round(GENEL, 1),
  "formul": "MOB %60 + SING %40",
  "hesap": f"{MOB} × 0,6 + {SING} × 0,4 = {GENEL:.2f}"},
 "crack": "YOK — çatlak bulunmadı; kanıt disiplini sürüyor",
 "v427_onerileri": [
  "b117 testi — bütçe ≥100,35M; commit @#100.248.576 (denklem KESİN) · "
  "crc 0xc47251fc (yasa kesin) — ilk defa her iki eksen de denklem/yasa",
  "bölge programının iz-dışı statik türetimi: yükleyici mekanizması "
  "(Y365) çözüldü — VM yığınındaki tanımlayıcı kaynağını izle bul",
  "kampanya sürdürme — 1303 birim (shard-0), hit 0, beklenti ~3",
  "SING dış-gövde semantiği — sabit prologun 5 handler'ının işlevleri",
  "orijinal dosya — 13. tur (429 sürüyor)"
 ]}

json.dump(TAMAMLANMA, open(f'{W}/v426_tamamlanma_analizi.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v426_tamamlanma_analizi.json')

# ---- kritik bulgular ----
b114 = json.load(open(f'{W}/v426_1b_b114_test.json'))
b116 = json.load(open(f'{W}/v426_1e_b116_test.json'))
b84 = json.load(open(f'{W}/v426_2b_b84_derin.json'))
vm = json.load(open(f'{W}/v426_4c_sing_vm_nihai_harita.json'))

KRITIK = {
 "tur": "V426 kritik bulgular",
 "yasa": {
  "oz_checksum": "116/116 (b1-b116) — b114/b115/b116 üçü de sıfır fark",
  "konum_denklemi": {
   "kural": "commit_insn = yuruyus_basi + 16 × boyut + 5",
   "kanit": "36/36 sıfır fark (b84-b116) — b116 örnek-dışı TAM",
   "onceki_durum": "Y355/Y359 hız-bandı (16,0-16,42) → GEREKSİZ"}},
 "iz_prova": {
  "y361_semantik": "3.494.659 CRC adımı 1:1, 0 uyumsuz (v425u1 izi)",
  "t_tablosu": "256/256 == MASTER^0x23824eda (imajdan yeniden)"},
 "bolge_mekanizmasi": {
  "init": "ECX=0 tüm bölgelerde (30/30) — zincir yok (Y364)",
  "commit_yazisi": "0x106141e9 → [0x2f7b58], +53 talimatta [0x2f7a74] ayna",
  "ffbc": "her commit'ten +111",
  "yukleyici": "(taban,boyut) VM yığınından obfuscasyon zinciriyle "
               "(xor/bts/cmc) — statik tablo YOK (0/30 arama)"},
 "sing_vm_program": {
  "ic_cevrim": "21 handler × 12 tur · TAM 2 kalıp sıkı A/B",
  "kuyruk": "6-handler dairesel kaydırma (-2 pozisyon/faz)",
  "fetch": "movzx edx,[ebp] · +2 bayt/tur",
  "dis_govde": "uzunluk-sınıfı başına TEK kalıp · sabit prolog"},
 "motor_soyu": {
  "kurtarma": "unicorn 2.1.4 + capstone + 253 modül (sha-doğrulamalı) + "
              "v414s3 regen",
  "regen_kanit": "7/7 günlük birebir + olay imzası özdeş",
  "sonda": "3M bütçe 4-log önek sondası — protokol (Y367)"},
 "kosular": {
  "v426u1": "bütçe 98,5M · iz 1,1M satır Δ≠1=0 · 4 çapa birebir",
  "v426u2": "bütçe 99,6M · iz 1,4M satır Δ≠1=0 · 4 çapa birebir"},
 "v428_ongorusu": {
  "b117": {"taban": "0x1061a31c", "boyut": 44255,
           "commit": 100248576, "crc": "0xc47251fc"}}}
json.dump(KRITIK, open(f'{W}/v426_kritik_bulgular.json', 'w'),
          indent=1, ensure_ascii=False)
print('→ v426_kritik_bulgular.json')
