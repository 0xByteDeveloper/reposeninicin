#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V457-3: KARAKTER KANALI SENTEZİ — DFG'nin çözülen anlamı.

V457-1/2 grafı sabit buldu; bu betik kanal hipotezini KANITLAR:
  1) 0x2f705c'nin turdaki 9. yazması = mesaj karakteri — 126 turda
     BİREBİR (koşunun KENDİ MessageBoxW metniyle — ozet.olay_metin);
  2) karakteri yazan handler (pencere atamasıyla): katman+giriş+eip;
  3) tur-sayacı hücreleri: ilk-yaz değeri t (0→125) — 6 hücre;
  4) dispatch kuyruğu 0x2f7058: yazma hacmi + handler-adres oranı;
  5) tur tabanı 0x10702ec6'nın 0x2f705c'ye tur-yazımı (#16).
Çıktı: work/v393/v457_3_karakter_kanali.json
"""
import bisect
import gzip
import json
import time
from collections import Counter

W = '/home/z/my-project/work/v393'
t0 = time.time()
L1_DISP, L2_DISP = 0x1056e150, 0x1074c9a0
BAS, SON = 123_230_564, 127_450_058

disp = []
with gzip.open(f'{W}/v445u1_tamiz.txt.gz', 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        eip = int(p[1], 16)
        if eip in (L1_DISP, L2_DISP):
            n = int(p[0])
            if BAS - 1000 <= n <= SON + 100000:
                disp.append((n, 'L1' if eip == L1_DISP else 'L2',
                             int(p[7] if eip == L1_DISP else p[6], 16)))
bolge = [d for d in disp if BAS <= d[0] <= SON]
n_dizi = [d[0] for d in bolge]
sp = disp[-1][0]


def pencere(insn):
    i = bisect.bisect_right(n_dizi, insn) - 1
    if i < 0:
        return None
    return i if insn <= (n_dizi[i + 1] if i + 1 < len(n_dizi) else sp) else None


def tur_of(i):
    return (i - 1) // 238 if i >= 1 else -1


yaz = json.load(open(f'{W}/v445u1_olay_yazma.json'))
i0 = bisect.bisect_left([r[0] for r in yaz], BAS)
i1 = bisect.bisect_right([r[0] for r in yaz], SON)
by = [r for r in yaz[i0:i1]]

# tur bazlı 0x2f705c dizileri
grup = {}
for r in by:
    if int(r[1], 16) != 0x2f705c:
        continue
    i = pencere(r[0])
    t = tur_of(i)
    if 0 <= t < 126:
        grup.setdefault(t, []).append(r)

ozet = json.load(open('/tmp/v445u1_ozet.json'))
BEKLENEN = ozet['olay_metin']
mesaj = ''.join(chr(int(grup[t][8][3], 16) & 0xff) for t in range(126)
                if t in grup and len(grup[t]) >= 9)
BIREBIR = mesaj == BEKLENEN
print(f'1) mesaj kanalı: {len(mesaj)} kr · BİREBİR={BIREBIR}')
assert BIREBIR, 'kanal birebir değil — dur'

# karakteri yazan handler
yazan = Counter()
eip_say = Counter()
for t in range(126):
    r = grup[t][8]
    i = pencere(r[0])
    d = bolge[i]
    yazan[(d[1], hex(d[2]))] += 1
    eip_say[int(r[4], 16)] += 1
print(f'2) yazar handler: {yazan.most_common(3)} · eip {eip_say.most_common(2)}')

# tur-sayacı hücreleri
sayac = {}
for cell in (0x2f708c, 0x2f70ec, 0x2f70f4, 0x2f70fe, 0x2f7106, 0x2f7088):
    g = {}
    for r in by:
        if int(r[1], 16) != cell:
            continue
        i = pencere(r[0])
        t = tur_of(i)
        if 0 <= t < 126:
            g.setdefault(t, []).append(int(r[3], 16))
    ts = sorted(g)
    ilk = [g[t][0] for t in ts]
    son = [g[t][-1] for t in ts]
    dogru_ilk = all(b - a == 1 for a, b in zip(ilk, ilk[1:])) and ilk[0] == (
        0 if cell != 0x2f7088 else 0x2f7f00)
    sayac[hex(cell)] = {
        'ilk_yaz_tur_basi': [hex(v) for v in ilk[:4]] + ['…'] + [hex(v) for v in ilk[-2:]],
        'son_yaz_tur_basi': [hex(v) for v in son[:4]] + ['…'] + [hex(v) for v in son[-2:]],
        'ardisil_t': dogru_ilk, 'tur': len(ts)}
    print(f'3) {hex(cell)}: ilk-yaz {hex(ilk[0])}→{hex(ilk[-1])} · ardışıl-t {dogru_ilk}')

# dispatch kuyruğu 0x2f7058
prog = json.load(open(f'{W}/v447_2c_tur_anatomisi.json'))
sozl = json.load(open(f'{W}/v447_1_sabit_sozlugu.json'))
tum = ({int(h['handler'], 16) for h in prog['vm_programi']} |
       {h['giris'] for h in sozl['sozluk_l1']} |
       {h['giris'] for h in sozl['sozluk_l2']})
kuyruk = [int(r[3], 16) for r in by if int(r[1], 16) == 0x2f7058]
icinde = sum(1 for v in kuyruk if v in tum)
print(f'4) 0x2f7058: {len(kuyruk):,} yazma · handler-değeri {icinde:,} '
      f'(%{100 * icinde / len(kuyruk):.1f})')

# tur tabanı yazımı (#16)
taban = [int(grup[t][15][3], 16) for t in range(126) if len(grup[t]) >= 16]
taban_sabit = all(v == 0x10702ec6 for v in taban)
print(f'5) tur tabanı #16: {len(taban)}/126 tur · hep 0x10702ec6={taban_sabit}')

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'kanal': {
        'hucre': '0x2f705c', 'yaz_sirasi': 9,
        'mesaj': mesaj, 'uzunluk': len(mesaj),
        'kaynak_metin': 'koşunun kendi MessageBoxW olayı (v445u1_ozet.olay_metin)',
        'birebir': BIREBIR},
    'karakter_yazani': {
        'katman': yazan.most_common(1)[0][0][0],
        'handler': yazan.most_common(1)[0][0][1],
        'tur_kapsam': f"{yazan.most_common(1)[0][1]}/126",
        'eip': hex(eip_say.most_common(1)[0][0])},
    'tur_sayaci_hucreleri': sayac,
    'dispatch_kuyrugu': {
        'hucre': '0x2f7058', 'yazma': len(kuyruk),
        'handler_deger_orani': round(100 * icinde / len(kuyruk), 1)},
    'tur_tabani_yazimi': {'yaz_sirasi': 16, 'deger': '0x10702ec6',
                          'tur': len(taban), 'sabit': taban_sabit},
}
json.dump(SONUC, open(f'{W}/v457_3_karakter_kanali.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'tamam ({time.time()-t0:.0f} sn) → v457_3_karakter_kanali.json')
