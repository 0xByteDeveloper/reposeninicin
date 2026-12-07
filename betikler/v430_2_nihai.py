#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V430-2 NİHAİ: G(crc)→taban YAPISAL AYRIŞIMI — kanıt özeti JSON.
Bulgular (hepsi iz/günlük kanıtlı):
  1) GEÇERLİLİK SEÇİCİSİ: baytkod konumu 0x106f141c 4 doğal GAP'te sabit
     (4 farklı crc!) — crc konum ÜRETMEZ, SEÇER. Yanlış crc'de (f2/f3/f5/f6)
     ilk konum yazması 0 olur → 0x106f1367 (decoy) devreye girer → akış
     dizin 288'de ayrılır → taban malzumeleşmez.
  2) BAĞLI-LİSTE RED: taban[n+1] bölge[n] baytlarında yok (12 dönüşüm
     adayı × 3 bölge = 36 arama, hepsi negatif; 3-bayt kısmi de yok).
  3) RVA KELLEBEĞİ (4/4): RVA = ECX_pre ^ EAX_final; ara: ECX_mid=NOT(ECX_pre)
     · EAX_final=NOT(EAX_mid) · son XOR @0x105c5972. Sabitler: tohum
     ECX_0=0xfffaec0a · indeks EAX=0x34 · ofset 30.558 (izomorfik 4 GAP).
  4) EAX ÖLÜ GİRDİ (f1↔f4 yazma dizisi TAM özdeş — insn+dizi+değer).
  5) KAYNAK: ECX_pre/EAX_mid crc-önek/sonnek/ters durumları DEĞİL ·
     bölge-içi gömülü DEĞİL → VM baytkodunun çok-adımlı hesabı (V431).
"""
import json

W = '/home/z/my-project/work/v393'

BULGULAR = {
 'tur': 'V430-2 G(crc)→taban yapısal ayrışımı (Y377 derinleştirme)',
 'kanit_tabani': {
   'izler': 'v427u1 (GAP-0) · v428u1 (GAP-1/2) · v429u1 (GAP-3) · v429f1-f6 (REGPIN)',
   'olay_gunlukleri': 'yazma/okuma (4 doğal koşu)',
 },
 'gecerlilik_secicisi': {
   'mekanizma': 'baytkod konumu 0x106f141c — 4 doğal GAPte SABİT (crc bağımsız)',
   'kanit': 'GAP-0/1/2/3 bant-yazmaları aynı ofsetlerde (+8069/+8506/+8881/+9261/+9414/+9537/+10175), 0x106f141c 6 kez + 0x106f1367 1 kez',
   'yanlis_crc': 'f2 (ECX=0): dizin-211 konum yazması 0 olur → 0x106f1367 decoy akışı → dizin-288 adres ayrışması → taban malzumeleşmez',
   'yorum': 'crc = bölge-bütünlük anahtarı: üretici yeniden-hesaplanan bölge crcsi ile slot değerini eşleştirir; eşleşme → gerçek üretici baytkodu, aksi halde decoy (anti-tamper)',
 },
 'bagli_liste_red': {
   'hipotez': 'taban[n+1] bölge[n] içine gömülü (bağlı liste)',
   'sonuc': 'RED — 12 dönüşüm adayı (direkt/xor-crc/not-crc/add/sub/bswap/rol8/ror8/rol16/rva-xor) × 3 bölge = 36 arama negatif; RVA 3-bayt kısmi arama da 0',
 },
 'rva_kelebegi': {
   'formul': 'RVA[n+1] = ECX_pre ^ EAX_final',
   'ara_adimlar': 'ECX_mid = NOT(ECX_pre) @0x106a0e6c · EAX_final = NOT(EAX_mid) @0x106db7cc · RVA = ECX_mid ^ EAX_mid @0x105c5972',
   'sabitler': 'tohum ECX_0 = 0xfffaec0a (@0x1055c364/66) · VM-indeks EAX = 0x34 (@0x106a0e69) · ofset 30.558 (4 GAP izomorfik)',
   'ornekler': {
     'GAP0': {'ECX_pre': '0x78040082', 'EAX_final': '0x7865a39e', 'RVA': '0x61a31c (b117)'},
     'GAP1': {'ECX_pre': '0xbe081c04', 'EAX_final': '0xbe7f7fe7', 'RVA': '0x7763e3 (b118)'},
     'GAP2': {'ECX_pre': '0x66a4076c', 'EAX_final': '0x66fff7ed', 'RVA': '0x5bf081 (b119)'},
     'GAP3': {'ECX_pre': '0x0c008004', 'EAX_final': '0x0c59dfb6', 'RVA': '0x595fb2 (b120)'},
   },
   'ortak_yapı': 'M = 0xfffaec0a ^ ECX_pre ile EAX_mid aynı üst-baytı paylaşır (0x87/0x41/0x99/0xf3) — ortak kaynak T işareti',
 },
 'eax_olu_girdi': {
   'kanit': 'f1↔f4 (EAX +0x20 kaydırılmış): 1735/1735 yazma — insn+adres+değer TAM özdeş',
 },
 'kaynak_taramasi': {
   'test_edilen': 'crc-önek durumları (init 0 / 0xffffffff) · ters-bölge crc · bölge-içi gömülü 4-bayt',
   'sonuc': 'hepsi NEGATİF — ECX_pre/EAX_mid VM baytkodunun çok-adımlı hesabından (0x106f141c baytkodunun izlenmesi V431 malzemesi)',
 },
 'sonraki_adim': '0x106f141c baytkodunun çözümlenmesi (ECX_pre/EAX_mid üretim zinciri) — V431',
}
json.dump(BULGULAR, open(f'{W}/v430_2_nihai.json', 'w'), indent=1,
          ensure_ascii=False)
print('→ v430_2_nihai.json')
print('Yapısal ayrışım: seçici + kelebek + red testleri — tam kanıtlı')
