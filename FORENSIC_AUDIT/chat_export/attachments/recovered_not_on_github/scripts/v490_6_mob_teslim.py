#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V490 · 6 — MOBWARE ÇÖZÜLMÜŞ STRING TESLİMİ (kullanıcı kontrolü için).

Kaynaklar (ikisi de KANIT):
  A) runtime delta havuz (31 sayfa decryptor'ın kendi yazdıkları — 1870 string)
  B) unpacked DLL plaintext stringleri (decryptor sonrası dump)
Çıktı: download/COZULMUS_STRINGLER_MOBWARE_V490.md (kullanıcı incelemesi)
"""
import re
from collections import Counter

# ---------- A) runtime delta ----------
d = open('/home/z/my-project/scripts/v489_kanit/havuz_delta_1816.bin', 'rb').read()
delta_str = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[ -~]{4,}', d)]
print('delta string:', len(delta_str))

# ---------- B) unpacked dll ----------
dll = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
dll_str = [(m.start(), m.group().decode('ascii')) for m in re.finditer(rb'[ -~]{4,}', dll)]
print('dll string:', len(dll_str))

# Havuz (0x133000 RVA) içindekiler ayrı: delta dökümü RVA 0x133000 bazlı
HAVUZ_BAS = 0x133000
delta_str.sort()
# dll içindeki .data bölgesi stringleri (0x7e2400 raw ↔ RVA 0x133000)
DATA_RAW, DATA_SZ = 0x7e2400, 0x1ea00
havuz_dll = [(o, s) for o, s in dll_str if DATA_RAW <= o < DATA_RAW + DATA_SZ]
print('dll .data (havuz) string:', len(havuz_dll))

rap = []
rap.append('# ÇÖZÜLMÜŞ STRINGLER — MOBWARE V490 (2026-12-13)\n')
rap.append('## Kanıt durumu')
rap.append('- **Kaynak 1 (runtime):** decryptor 14:28:13\'te 31 sayfa .data\'yı yeniden yazdı '
           '(kalkan_1816.log A13 tur-1 kanıtı) — havuz_delta_1816.bin = plaintext\'in KENDİSİ.')
rap.append('- **Kaynak 2 (dosya):** metin2-mobware-v3.UNPACKED.dll — dump decryptor çalıştıktan SONRA alındı; '
           '.data plaintext (imagehlp.dll dosyada okunur).\n')
rap.append('## A) RUNTIME HAVUZU (delta) — decryptor\'ın yazdığı stringler')
rap.append(f'**{len(delta_str)} string** · RVA tabanı 0x133000\n')
rap.append('| RVA | String |')
rap.append('|---|---|')
for o, s in delta_str:
    s2 = s.replace('|', '\\|').replace('`', "'")
    rap.append(f'| 0x{HAVUZ_BAS+o:X} | `{s2[:90]}` |')

rap.append('\n## B) UNPACKED DLL .data HAVUZU — dosyadaki plaintext')
rap.append(f'**{len(havuz_dll)} string** · RVA tabanı 0x133000\n')
rap.append('| RVA | String |')
rap.append('|---|---|')
for o, s in havuz_dll:
    s2 = s.replace('|', '\\|').replace('`', "'")
    rap.append(f'| 0x{HAVUZ_BAS + (o - DATA_RAW):X} | `{s2[:90]}` |')

# dll genel stringleri (İngilizce + API adları) — kullanıcı kontrole
genel = [(o, s) for o, s in dll_str if not (DATA_RAW <= o < DATA_RAW + DATA_SZ)]
# yalnız 'ilginç' olanlar: harf oranına göre (süzgeç)
def ilginç(s):
    harf = sum(c.isalpha() or c == '_' for c in s)
    return harf / max(1, len(s)) > 0.6 and len(s) >= 5
g = [(o, s) for o, s in genel if ilginç(s)]
print('dll genel ilginç:', len(g))
rap.append(f'\n## C) UNPACKED DLL GENEL METİNLER ({len(g)} seçilmiş · {len(genel)} toplam)\n')
rap.append('| Dosya ofseti | String |')
rap.append('|---|---|')
for o, s in g[:1200]:
    s2 = s.replace('|', '\\|').replace('`', "'")
    rap.append(f'| 0x{o:X} | `{s2[:90]}` |')

aç = open('/home/z/my-project/download/COZULMUS_STRINGLER_MOBWARE_V490.md', 'w')
aç.write('\n'.join(rap))
print('yazıldı: COZULMUS_STRINGLER_MOBWARE_V490.md')

# Detours analizi kanıtı (V489 bulgusu devam)
hits = Counter()
for _, s in delta_str + dll_str:
    for kw in ['Detour', 'detour', 'imagehlp', 'Sym', 'Bind', 'Transact', 'Hook', 'D3D',
               'd3d9', 'EndScene', 'ImGui', 'imgui', 'metin', 'Metin', 'Aimbot', 'ESP',
               'Speed', 'Hack', 'Menu', 'menu']:
        if kw in s:
            hits[kw] += 1
print('\nanahtar isabet:', dict(hits.most_common(24)))
