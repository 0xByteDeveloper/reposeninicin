#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V449-4: MESAJ KÖKENİ — dosya baytları ↔ tur-karakterleri ilişkisi.

V449-2b bulgusu: 0x2f7102 hücresinin tur-sonu değeri = mesaj[t] (126 karakter:
"File corrupted! ... won't work anymore.\n" düzeni). Mesaj binary'de düz metin
YOK → hesaplanıyor. Turlar sırasında 0x106c0000+t DEREF EDİLMİYOR (V448-3) ama
sayacın ADRES-DEĞERİ veri düzlemine giriyor.

TESTLER (UNPACKED dll, RVA = VA − 0x10000000):
  1) dosya[0x6c0000 : 0x6c0080] (126B) ↔ mesaj — sabit XOR / ADD / SUB anahtarı;
  2) erken-tarama bölgesi 0x6bff00-0x6c0200 (768B) içinde 126'lık hizalama
     taraması (her ofset için en iyi sabit-XOR skoru);
  3) tekil dosya baytı frekansı vs mesaj (birebir tablo değişimi olabilir mi);
  4) tur veri tabanı 0x10702ec6 (dosya 0x702ec6) içeriği ↔ mesaj ilişkisi.
Çıktı: v449_4_mesaj_kokeni.json
"""
import json
import time

W = '/home/z/my-project/work/v393'
t0 = time.time()

MESAJ_HAM = json.load(open(f'{W}/v449_2b_tur_deger_duzlemi.json')
                      )['tur_sonu_evrimi']['0x2f7102']['tum_degerler']
mesaj = [int(x, 16) for x in MESAJ_HAM]
n = len(mesaj)
print(f'mesaj: {n} karakter · ilk16 = {mesaj[:16]}')

dll = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
           'rb').read()
BASE = 0x10000000


def rva(va):
    return va - BASE


# 1) 0x106c0000'den 126 bayt — sabit XOR/ADD/SUB testi
bolge = dll[rva(0x106c0000): rva(0x106c0000) + n]
xor_fark = [b ^ m for b, m in zip(bolge, mesaj)]
tekil_xor = sorted(set(xor_fark))
print(f'\n1) dosya[0x106c0000:+126] ↔ mesaj:')
print(f'   dosya ilk16: {list(bolge[:16])}')
print(f'   XOR farkı tekil sayısı: {len(tekil_xor)} '
      f'({[hex(x) for x in tekil_xor[:8]]})')
add_fark = [(b - m) & 0xff for b, m in zip(bolge, mesaj)]
print(f'   ADD farkı tekil sayısı: {len(set(add_fark))}')

# 2) erken-tarama bölgesi içinde hizalama taraması (sabit-XOR skoru)
erken = dll[rva(0x106bff00): rva(0x106c0200)]
en_iyi = []
for ofs in range(0, len(erken) - n + 1):
    aday = erken[ofs: ofs + n]
    xf = [a ^ m for a, m in zip(aday, mesaj)]
    en_iyi.append((len(set(xf)), ofs, sorted(set(xf))[:4]))
en_iyi.sort()
print(f'\n2) erken bölge hizalama taraması (768B, en düşük tekil-XOR):')
for skor, ofs, ornek in en_iyi[:5]:
    print(f'   ofset +{ofs} (VA {hex(0x106bff00 + ofs)}): {skor} tekil XOR '
          f'· örnek {[hex(x) for x in ornek]}')

# 3) 0x10702ec6 tur veri tabanı ↔ mesaj
taban = dll[rva(0x10702ec6): rva(0x10702ec6) + n]
xf_t = [b ^ m for b, m in zip(taban, mesaj)]
print(f'\n3) dosya[0x10702ec6:+126] ↔ mesaj: XOR tekil {len(set(xf_t))} · '
      f'dosya ilk16 = {list(taban[:16])}')

# 4) mesaj karakter frekansı vs bölge frekansı
from collections import Counter
fm, fb = Counter(mesaj), Counter(bolge)
print(f'\n4) frekans: mesaj {len(fm)} tekil · bölge {len(fb)} tekil')

SONUC = {
 'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
 'mesaj_uzunluk': n,
 'mesaj_ascii': ''.join(chr(c) if 32 <= c < 127 else f'\\x{c:02x}'
                        for c in mesaj),
 'test1_106c0000': {
  'dosya_ilk16': list(bolge[:16]),
  'xor_tekil_sayi': len(tekil_xor),
  'xor_tekil_degerler': [hex(x) for x in tekil_xor],
  'add_tekil_sayi': len(set(add_fark))},
 'test2_hizalama': [
  {'ofset': o, 'va': hex(0x106bff00 + o), 'tekil_xor': s}
  for s, o, _e in en_iyi[:8]],
 'test3_10702ec6': {
  'dosya_ilk16': list(taban[:16]),
  'xor_tekil_sayi': len(set(xf_t))},
}
json.dump(SONUC, open(f'{W}/v449_4_mesaj_kokeni.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'\ntamam ({time.time()-t0:.0f} sn)')
