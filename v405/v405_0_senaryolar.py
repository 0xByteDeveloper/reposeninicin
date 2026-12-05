#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V405-0: v405a koşusunun senaryo dosyasını üretir.

Yapı (tek koşu — MOB, el-sıkışma anlık-görüntüsünden):
  1) fn2 iz-senaryoları (trace=1): islistesi-fn2 + islistesi-fn2-eax-edi
     → TRACEDUMP: EIP dizisi + yazmalar + yazmaç örnekleri (Görev 1:
     isim-tablosu yürüyüşünün algoritması)
  2) fn1 kontrol senaryosu (push_ret=1): EAX=0 doğal sözleşme — null-gezinti
     YOK → temiz fn1 (V404 düzeltmesinin canlı kanıtı)
  3) fn1 SÜPÜRME: 521 envanter adresi (EAX=şifreli-isim işaretçisi,
     push_ret=1, butce=20000) → her biri LoadLibraryA(çözülen isim) çağırır
     (Görev 4: tembel-isim fazının canlı doğrulaması)
"""
import json

ENV_YOL = '/home/z/my-project/download/mob_isim_envanteri.json'
CIKTI = '/home/z/my-project/scripts/v405_senaryolar.json'

env = json.load(open(ENV_YOL))
print(f"envanter: {len(env)} kayıt")

FN1 = '0x106c4817'
FN2 = '0x106e4c96'

girisler = []

# ---- 1) fn2 iz-senaryoları (Görev 1) ----
girisler.append(dict(
    ad='fn2-iz', vip=FN2, trace=1, butce=120000,
    **{'not': '[EDI+8] işaretçisi; push 0x6cce46ee/call 0x105590ba — kod-benzeri doğal giriş; '
             'V405 TRACEDUMP: EIP dizisi + yazma halkası + yazmaç örnekleri'}))
girisler.append(dict(
    ad='fn2-eax-edi-iz', vip=FN2, eax='0x2f7104', trace=1, butce=120000,
    **{'not': 'fn2 + EAX=iş-listesi varyantı (v403d: 9.565 EIP yürüdü) — izli'}))

# ---- 2) fn1 kontrol (temiz sözleşme — null-gezinti olmadan) ----
girisler.append(dict(
    ad='fn1-ctrl-eax0', vip=FN1, push_ret=1, butce=20000,
    **{'not': 'KONTROL: EAX=0 doğal sözleşme + push_ret → null-gezinti YOK; '
             'v404b islistesi-fn1-eax0 (11.355 insn) ile karşılaştırma'}))

# ---- 3) fn1 × 521 envanter süpürmesi (Görev 4) ----
for i, (adres, bolum, ad, uzunluk) in enumerate(env):
    girisler.append(dict(
        ad=f'fn1-{i:03d}-{adres[2:]}', vip=FN1, eax=adres, push_ret=1, butce=20000,
        uzunluk=uzunluk, statik_isim=ad,
        **{'not': f'statik çözüm: {ad!r} (uzunluk {uzunluk}) — canlı KDF doğrulaması'}))

out = dict(
    kaynak='V405 — fn2 iz + fn1 521-adres süpürmesi (tembel-isim fazı canlı doğrulama)',
    aciklama=('El-sıkışma anlık-görüntüsünden: 2 fn2 iz-senaryosu (trace=1, butce=120k) + '
              '1 fn1 kontrol + 521 fn1 çağrısı (EAX=envanter adresi, push_ret=1, butce=20k). '
              'NAMELOG+FN1DUMP: LoadLibraryA arg0 tam 260 bayt + senaryo atfı.'),
    devam_adaylari=[],
    handler_girisleri=girisler)

json.dump(out, open(CIKTI, 'w'), ensure_ascii=False, indent=1)
print(f"yazildi: {CIKTI}")
print(f"  fn2 iz: 2 · kontrol: 1 · süpürme: {len(env)} · toplam: {len(girisler)}")
