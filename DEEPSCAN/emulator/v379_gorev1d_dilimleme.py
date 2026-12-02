#!/usr/bin/env python3
"""V379 Görev 1d: DÜZELTİLMİŞ ring-tabanlı boru hattı + SEMANTİK KÜMELEME.
Her yazar için: [esi güncelleme] → mov reg,[esi] (D yükle) → t=D^k (anahtar karışımı)
→ site-boru → delta → xor ebx (k) → add ebp/edi (VIP) → dispatch.
Hedef: 130 walk sitesinin gerçek boruları + semantik şekil kümelemesi
(VMProtect mutasyonu: aynı semantik × farklı adres hipotezini test)."""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
WALK_LO, WALK_HI = 128_055_000, 128_067_000

yazarlar = []
for i, (n, a, t) in enumerate(ring):
    if WALK_LO <= n <= WALK_HI:
        m = re.match(r'xor\s+ebx,\s*(\w+)$', t)
        if m:
            yazarlar.append((i, n, a, m.group(1)))
print(f"walk yazarları: {len(yazarlar)}, benzersiz site: {len(set(w[2] for w in yazarlar))}")

def parcala(t):
    mm = re.match(r'(\w+)\s+(.*)', t)
    if not mm: return None, []
    return mm.group(1), [p.strip() for p in mm.group(2).split(',')]

def tam_dilim(idx, reg):
    """Yazardan geriye: reg'i yazan talimatlar; xor reg,ebx görünce anahtar karışımı
    işaretle ve reg'in ÖNCEKİ değerini takip et (mov reg,[mem] yüklemesine kadar)."""
    boru = []          # (sıra, metin) — yürütme sırasına göre ters eklenir
    anahtar_karis = None
    kaynak_yuk = None
    esi_guncelle = None
    j = idx - 1
    hedef = reg
    for _ in range(80):
        if j < 0: return None
        n, a, t = ring[j]
        mn, par = parcala(t)
        if mn is None: j -= 1; continue
        if par and par[0] == hedef:
            if mn == 'mov' and len(par) >= 2 and par[1].startswith('dword ptr'):
                kaynak_yuk = (n, a, t)
                # bir adım daha geri: esi güncellemesi
                for jj in range(j-1, max(j-8, 0), -1):
                    n2, a2, t2 = ring[jj]
                    if re.match(r'(sub|add|lea)\s+esi\b', t2) or re.match(r'(dec|inc)\s+esi\b', t2):
                        esi_guncelle = (n2, a2, t2); break
                boru.reverse()
                return {'boru': boru, 'anahtar_karis': anahtar_karis,
                        'kaynak_yuk': kaynak_yuk, 'esi_guncelle': esi_guncelle}
            if mn == 'mov' and len(par) >= 2 and par[1] in ('ebx','esi','edi','ebp','eax','ecx','edx'):
                boru.append((n, t)); boru.reverse()
                return {'boru': boru, 'anahtar_karis': anahtar_karis,
                        'kaynak_yuk': ('reg-kopya', n, a, t), 'esi_guncelle': esi_guncelle}
            # reg,reg işlem — anahtar karışımı mu?
            if mn in ('xor','add','sub') and len(par) == 2 and par[1] == 'ebx':
                anahtar_karis = (n, a, t)
                # reg'in önceki değerini takip ETMEYE DEVAM (yükleme yukarıda)
            elif mn in ('rol','ror','shl','shr','sar','bswap','not','neg','inc','dec','rcl','rcr'):
                boru.append((n, t))
            elif mn in ('add','sub','xor','and','or') and len(par) == 2:
                boru.append((n, t))   # imm veya reg,reg (reg ise kaynak yukarıda aranır)
            elif mn == 'lea':
                boru.append((n, t))
                if '+' in par[1] or '-' in par[1]:
                    pass
            elif mn in ('movzx','movsx'):
                boru.append((n, t)); boru.reverse()
                return {'boru': boru, 'anahtar_karis': anahtar_karis,
                        'kaynak_yuk': ('uzatma', n, a, t), 'esi_guncelle': esi_guncelle}
            else:
                boru.append((n, t)); boru.reverse()
                return {'boru': boru, 'anahtar_karis': anahtar_karis,
                        'kaynak_yuk': (f'dur-{mn}', n, a, t), 'esi_guncelle': esi_guncelle}
        j -= 1
    boru.reverse()
    return {'boru': boru, 'anahtar_karis': anahtar_karis, 'kaynak_yuk': ('derinlik',), 'esi_guncelle': esi_guncelle}

# --- tüm yazarları dilimle ---
modeller = {}
for i, n, a, reg in yazarlar:
    if a in modeller:
        modeller[a]['adet'] += 1
        continue
    d = tam_dilim(i, reg)
    if d is None: continue
    d['reg'] = reg; d['adet'] = 1
    # VIP ilerletme
    vip = None; dispatch = None
    for j in range(i+1, min(i+8, len(ring))):
        mm = re.match(r'add\s+(ebp|edi),\s*(\w+)$', ring[j][2])
        if mm and not vip: vip = (ring[j][1], ring[j][2])
        if re.match(r'(push ebp|push edi|jmp\s+0x|push esi)', ring[j][2]) and not dispatch:
            dispatch = (ring[j][1], ring[j][2])
    d['vip'] = vip; d['dispatch'] = dispatch
    modeller[a] = d

print(f"modeli çıkarılan site: {len(modeller)}")

# --- semantik kümeleme: boru ŞEKLİ (op mnemonic dizisi + anahtar karışımı) ---
kumeler = defaultdict(list)
for a, m in modeller.items():
    sekil = tuple(re.sub(r'0x[0-9a-f]+', 'K', re.sub(r'\s+', '', t)).rstrip(',')
                  for _, t in m['boru'])
    anahtar = 'karışım' if m['anahtar_karis'] else 'düz'
    kumeler[(anahtar, sekil)].append(a)

print(f"\n=== SEMANTİK ŞEKİLLER: {len(kumeler)} küme ===")
for (anahtar, sekil), siteler in sorted(kumeler.items(), key=lambda kv: -len(kv[1])):
    vip_oran = sum(1 for a in siteler if modeller[a]['vip']) / len(siteler)
    print(f"\n[{anahtar}] {len(siteler)} site — VIP ilerletme %{vip_oran*100:.0f}")
    print(f"  şekil: {' ; '.join(sekil)[:150]}")
    print(f"  örnek: 0x{siteler[0]:08x}  kaynak={modeller[siteler[0]]['kaynak_yuk']}")
    print(f"         esi_gün={modeller[siteler[0]]['esi_guncelle']}  dispatch={modeller[siteler[0]]['dispatch']}")

json.dump({hex(a): {'adet': m['adet'], 'reg': m['reg'],
                    'boru': [t for _, t in m['boru']],
                    'anahtar_karis': m['anahtar_karis'][2] if m['anahtar_karis'] else None,
                    'kaynak_yuk': m['kaynak_yuk'][2] if isinstance(m['kaynak_yuk'], tuple) and len(m['kaynak_yuk'])>2 else str(m['kaynak_yuk']),
                    'esi_guncelle': m['esi_guncelle'][2] if m['esi_guncelle'] else None,
                    'vip': m['vip'][1] if m['vip'] else None,
                    'dispatch': m['dispatch'][1] if m['dispatch'] else None}
           for a, m in modeller.items()},
          open(f'{WORK}/v379/v379_walk_modeller_tam.json', 'w'), indent=1)
print(f"\n→ v379/v379_walk_modeller_tam.json")
