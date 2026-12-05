#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V406-0a: v406a (MOB) senaryo dosyası — GMHA/GPA canlı süpürmesi (Görev 1)
+ OK-yol adayları kayıt-penceresiyle (Görev 3, OKP kanalı koşu-env'inde).

Yapı (tek koşu — MOB, el-sıkışma anlık-görüntüsünden):
  1) kontroller: fn1-ctrl / gmha-ctrl (EAX=0) / gpa-ctrl (sahte-çerçeve, [ebp+0xc]=0)
  2) GMHA × 521: vip=0x10b7fdf3, EAX=envanter adresi → GetModuleHandleA(isim)
  3) GPA × 53 (her 10. yuva): vip=0x107180bc, ebp=0x2f7600 sahte-çerçeve,
     [ebp+0xc]=yuva, EDI=0x75000000 (handle) → GetProcAddress(handle, isim)
  4) OK-yol adayları: v388'in 42 handler girişi + katalog-x2 devam +
     fn2 ×2 varyant → OKP penceresi [0x106e4c60,0x106e4ca0) kayıt-okuyucu avı
"""
import json

ENV = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
V388 = json.load(open('/home/z/my-project/scripts/v388_host_senaryolar.json'))

FN1 = '0x106c4817'
GMHA = '0x10b7fdf3'
GPA = '0x107180bc'
FN2 = '0x106e4c96'
FRAME = '0x2f7600'          # sahte çağrı-çerçevesi (VM yığını, el-sıkışma ESP üstü)
HANDLE = '0x75000000'       # sahte-modül bölgesi (GPA shim'i her handle'i tolere eder)

g = []

# ---- 1) kontroller ----
g.append(dict(ad='fn1-ctrl-eax0', vip=FN1, push_ret=1, butce=20000,
              **{'not': 'taban çizgi: LLA çözücüsü, EAX=0 (null-TEB kaynağı)'}))
g.append(dict(ad='gmha-ctrl-eax0', vip=GMHA, push_ret=1, butce=20000,
              **{'not': 'GMHA çözücüsü kontrolü, EAX=0'}))
g.append(dict(ad='gpa-ctrl', vip=GPA, ebp=FRAME, edi=HANDLE, push_ret=1, butce=20000,
              yaz=[[FRAME_P := '0x2f760c', '0x0']],
              **{'not': 'GPA-thunk kontrolü: sahte çerçeve, [ebp+0xc]=0 (null kaynak)'}))

# ---- 2) GMHA × 521 ----
for i, (adres, bolum, ad, uzunluk) in enumerate(ENV):
    g.append(dict(ad=f'gmha-{i:03d}-{adres[2:]}', vip=GMHA, eax=adres,
                  push_ret=1, butce=20000, statik_isim=ad,
                  **{'not': f'GMHA canlı: statik {ad!r}'}))

# ---- 3) GPA × 53 (tabakalı örneklem: her 10.) ----
for i in range(0, len(ENV), 10):
    adres, bolum, ad, uzunluk = ENV[i]
    g.append(dict(ad=f'gpa-{i:03d}-{adres[2:]}', vip=GPA, ebp=FRAME, edi=HANDLE,
                  yaz=[['0x2f760c', adres]], push_ret=1, butce=20000,
                  statik_isim=ad,
                  **{'not': f'GPA canlı: statik {ad!r} (handle=0x75000000)'}))

# ---- 4) OK-yol adayları (kayıt-okuyucu avı) ----
for j, s in enumerate(V388['handler_girisleri']):
    g.append(dict(ad=f"ok-{j:02d}-{s['vip'][2:]}", vip=s['vip'], butce=60000,
                  **{'not': f"OK-yol adayı (v388: {s['ad']}) — kayıt-okuyucu avı"}))
for s in V388['devam_adaylari']:
    g.append(dict(ad=f"ok-devam-{s['vip'][2:]}", vip=s['vip'], tip='devam',
                  anahtar_sonraki=s['anahtar_sonraki'], butce=60000,
                  **{'not': f"OK-yol devam (v388: {s['ad']}) anahtar={s['anahtar_sonraki']}"}))
g.append(dict(ad='ok-fn2', vip=FN2, butce=60000,
              **{'not': 'fn2 doğal giriş — kayıt yazıcı (referans)'}))
g.append(dict(ad='ok-fn2-eax-edi', vip=FN2, eax='0x2f7104', butce=60000,
              **{'not': 'fn2 EAX=iş-listesi varyantı (referans)'}))

out = dict(
    kaynak='V406a — GMHA/GPA canlı süpürmesi + OK-yol kayıt-okuyucu avı',
    aciklama=('El-sıkışma anlık-görüntüsünden: 3 kontrol + GMHA×521 + GPA×53 + '
              '42 OK-yol handler + 1 devam + 2 fn2 referans. OKP penceresi '
              '[0x106e4c60,0x106e4ca0) tüm koşu boyunca kayıt-okumaları toplar '
              '(doğal faz + senaryolar).'),
    devam_adaylari=[],
    handler_girisleri=g)
json.dump(out, open('/home/z/my-project/scripts/v406_senaryolar.json', 'w'),
          ensure_ascii=False, indent=1)
print(f"yazildi: v406_senaryolar.json — {len(g)} senaryo "
      f"(3 ctrl + {len(ENV)} GMHA + {(len(ENV)+9)//10} GPA + {len(V388['handler_girisleri'])+3} OK)")
