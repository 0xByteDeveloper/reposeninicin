#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-0c: v407s (SING) senaryo dosyası — SING GMHA/GPA eşdeğerlerinin canlı
süpürmesi (Görev 2) + fn1-eş çapraz-sağlama örneklemini.

Statik doğrulanmış girişler (v407_2a — V406'nın Y232 dersi çalıştırılmadan uygulandı):
  GMHA-eş GERÇEK giriş: 0x10b920b6  (öneri 0x10b920ba talimat ortasıydı!
      gerçek: push ebp; mov ebp,esp; ror cl,0x26(junk); sub esp,0x104; push esi;
      push edi; mov edi,eax; …; lea eax,[ebp-0x104] — MOB 0x10b7fe01 iskeleti)
  GPA-eş giriş:        0x1058ed5a  (mov ebx,[ebp+0xc]; …; mov eax,0x343c3dc2
      ← SING SEED literal — MOB GPA 0x107180bc'nin mov eax,0x37a93a62 aynası)

ÖNGÖRÜLER (koşudan ÖNCE):
  Ö6: GMHA-eş 1,172/1,172 TAM (GetModuleHandleA arg0 = statik isim+NUL)
  Ö7: GPA-eş 117/117 TAM (GetProcAddress: arg0=handle, arg1=statik isim+NUL)
  Ö8: fn1-eş örnekleme 20/20 TAM (v406s sonucu yeni koşuda da sağlam)
  Ö9: üç çözücünün null-kaynak (EAX=0) keystream'i ÖZDEŞ olmayabilir — SING'de
      GMHA/GPA/fn1-eş farklı yardımcı zincirlerine sahip (MOB'daki gibi özdeşse
      tablo paylaşımı da SING'de geçerli)
"""
import json

ENV = json.load(open('/home/z/my-project/download/sing_isim_envanteri.json'))

FN1ES = '0x10b45994'     # SING fn1-eş (v406s: 1,172/1,172)
GMHA_ES = '0x10b920b6'   # SING GMHA-eş GERÇEK giriş (v407_2a düzeltmesi)
GPA_ES = '0x1058ed5a'    # SING GPA-eş (prolog doğrulandı, SEED 0x343c3dc2)
FRAME = '0x2f7600'       # sahte çağrı-çerçevesi (VM yığını)
HANDLE = '0x10000000'    # imaj-tabanı (eşlenmiş — V406 a-2 dersi)

g = []

# ---- 1) kontroller ----
g.append(dict(ad='fn1es-ctrl-eax0', vip=FN1ES, push_ret=1, butce=25000,
              **{'not': 'SING fn1-eş taban çizgisi: EAX=0 (null kaynak)'}))
g.append(dict(ad='gmhaes-ctrl-eax0', vip=GMHA_ES, push_ret=1, butce=25000,
              **{'not': 'SING GMHA-eş kontrolü: EAX=0'}))
g.append(dict(ad='gpaes-ctrl', vip=GPA_ES, ebp=FRAME, edi=HANDLE, push_ret=1,
              butce=25000, yaz=[['0x2f760c', '0x0']],
              **{'not': 'SING GPA-eş kontrolü: sahte çerçeve, [ebp+0xc]=0'}))

# ---- 2) GMHA-eş × 1,172 ----
for i, (adres, bolum, ad, uzunluk) in enumerate(ENV):
    g.append(dict(ad=f'gmhaes-{i:04d}-{adres[2:]}', vip=GMHA_ES, eax=adres,
                  push_ret=1, butce=25000, statik_isim=ad,
                  **{'not': f'SING GMHA-eş canlı: statik {ad!r}'}))

# ---- 3) GPA-eş × 117 (tabakalı: her 10.) ----
for i in range(0, len(ENV), 10):
    adres, bolum, ad, uzunluk = ENV[i]
    g.append(dict(ad=f'gpaes-{i:04d}-{adres[2:]}', vip=GPA_ES, ebp=FRAME,
                  edi=HANDLE, yaz=[['0x2f760c', adres]], push_ret=1, butce=25000,
                  statik_isim=ad,
                  **{'not': f'SING GPA-eş canlı: statik {ad!r} (handle=imaj)'}))

# ---- 4) fn1-eş çapraz-sağlama × 20 (tabakalı) ----
for i in range(0, len(ENV), len(ENV) // 20 + 1):
    adres, bolum, ad, uzunluk = ENV[i]
    g.append(dict(ad=f'fn1es-saglama-{i:04d}-{adres[2:]}', vip=FN1ES, eax=adres,
                  push_ret=1, butce=25000, statik_isim=ad,
                  **{'not': f'fn1-eş çapraz-sağlama: statik {ad!r}'}))

out = dict(
    kaynak='V407s — SING GMHA/GPA eşdeşerleri canlı süpürmesi + fn1-eş sağlaması',
    aciklama=('El-sıkışma anlık-görüntüsünden: 3 kontrol + GMHA-eş×1,172 (EAX sözleşmesi) '
              '+ GPA-eş×117 (sahte-çerçeve, her 10.) + fn1-eş×20 sağlama. '
              'GMHA-eş girişi 0x10b920b6 (v407_2a bayt-düzeyi düzeltmesi).'),
    devam_adaylari=[],
    handler_girisleri=g)
json.dump(out, open('/home/z/my-project/scripts/v407_sing_senaryolar.json', 'w'),
          ensure_ascii=False, indent=1)
print(f"yazıldı: v407_sing_senaryolar.json — {len(g)} senaryo "
      f"(3 ctrl + {len(ENV)} GMHA-eş + {(len(ENV)+9)//10} GPA-eş + "
      f"{len([1 for s in g if s['ad'].startswith('fn1es-saglama')])} fn1-eş sağlama)")
