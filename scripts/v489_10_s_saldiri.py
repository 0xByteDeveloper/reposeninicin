#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V489 · 10 — S-KUTUSU TAM ÇÖZÜM SALDIRISI (x1).
Model (V488 kanıtı): şifreli[VA] = S(metin) ⊕ CYCLE[VA%8]; S(0)=0 bijeksiyon.
Yöntem:
  1) Alfabe çıpaları: 'abcdefghijklmnopqrstuvwxyz', 'A..Z', '0123456789',
     ' !\"#$...' tam-yazdırılabilir koşusu — 26+26+10+95 karakterli düzmetinler.
     Havuzda hizalanınca her karakter için S adayı üretir; bijeksiyon süzgeci.
  2) Sözlük: ImGui + hile arayüzü sözlüğü — çok geçerli (≥3 oy) adaylar.
  3) Yayılma: S büyüyünce segmentler yeniden çözülür; yeni görünen yapılarla
     (sayı/sözcük kalıpları) yeni adaylar.
Çıktı: v489_S_kutusu_tam.json + çözülmüş segmentler + kapsamı."""
import sys, os, json, struct
sys.path.insert(0, '/home/z/my-project/vmp394')
import string_sifre as ss
import pefile

UNP = '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll'
PEB = 0x10000000
CYCLE = ss.CYCLE

pe = pefile.PE(UNP)
data_rva = None
for s in pe.sections:
    if s.Name.decode().rstrip('\x00') == '.data':
        data_rva = s.VirtualAddress
        dd = pe.get_data(data_rva, min(s.Misc_VirtualSize, 0x600000))
        break
print(f'.data RVA={data_rva:#x}, {len(dd)} bayt')

sayfalar = ss.sayfa_ayristir(dd, (0, ss.AILE_PENCERESI))
print(f'{len(sayfalar)} sayfa (tablo) bulundu')

# segmentler: (VA, bytes) — offs aralıkları
segments = []
for syf in sayfalar:
    pool_off = syf['pool_off']
    offs = [0] + syf['offs']
    for a, b in zip(offs, offs[1:]):
        seg = syf['pool'][a:b]
        if len(seg) >= 2:
            segments.append((PEB + 0x17A000 + pool_off + a, seg))
print(f'{len(segments)} segment')

# kanıtlı 9 çift (V488 raporu — yeni model S değerleri)
S = {ord('%'): 0x16, ord('s'): 0x34, ord(','): 0x20, ord(' '): 0x21,
     ord('.'): 0x0A, ord('0'): 0x0B, ord('f'): 0x37, ord('p'): 0x24, ord('x'): 0x03}
S[0] = 0
KANITLI = set(S.keys())

def anahtar(va, c):
    return c ^ CYCLE[va % 8]

# --- 1) ALFABE ÇIPALARI ---
def cipa_ara(cipa, min_uzun=8):
    """cipa'yı tüm segmentlere hizala; çelişkisiz S-adayları üret (oylarla)."""
    oylar = {}   # plain -> {key: [konumlar]}
    L = len(cipa)
    for va, seg in segments:
        for st in range(0, len(seg) - L + 1):
            aday = {}
            bozuk = False
            for i, ch in enumerate(cipa):
                va_i = va + st + i
                if st + i >= len(seg): break
                c = seg[st + i]
                k = anahtar(va_i, c)
                p = ch
                if p in S:
                    if S[p] != k: bozuk = True; break
                else:
                    if p in aday:
                        if aday[p] != k: bozuk = True; break
                    else:
                        aday[p] = k
            if not bozuk and len(aday) >= min_uzun:
                for p, k in aday.items():
                    oylar.setdefault(p, {}).setdefault(k, []).append(va + st)
    return oylar

alfabe_cipalari = [
    b'abcdefghijklmnopqrstuvwxyz',
    b'ABCDEFGHIJKLMNOPQRSTUVWXYZ',
    b'0123456789',
    b' !"#$%&\'()*+,-./0123456789:;<=>?@',
]
tum_oylar = {}
for cipa in alfabe_cipalari:
    o = cipa_ara(cipa)
    for p, d in o.items():
        for k, konumlar in d.items():
            tum_oylar.setdefault(p, {}).setdefault(k, []).extend(konumlar)

# --- 2) SÖZLÜK ---
SOZLUK = [w.encode() for w in [
    'Speed', 'speed', 'Hack', 'hack', 'Player', 'player', 'Mob', 'mob', 'Item', 'item',
    'metin', 'metin2', 'Metin', 'Singular', 'Singularity', 'Distance', 'Auto', 'Attack',
    'Wallhack', 'wallhack', 'Time', 'ESP', 'Box', 'Line', 'Menu', 'menu', 'pmenu', 'Form',
    'Save', 'Load', 'Config', 'config', 'Aim', 'Aimbot', 'fov', 'Fov', 'FOV', 'Ping',
    'FPS', 'fps', 'Hotkey', 'Active', 'Passive', 'Level', 'Yang', 'HP', 'SP', 'EXP',
    'Damage', 'Critical', 'Speed Hack', 'Movement', 'Movement Speed', 'Attack Speed',
    'Cooldown', 'ON', 'OFF', 'On', 'Off', 'on', 'off', 'Open', 'Close', 'Window',
    'Color', 'Green', 'Red', 'Blue', 'White', 'Black', 'Yellow', 'Pink', 'Purple',
    'Enabled', 'Disabled', 'Name', 'name', 'Value', 'value', 'Text', 'text', 'Title',
    'Key', 'key', 'Button', 'Check', 'Slider', 'Combo', 'Tab', 'Page', 'Main', 'Settings',
    'settings', 'Language', 'English', 'Turkish', 'German', 'Version', 'version',
    'Author', 'Update', 'Date', 'Time', 'Server', 'Channel', 'Char', 'Bot', 'Pet',
    'Pickup', 'Fishing', 'Hack', 'Cheat', 'Sine', 'Online', 'Offline', 'Status',
    'Level', 'Exp', 'Gold', 'Money', 'Range', 'Radius', 'Angle', 'Height', 'Width',
    'X', 'Y', 'Z', 'px', 'pt', 'ms', 's', 'm', 'km', 'MB', 'KB', 'B',
]]
def sozluk_oyla():
    oylar = {}
    for va, seg in segments:
        for st in range(len(seg) - 2):
            for w in SOZLUK:
                L = len(w)
                if st + L > len(seg): continue
                aday = {}
                bozuk = False
                for i in range(L):
                    va_i = va + st + i
                    c = seg[st + i]
                    k = anahtar(va_i, c)
                    p = w[i]
                    if p in S:
                        if S[p] != k: bozuk = True; break
                    else:
                        if p in aday and aday[p] != k: bozuk = True; break
                        aday[p] = k
                if not bozuk and len(aday) >= 3:
                    for p, k in aday.items():
                        oylar.setdefault(p, {}).setdefault(k, []).append(va + st)
    return oylar
soz_oylar = sozluk_oyla()
for p, d in soz_oylar.items():
    for k, konumlar in d.items():
        tum_oylar.setdefault(p, {}).setdefault(k, []).extend(konumlar)

# --- 3) OYLARI BIYEKSİYON İLE KABUL ---
print('\n--- oy tablosu (en güçlü adaylar) ---')
kabul = dict(S)
adaylar_sirali = []
for p, d in tum_oylar.items():
    if p in S: continue
    en_iyi = max(d.items(), key=lambda kv: len(set(kv[1])))
    adaylar_sirali.append((len(set(en_iyi[1])), p, en_iyi[0]))
adaylar_sirali.sort(reverse=True)
kullanilan_degerler = set(S.values())
for oy, p, k in adaylar_sirali:
    if oy < 2: continue          # en az 2 BAĞIMSIZ konum
    if p in kabul or k in kullanilan_degerler: continue
    kabul[p] = k
    kullanilan_degerler.add(k)
    print(f'  kabul: {chr(p)!r} → {k:#04x} ({oy} bağımsız konum)')

print(f'\nS boyutu: {len(kabul)} / 256')
ters = {v: k for k, v in kabul.items()}
assert len(ters) == len(kabul), 'bijeksiyon bozuldu!'

# --- 4) SEGMENTLERİ ÇÖZ ---
def coz(va, seg):
    out = []
    for i, c in enumerate(seg):
        k = anahtar(va + i, c)
        out.append(ters.get(k, -1))
    return out

cozumlu = []
bilinen_oran = 0
toplam_kar = 0
for va, seg in segments:
    c = coz(va, seg)
    cozumlu.append((va, seg, c))
    toplam_kar += len(seg)
    bilinen_oran += sum(1 for b in c if b != -1)

print(f'karakter kapsamı: {bilinen_oran}/{toplam_kar} = %{100*bilinen_oran/toplam_kar:.1f}')

# --- 5) rapor ---
rap = []
rap.append('# ÇÖZÜLMÜŞ STRINGLER — V489 (2026-12-13)\n')
rap.append('## Model (V488 kanıtı, V489 doğrulaması)')
rap.append('`şifreli[VA] = S(metin) ⊕ CYCLE[VA%8]` · CYCLE=32 16 14 06 22 26 34 36 · S(0)=0\n')
rap.append(f'## S-kutusu: {len(kabul)} çift (9 kanıtlı + {len(kabul)-10} yeni aday — oy/bijeksiyon süzgeçli)')
rap.append('Kanıtlı 9: % s , boşluk . 0 f p x (V488 çıpaları: \'%s, %.0fpx\' ×2 faz-hizalı)\n')
rap.append('## Segmentler (500 hedef — çözülen işaretli)\n')
goster = 0
for va, seg, c in cozumlu:
    metin = ''.join(chr(b) if 0x20 <= b < 0x7F else '·' for b in c)
    oran = sum(1 for b in c if b != -1)
    if oran >= 3 or len(c) >= 3:
        goster += 1
        rap.append(f'- `0x{va:X}` ({len(c)} bayt, çözülme {100*oran/max(1,len(c)):.0f}%): `{metin[:80]}`')
rap.append(f'\nToplam gösterilen: {goster} segment')
open('/home/z/my-project/download/COZULMUS_STRINGLER_SINGULARITY_V489.md', 'w').write('\n'.join(rap))
json.dump({str(k): v for k, v in kabul.items()}, open('/home/z/my-project/scripts/v489_S_kutusu_tam.json', 'w'), indent=1)
print('COZULMUS_STRINGLER_SINGULARITY_V489.md + v489_S_kutusu_tam.json yazıldı')
print('\n--- ÖRNEK ÇÖZÜMLER ---')
for va, seg, c in cozumlu[:60]:
    metin = ''.join(chr(b) if 0x20 <= b < 0x7F else '·' for b in c)
    if sum(1 for b in c if b != -1) >= 2:
        print(f'0x{va:X}: {metin[:70]!r}')
