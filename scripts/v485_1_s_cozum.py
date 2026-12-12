#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
V485 · İş-1b — S-KUTUSU TAMAMLAMA: corpus-genel kısıt çözücü.
Model: havuz[i] = S(düzmetin[i]) ⊕ CYCLE[(i+φ_sayfa)%8]  (S: global, injektif, S(0)=0)
Yöntem:
  1) faz öncülleri: l2'deki 00-sayısı (padding kanıtı)
  2) çapa adayları: segment ↔ sözlük (kelime-içi bijeksiyon) — güven = uzunluk + 2×tekrar + faz-öncül
  3) çelişkisiz greedy kabul (çift yönlü injektivite) → S büyür
  4) S ile faz yeniden türetimi (sözlük-tam-eşleşme sayımı) → yeni çapalar → sabit nokta
  5) near-duplicate faz kısıtları ile kalan sayfalar
  6) TAM çözüm + kullanıcı 15 + kapsam raporu
"""
import re, json
from collections import defaultdict

CYCLE = bytes([0x32, 0x16, 0x14, 0x06, 0x22, 0x26, 0x34, 0x36])
DLLDATA = None

sf = json.load(open('/home/z/my-project/scripts/v485_0_sayfalar.json'))
data = open('/home/z/my-project/download/Singularity.vmp.UNPACKED.dll', 'rb').read()
SOZ_HAM = [s.decode() for s in re.findall(rb'[ -~]{4,}', data[0xaa4e00:0xaa6200])]
KOD = lambda w: ('?' in w) or (' 8B ' in w) or (' E8 ' in w) or (' 6A ' in w)
SOZ = sorted({w for w in SOZ_HAM if not KOD(w)})
SOZ_LEN = defaultdict(list)
for w in SOZ: SOZ_LEN[len(w)].append(w)

sayfalar = [dict(va=s['va'], xx=s['xx'], offs=s['offs'], pool_va=s['pool_va'],
                 pool=bytes.fromhex(s['pool'])) for s in sf['sayfalar']]
for s in sayfalar: s['poolbas'] = s['pool_va'] - s['offs'][0] if False else None
kull = json.load(open('/home/z/my-project/scripts/kullanici_stringleri.json'))

def l2faz(pool, f):
    return bytes(b ^ CYCLE[(i+f) % 8] for i, b in enumerate(pool))

def seg_bol(l2):
    return [x for x in re.split(b'\x00+', l2) if len(x) >= 3]

def ic_bijeksiyon(w, seg):
    """kelime-içi tekrar ↔ segment-içi tekrar, çift yönlü"""
    ileri, geri = {}, {}
    for c, b in zip(w, seg):
        ci, bi = ord(c), b
        if ci in ileri:
            if ileri[ci] != bi: return False
        elif bi in geri:
            return False
        else:
            ileri[ci] = bi; geri[bi] = ci
    return True

def tekrar_sayisi(w):
    return sum(v-1 for v in defaultdict(int, {c: w.count(c) for c in set(w)}).values() if v > 1) if False \
        else sum(1 for c in set(w) if w.count(c) > 1)

# ---------- 1) faz öncülleri ----------
for s in sayfalar:
    skorlar = [l2faz(s['pool'], f).count(0) for f in range(8)]
    s['fazskor'] = skorlar
    eniyi = max(skorlar); ikinci = sorted(skorlar)[-2]
    s['faz_oncul'] = skorlar.index(eniyi)
    s['faz_guven'] = (eniyi - ikinci) + (8 if eniyi >= 15 else 0)   # v481 ölçütü: skor>=15 güvenilir

# ---------- 2) çapa adayları ----------
adaylar = []
for s in sayfalar:
    for f in range(8):
        l2 = l2faz(s['pool'], f)
        for seg in seg_bol(l2):
            for w in SOZ_LEN.get(len(seg), []):
                if not ic_bijeksiyon(w, seg): continue
                tk = sum(1 for c in set(w) if w.count(c) > 1)
                bonus_faz = 3 if (f == s['faz_oncul'] and s['faz_guven'] >= 8) else 0
                # ofset-hizalama bonusu: segment başlangıcı bir string sınırında mı
                hizali = any(abs((seg_start := None) or 0) <= 2 for _ in [0]) if False else False
                guven = len(w) + 2*tk + bonus_faz
                adaylar.append((guven, s['va'], f, seg.hex(), w))
adaylar.sort(key=lambda a: -a[0])
print(f"[2] çapa adayı: {len(adaylar)} (en yüksek 15):")
for a in adaylar[:15]:
    print(f"    güven={a[0]:3d} sayfa={hex(a[1])} faz={a[2]} {a[3]} ↔ {a[4]!r}")

# ---------- 3) çelişkisiz greedy kabul ----------
S, Sr = {}, {}   # char->byte, byte->char
cetvel = []      # kabul edilen çapalar
def uyumlu(w, seg):
    for c, b in zip(w, seg):
        ci, bi = ord(c), b
        if ci in S and S[ci] != bi: return False
        if bi in Sr and Sr[bi] != ci: return False
    return True
def uygula(w, seg):
    for c, b in zip(w, seg):
        S[ord(c)] = b; Sr[b] = chr(ord(c))

RED = 0
for guven, va, f, seghex, w in adaylar:
    seg = bytes.fromhex(seghex)
    if uyumlu(w, seg):
        uygula(w, seg); cetvel.append((guven, va, f, seghex, w))
    else:
        RED += 1
print(f"[3] kabul: {len(cetvel)} · red: {RED}")
for c in cetvel[:25]:
    print(f"    ✓ güven={c[0]:3d} sayfa={hex(c[1])} faz={c[2]} {c[3]} ↔ {c[4]!r}")

# ---------- 4) sabit nokta: S ile faz türet + yeni çapalar ----------
def tam_eslesme_sayisi(l2):
    n = 0
    for seg in seg_bol(l2):
        if len(seg) not in SOZ_LEN: continue
        for w in SOZ_LEN[len(seg)]:
            if all((ord(c) in S and S[ord(c)] == b) for c, b in zip(w, seg)):
                n += 1; break
    return n

for tur in range(6):
    degisti = False
    for s in sayfalar:
        if 'faz' in s: continue
        eniyi = (-1, None)
        for f in range(8):
            l2 = l2faz(s['pool'], f)
            n = tam_eslesme_sayisi(l2)
            pad = s['fazskor'][f]
            sk = n*100 + pad
            if sk > eniyi[0]: eniyi = (sk, f)
        if eniyi[0] >= 100 or (eniyi[0] >= 15 and s['faz_guven'] < 8):
            s['faz'] = eniyi[1]; degisti = True
    # yeni çapalar: S-artık bilinen karakterlerle tam eşleşen sözlük kelimeleri
    for s in sayfalar:
        if 'faz' not in s: continue
        l2 = l2faz(s['pool'], s['faz'])
        for seg in seg_bol(l2):
            if len(seg) not in SOZ_LEN: continue
            for w in SOZ_LEN[len(seg)]:
                if not ic_bijeksiyon(w, seg): continue
                bilinen = sum(1 for c in w if ord(c) in S)
                if bilinen >= max(2, len(w)//2) and uyumlu(w, seg) and any(ord(c) not in S for c in w):
                    once = len(S); uygula(w, seg)
                    if len(S) > once:
                        cetvel.append((len(w)+2*sum(1 for c in set(w) if w.count(c)>1), s['va'], s['faz'], seg.hex(), w))
                        degisti = True
    if not degisti: break
print(f"[4] S büyüklüğü: {len(S)} · fazı türetilmiş sayfa: {sum(1 for s in sayfalar if 'faz' in s)}/112")

# ---------- 5) near-duplicate faz kısıtları ----------
# eş havuz-bloklu çiftler: φA - φB ≡ (pB - pA) mod 8  (p = havuz-göreli konum)
for tekrar in range(3):
    eklendi = 0
    for a in range(len(sayfalar)):
        A = sayfalar[a]
        if 'faz' in A: continue
        for b in range(len(sayfalar)):
            if a == b: continue
            B = sayfalar[b]
            if 'faz' not in B: continue
            pa, pb = A['pool'], B['pool']
            for d in range(-0x40, 0x41):
                x = pa if d >= 0 else pa[-d:]
                y = pb[d:] if d >= 0 else pb
                n = min(len(x), len(y))
                for k in range(0, max(0, n-12), 4):
                    if k+12 <= n and x[k:k+12] == y[k:k+12]:
                        # pA = k (A havuzunda), pB = k+d (B havuzunda, d>=0; d<0 → pB=k, pA=k-d)
                        pA, pB = (k, k+d) if d >= 0 else (k-d, k)
                        A['faz'] = (B['faz'] + pB - pA) % 8
                        A['faz_kaynak'] = f"yakın-ikiz {hex(B['va'])}"
                        eklendi += 1
                        break
                else: continue
                break
            else: continue
            break
    if not eklendi: break
print(f"[5] near-duplicate ile fazlanan sayfa: {sum(1 for s in sayfalar if 'faz' in s)}/112")

# ---------- 6) TAM ÇÖZÜM ----------
def coz(l2):
    out = []
    for b in l2:
        if b == 0: out.append('␀')
        elif b in Sr: out.append(Sr[b])
        else: out.append('□')
    return ''.join(out)

sayfa_cozumleri = []
tam_segment, top_segment = 0, 0
for s in sayfalar:
    if 'faz' not in s:
        sayfa_cozumleri.append({'va': s['va'], 'faz': None, 'coz': None}); continue
    l2 = l2faz(s['pool'], s['faz'])
    c = coz(l2)
    segs = seg_bol(l2)
    for seg in segs:
        top_segment += 1
        if len(seg) in SOZ_LEN:
            for w in SOZ_LEN[len(seg)]:
                if all((ord(ch) in S and S[ord(ch)] == bb) or (bb == 0 and ch == '\0') for ch, bb in zip(w.ljust(len(seg), '\0'), seg)):
                    tam_segment += 1; break
    sayfa_cozumleri.append({'va': s['va'], 'faz': s['faz'], 'l2': l2.hex(), 'coz': c})

print(f"[6] segment: {top_segment} · sözlük-tam-eşleşme: {tam_segment}")
print(f"    S: {len(S)} giriş — bilinmeyen l2 bayt değeri kalmış mı?")

# kullanıcı 15
print("\n=== KULLANICI 15 — NİHAİ ===")
kull_coz = []
for k in kull:
    va = k['va']
    hit = next((s for s in sayfalar if s['pool_va'] <= va < s['pool_va']+len(s['pool'])+8), None)
    if not hit or 'faz' not in hit:
        kull_coz.append({'va': hex(va), 'coz': None, 'not': 'sayfa/faz yok'}); continue
    rel = va - hit['pool_va']
    l2 = l2faz(hit['pool'], hit['faz'])
    seg = l2[rel:rel+k['uzunluk']]
    c = coz(seg)
    kull_coz.append({'va': hex(va), 'sayfa': hex(hit['va']), 'faz': hit['faz'], 'havuz': rel,
                     'sifreli': seg.hex(), 'coz': c})
    print(f"  {hex(va)} (sayfa {hex(hit['va'])} faz={hit['faz']} +{rel}): {seg.hex(' ')} → {c!r}")

json.dump({'S': {chr(k): v for k, v in S.items()},
           'cetvel': cetvel,
           'sayfa_cozumleri': sayfa_cozumleri,
           'kullanici_15': kull_coz,
           'istatistik': {'S_giris': len(S), 'segment': top_segment, 'tam_eslesme': tam_segment,
                          'fazli_sayfa': sum(1 for s in sayfalar if 'faz' in s)}},
          open('/home/z/my-project/scripts/v485_1_sonuc.json', 'w'), indent=1, ensure_ascii=False)
print("\nkaydedildi: v485_1_sonuc.json")
