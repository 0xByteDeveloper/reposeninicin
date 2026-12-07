#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V429-2 AŞAMA-6: GAP-3 ÇIKARIMI — b119→b120 üretimi (v429u1 izinden).
GAP-3 = [101.042.230 (b119 commit), 101.081.724 (b120 yürüyüş-başı)) = 39.494.
Doğrulamalar:
  1) satır-0/1 EAX = b119 bölge-sonu (EAX=end hipotezi 4. örnek),
  2) GAP-2 ile satır hizalı izomorfizm: EIP/EBX/ESI/EDI/ESP/EBP %100,
     EAX/ECX/EDX pencere yapısı (GAP-2 ↔ GAP-3),
  3) malzeme dizinleri (1492/1566/1726) ve Y369 sitesi olayları,
  4) b120 tanımlayıcısı malzeme yazmalarında (V429-1 testiyle çapraz).
Çıktı: v429_2h_gap3.json
"""
import gzip
import json

W = '/home/z/my-project/work/v393'
GAP2_LO, GAP3_LO, UZUNLUK = 100506091, 101042231, 39494
# NOT: GAP satır dizisi [commit, commit+39494) — satır-0 = commit talimatının
# öncesi... iz satırı commit satırının KENDİSİyle başlar (v428 deseninde
# GAP-1 lo=100.248.576 = commit satırı). GAP-2: commit @100.506.091 (satır-0).
# GAP-3: b119 commit @#101.042.230 → satır-0 = 101.042.230.
GAP2_LO, GAP3_LO = 100506091, 101042230

def gap_oku(lo):
    out = []
    with gzip.open(f'{W}/v429u1_tamiz.txt.gz', 'rt') as f:
        for line in f:
            p = line.split()
            if len(p) < 10:
                continue
            n = int(p[0])
            if n < lo:
                continue
            if n >= lo + UZUNLUK:
                break
            out.append((n, int(p[1], 16),
                        [int(p[k], 16) for k in range(2, 10)]))
    return out

print('GAP-2 ve GAP-3 okunuyor...')
g2 = gap_oku(GAP2_LO)
g3 = gap_oku(GAP3_LO)
print(f'GAP-2: {len(g2)} · GAP-3: {len(g3)} satır')
assert len(g2) == len(g3) == UZUNLUK, 'uzunluk sapması!'

sonuc = {'uzunluk': UZUNLUK,
         'gap2_bas': g2[0][0], 'gap3_bas': g3[0][0]}

# ---- 1) satır-0 EAX ----
b119_taban, b119_boyut = 0x105bf081, 31040
beklenen_eax3 = b119_taban + b119_boyut
sonuc['satir0'] = {
    'gap2': {'insn': g2[0][0], 'EAX': hex(g2[0][2][0]), 'ECX': hex(g2[0][2][2]),
             'eip': hex(g2[0][1])},
    'gap3': {'insn': g3[0][0], 'EAX': hex(g3[0][2][0]), 'ECX': hex(g3[0][2][2]),
             'eip': hex(g3[0][1])},
    'eax3_beklenen_b119_sonu': hex(beklenen_eax3),
    'eax3_hipotez_uyum': g3[0][2][0] == beklenen_eax3}
print('satır-0 GAP-3: EAX', hex(g3[0][2][0]), '· beklenen b119-sonu',
      hex(beklenen_eax3), '→', 'UYUM ✓' if g3[0][2][0] == beklenen_eax3 else 'SAPMA ✗')
print('satır-0 GAP-3: ECX', hex(g3[0][2][2]), '(b119 crc 0x1de9e7e4?) →',
      'UYUM ✓' if g3[0][2][2] == 0x1de9e7e4 else 'SAPMA ✗')

# ---- 2) izomorfizm ----
sabit_ihlal = sum(1 for a, b in zip(g2, g3)
                  if a[1] != b[1] or a[2][1] != b[2][1] or a[2][4] != b[2][4]
                  or a[2][5] != b[2][5] or a[2][6] != b[2][6] or a[2][7] != b[2][7])
fark_satir = sum(1 for a, b in zip(g2, g3)
                 if a[2][0] != b[2][0] or a[2][2] != b[2][2] or a[2][3] != b[2][3])
sonuc['izomorfizm'] = {'sabit_ihlal': sabit_ihlal, 'fark_satir': fark_satir,
                       'tam_sabit': sabit_ihlal == 0}
print(f'izomorfizm: sabit ihlal {sabit_ihlal} (0 olmalı) · EAX/ECX/EDX fark {fark_satir}')

# ---- 3) çıktı malzeme satırları (GAP-2 dizinleriyle aynı mı) ----
# GAP-2'de: boyut ilk @satır 34051 eip 0x1059f407 · crc @35750 0x106db47f
#           taban @39223 0x105da89a
NOKTALAR = {'boyut': (34051, 0x1059f407), 'crc': (35750, 0x106db47f),
            'taban': (39223, 0x105da89a)}
b120 = {'taban': 0x10595fb2, 'boyut': 42737, 'crc': 0x13668c46}
sonuc['malzeme'] = {}
for ad, (idx, eip_bek) in NOKTALAR.items():
    n3, eip3, r3 = g3[idx]
    dogru_eip = eip3 == eip_bek
    deger = {'EAX': r3[0], 'EBX': r3[1], 'ECX': r3[2], 'EDX': r3[3]}
    b120_deger = {'boyut': b120['boyut'], 'crc': b120['crc'],
                  'taban': b120['taban']}[ad]
    ecx_uyum = r3[2] == b120_deger
    sonuc['malzeme'][ad] = {'satir': idx, 'insn': n3, 'eip': hex(eip3),
                            'eip_uyum': dogru_eip, 'ECX': hex(r3[2]),
                            'b120_beklenen': hex(b120_deger),
                            'ecx_uyum': ecx_uyum}
    print(f'{ad}: satır {idx} eip {hex(eip3)} ({"✓" if dogru_eip else "✗"}) '
          f'ECX={hex(r3[2])} ↔ b120 {hex(b120_deger)} '
          f'({"✓" if ecx_uyum else "✗"})')

json.dump(sonuc, open(f'{W}/v429_2h_gap3.json', 'w'), indent=1)
print('→ v429_2h_gap3.json')
