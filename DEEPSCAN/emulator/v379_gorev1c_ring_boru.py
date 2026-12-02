#!/usr/bin/env python3
"""V379 Görev 1c: RING-TABANLI GERÇEK BORU HATTI ÇIKARIMI (tiling hatasını ele verir).
v378b ring (#127,976,464-#128,096,463) walk fazını (zehir yürüyüşü) TAM kapsar.
Her `xor ebx,reg` yazarı için GERÇEK YÜRÜTÜLEN geri-veriakışı:
  yazar ← boru ← ... ← (mov reg,[mem] kaynak | anahtar karışımı | imm)
Çıktı: site → model(kaynak, anahtar_karis, boru, vip_ilerletme, dispatch)
Yöntem: Y98 (iz-tabanlı geri-veriakışı — tiling yerine ring)."""
import re, json
from collections import Counter, defaultdict

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF

def ring_oku(yol):
    kayit = []
    for l in open(yol, errors='replace'):
        m = re.match(r'#(\d+) (0x[0-9a-f]+): (.*)', l.strip())
        if m:
            kayit.append((int(m.group(1)), int(m.group(2), 16), m.group(3).strip()))
    return kayit

ring = ring_oku(f'{WORK}/v378/v378b_olay_ring.txt')
print(f"v378b ring: {len(ring)} talimat, #{ring[0][0]:,}-#{ring[-1][0]:,}")

# --- walk penceresi: EBX yazarlarının dağılımını bul ---
WALK_LO, WALK_HI = 128_055_000, 128_067_000   # walk + zehir doğumu
yazarlar = []
for i, (n, a, t) in enumerate(ring):
    if WALK_LO <= n <= WALK_HI:
        m = re.match(r'xor\s+ebx,\s*(\w+)$', t)
        if m:
            yazarlar.append((i, n, a, m.group(1), t))
print(f"\nwalk penceresinde xor ebx,reg yazarı: {len(yazarlar)} adet")
sayac = Counter((a, y[3] if (y:=t) else '') for i, n, a, r, t in yazarlar)
print(f"benzersiz (site,reg): {len(sayac)}")

# --- geri-veriakışı: delta reg'i yazan son talimatlardan boru çıkar ---
BORU_OPS = {'rol','ror','shl','shr','sar','bswap','not','neg','inc','dec',
            'add','sub','xor','and','or','imul','lea','rcl','rcr'}

def geri_akis(idx, reg, derinlik=60):
    """ring[idx] yazarı (xor ebx,reg); reg'i ÜRETEN gerçek zinciri geriye çıkar."""
    zincir = []
    j = idx - 1
    hedef = reg
    adim = 0
    while j >= 0 and adim < derinlik:
        n, a, t = ring[j]
        mm = re.match(r'(\w+)\s+(.*)', t)
        if not mm: 
            j -= 1; continue
        mn, ops = mm.group(1), mm.group(2)
        par = [p.strip() for p in ops.split(',')]
        # hedef reg'i yazıyor mu?
        yazar_mi = par and par[0] == hedef
        if yazar_mi:
            adim += 1
            zincir.append((n, a, t))
            if mn == 'mov' and par[1].startswith('dword ptr'):
                return zincir, 'kaynak-yuk', t
            if mn == 'mov' and par[1] in ('ebx','esi','edi','ebp','eax','ecx','edx'):
                return zincir, 'reg-kopya', t
            if mn in ('rol','ror','shl','shr','sar') and len(par)==2 and par[1]=='cl':
                return zincir, 'cl-rot', t
            if mn in ('add','sub','xor','and','or') and len(par)==2:
                src = par[1]
                if src.startswith('0x') or src.lstrip('-').isdigit():
                    return zincir, 'boru-son', t   # imm ile bitiyor — kaynak yukarıda ayrı
                hedef = src   # reg,reg → kaynağı takip et
            elif mn == 'lea':
                return zincir, 'lea-son', t
            elif mn in ('rol','ror','shl','shr','sar','bswap','not','neg','inc','dec','rcl','rcr'):
                pass  # tekli op — hedef aynı kalır (dönüşüm zinciri devam)
            else:
                return zincir, f'bilinmeyen-{mn}', t
        elif re.match(r'^(movzx|movsx)\s+' + hedef + r'\b', t) or \
             re.match(r'^pop\s+' + hedef + r'\b', t) or \
             re.match(r'^(xchg)\s+' + hedef + r'\b', t) or \
             re.match(r'^[a-z]+\s+.*,\s*' + hedef + r'\b', t) and mn not in ('cmp','test','push'):
            # hedef 2. operand → okundu (veri akışı devam edebilir) — geç
            pass
        j -= 1
    return zincir, 'derinlik-bitti', None

# her benzersiz site için model çıkar
site_model = {}
for i, n, a, reg, t in yazarlar[:400]:
    if a in site_model: 
        site_model[a]['adet'] += 1
        continue
    zincir, son, son_t = geri_akis(i, reg)
    model = {'reg': reg, 'yazar': t, 'adet': 1, 'zincir_uzun': len(zincir), 'son': son, 'son_t': son_t}
    # VIP ilerletme: yazardan sonraki 6 talimat içinde add ebp/add edi
    vip = None
    for j in range(i+1, min(i+7, len(ring))):
        mm = re.match(r'add\s+(ebp|edi),\s*(\w+)$', ring[j][2])
        if mm:
            vip = (ring[j][1], ring[j][2])
            break
    model['vip'] = vip
    site_model[a] = model

# --- rapor ---
print(f"\n=== WALK SİTE MODELLERİ ({len(site_model)} benzersiz site) ===")
son_dag = Counter(m['son'] for m in site_model.values())
print("son-tip dağılımı:", dict(son_dag))
vip_dag = Counter(('var' if m['vip'] else 'yok') for m in site_model.values())
print("VIP ilerletme:", dict(vip_dag))

# örnek: en sık 3 siteyi tam bas
print("\n--- en sık 3 site (tam yürütülen zincir) ---")
for a, m in sorted(site_model.items(), key=lambda kv: -kv[1]['adet'])[:3]:
    print(f"\nsite 0x{a:08x} ({m['adet']} kez): {m['yazar']}  vip={m['vip']}  son={m['son']}")
    zincir, _, _ = geri_akis([i for i, n2, a2, r, t2 in yazarlar if a2 == a][0], m['reg'])
    for n, a3, t in reversed(zincir):
        print(f"   #{n:,} 0x{a3:08x}: {t}")

json.dump({hex(a): m for a, m in site_model.items()},
          open(f'{WORK}/v379/v379_walk_site_modelleri.json', 'w'), indent=1)
print(f"\n→ v379/v379_walk_site_modelleri.json")
