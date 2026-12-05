#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V412-1c: KARAR ZİNCİRİ — File-corrupted tetikleyicisinin kimliği.
Veri: v411k1 (halka iz + olay_okuma + crc_fetch + crc_write + yaz_pencere).
Yöntem:
  (A) M3 sonucu 0x28381adf [0x2f7104]@#128.07M ve M2 sonucu 0xcbb5bcb2 [0x2f70f8]@#128.12M
      → yazımdan SONRA bu DEĞERLE okunan ilk an (karşılaştırma noktası) — stack_rd'de.
  (B) M2/M3 parametre listesi rekonstrüksiyonu: crc_fetch kayıtlarında
      eip=tablo-okuyucu (0x105824ee M3 / 0x10b77b33 M2) satırlarındaki EBX-şifresi
      çözülmüş girdi akışı — liste girdi formatı (Görev 2).
  (C) karar penceresi #128,120,720-#128,141,565: yaz_pencere'de [0x2f7xxx] yazımları
      + stack_rd'de 0x2f7104/0x2f70f8 okumaları → son karşılaştırma.
  (D) GetUserObjectInformationW (#128,042,713) sonrası: 0x2F6B2C tamponuna ne yazıldı
      (yaz_pencere) — WSF_VISIBLE bayrağı kontrolü.
"""
import json

W = '/home/z/my-project/work/v393'
oku = json.load(open(f'{W}/v411k1_olay_okuma.json'))
cf = json.load(open(f'{W}/v411k1_crc_fetch.json'))
cw = json.load(open(f'{W}/v411k1_crc_write.json'))
yp = json.load(open(f'{W}/v411k1_yaz_pencere.json'))
print(f'oku={len(oku):,} cf={len(cf):,} cw={len(cw):,} yp={len(yp):,}')
print('yp örnek:', yp[0] if isinstance(yp, list) else 'dict')

M3_SONUC, M2_SONUC = 0x28381adf, 0xcbb5bcb2
M3Y, M2Y = 0x2f7104, 0x2f70f8

# ---- (A) sonuç değerinin yazım sonrası ilk okunması ----
print('\n== (A) M3 SONUCU 0x28381adf: [0x2f7104] yazımı sonrası okumalar ==')
m3_sonra = [r for r in oku
            if r[1] == '0x2f7104' and r[0] > 128_066_700 and r[2] == hex(M3_SONUC)]
print(f'  değerle eşleşen okuma: {len(m3_sonra)}')
for r in m3_sonra[:20]:
    print(f'  #{r[0]:,} [0x2f7104] = {r[2]} okuyan EIP {r[3]}')

print('\n== M3 sonucunun HERHANGİ bir slotta yazım sonrası görünmesi (değer-akışı) ==')
m3_deger = [r for r in oku if r[0] > 128_066_760 and r[2] == hex(M3_SONUC)]
print(f'  toplam: {len(m3_deger)}')
for r in m3_deger[:30]:
    print(f'  #{r[0]:,} [{r[1]}] = 0x28381adf  EIP {r[3]}')

print('\n== (A2) M2 SONUCU 0xcbb5bcb2: yazımı sonrası değer-akışı ==')
m2_sonra = [r for r in oku if r[0] > 128_120_730 and r[2] == hex(M2_SONUC)]
print(f'  toplam: {len(m2_sonra)}')
for r in m2_sonra[:30]:
    print(f'  #{r[0]:,} [{r[1]}] = 0xcbb5bcb2  EIP {r[3]}')

# ---- (B) M2/M3 parametre listesi: tablo-okuyucu satırlarındaki liste yürüyüşü ----
print('\n== (B) M3 PARAMETRE LİSTESİ — 0x105824ee tablo-okuyucu, EBX=0xf3faa6e0 ==')
# crc_fetch: [insn, eip, addr, size, val, eax,ebx,ecx,edx,esi,edi,ebp]
m3_tablo = [r for r in cf if r[1] == '0x105824ee']
print(f'  tablo-okuma: {len(m3_tablo)}')
# liste yürüyüşü = eip 0x10bca97f civarı değil; crc_fetch'te motor-dışı eip yok.
# Motor içi EBP/EDI = liste işaretçileri olabilir; ilk/son 12 kaydı yazdır:
for r in m3_tablo[:6] + m3_tablo[-6:]:
    print(f'  #{r[0]:,} addr={r[2]} val={r[4]} eax={r[5]} ebx={r[6]} ecx={r[7]} edx={r[8]} esi={r[9]} edi={r[10]} ebp={r[11]}')

print('\n== M2 PARAMETRE LİSTESİ — 0x10b77b33 tablo-okuyucu, EBX=0x24e40777 ==')
m2_tablo = [r for r in cf if r[1] == '0x10b77b33']
for r in m2_tablo[:6] + m2_tablo[-6:]:
    print(f'  #{r[0]:,} addr={r[2]} val={r[4]} eax={r[5]} ebx={r[6]} ecx={r[7]} edx={r[8]} esi={r[9]} edi={r[10]} ebp={r[11]}')

# ---- (C) karar penceresi yazımları ----
print('\n== (C) KARAR PENCERESİ #128,120,730-#128,141,566 stack yazımları ==')
if isinstance(yp, list):
    kpn = [r for r in yp if 128_120_730 <= r[0] <= 128_141_566]
    print(f'  pencere yazımları: {len(kpn):,} — biçim: {kpn[0] if kpn else "-"}')
    # 0x2f7000-0x2f8000 arası yazımlar
    st = [r for r in kpn if isinstance(r[2], str) and r[2].startswith('0x2f7')]
    print(f'  stack (0x2f7xxx) yazımları: {len(st)}')
    for r in st[:60]:
        print('   ', r)
