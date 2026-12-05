#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V409-1f: MOB SVM TAM PROGRAM REKONSTRÜKSİYONU (Görev 1 — ana motor).

Girdi: work/v390/v409k1_izp_iz.json (400k kayıt, insn 400k-800k — TÜM 22
akış-segmenti + VM→CRC köprüsü) + akış haritası (1e çıktısı).

Çıktılar:
  (1) olay akışı (XOR/ANAHTAR/ESI/VM_YAZIN/CRC_GERI_OKU) — v409k1 izinden;
  (2) segment-segment program tablosu: her (bayt,dword) çifti = adım
      (slot, taşınan değer, EBP konumu, yazım hedefi);
  (3) SLOT ROL TABLOSU: 16 slot'a yazılan değerlerin profili (provenance);
  (4) EBP ÇERÇEVESİ soy haritası: hangi konum ne aldı (değer/CRC/adres);
  (5) VM→CRC köprüsü: son akış sonrası kayıt/slot durumu.
"""
import json
import struct
from collections import Counter, defaultdict
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

UP = '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'
BASE = 0x10000000
data = open(UP, 'rb').read()
pe_off = struct.unpack('<I', data[0x3c:0x40])[0]
nsec = struct.unpack('<H', data[pe_off+6:pe_off+8])[0]
opt_size = struct.unpack('<H', data[pe_off+0x14:pe_off+0x16])[0]
sec0 = pe_off + 0x18 + opt_size
secs = []
for i in range(nsec):
    o = sec0 + i*40
    vsz, va, rsz, ro = struct.unpack('<IIII', data[o+8:o+24])
    secs.append((va, vsz, ro, rsz))

def va2off(va):
    rva = va - BASE
    for sva, vsz, ro, rsz in secs:
        if sva <= rva < sva + max(vsz, rsz):
            return ro + (rva - sva)
    return None

md = Cs(CS_ARCH_X86, CS_MODE_32)
_cache = {}

def talimat(eip):
    if eip in _cache:
        return _cache[eip]
    off = va2off(eip)
    r = None
    if off is not None:
        try:
            insn = next(md.disasm(data[off:off+16], eip))
            r = (insn.mnemonic, insn.op_str)
        except StopIteration:
            r = None
    _cache[eip] = r
    return r

iz = json.load(open('/home/z/my-project/work/v390/v409k1_izp_iz.json'))
kayitlar = [(int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]) for r in iz]
print(f"iz kaydı: {len(kayitlar)} · insn {kayitlar[0][0]:,}-{kayitlar[-1][0]:,}")

# --- olay çıkarımı (v408_1f genişletilmiş) ---
olaylar = []
for i in range(len(kayitlar) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = kayitlar[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t
    osz = o.replace(' ', '')
    nx = kayitlar[i + 1]
    if m == 'xor' and osz in ('ecx,ebx', 'eax,ebx', 'edx,ebx', 'al,bl'):
        hedef = o.split(',')[0].strip()
        eski = {'ecx': ecx, 'eax': eax, 'edx': edx, 'al': eax & 0xFF}[hedef]
        yeni = {'ecx': nx[4], 'eax': nx[2], 'edx': nx[5],
                'al': nx[2] & 0xFF}[hedef]
        olaylar.append(dict(insn=insn, eip=eip, tip='XOR', hedef=hedef,
                            ebx_ani=ebx, eski=eski, decoded=yeni))
    elif m == 'xor' and osz in ('ebx,ecx', 'ebx,eax', 'ebx,edx', 'bl,al'):
        olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR_GUNCELLE',
                            ebx_once=ebx, ebx_sonra=nx[3]))
    elif m == 'add' and osz in ('esi,ecx', 'esi,eax', 'esi,edx'):
        olaylar.append(dict(insn=insn, eip=eip, tip='ESI_ILERLE',
                            esi_once=esi, esi_sonra=nx[6]))
    elif m == 'mov' and osz.startswith('dwordptr[ebp],'):
        olaylar.append(dict(insn=insn, eip=eip, tip='EBP_YAZ',
                            ebp=ebp, hedef=o, deger=nx[5]))
    elif m == 'mov' and osz.startswith('dwordptr[esp') and ',edx' in osz:
        olaylar.append(dict(insn=insn, eip=eip, tip='SLOT_YAZ',
                            hedef=o, slot_reg_eax=nx[2], deger=nx[5],
                            esp=esp, eax_oncesi=eax))
    elif m == 'mov' and osz in ('edx,dwordptr[ebp]',):
        olaylar.append(dict(insn=insn, eip=eip, tip='EBP_OKU',
                            ebp=ebp, okunan=nx[5]))
print(f"olay: {len(olaylar)} · {Counter(o['tip'] for o in olaylar)}")

# --- adımları kur: bayt-XOR (al) → ... → ESI_ILERLE kapanış ---
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'XOR' and o['hedef'] == 'al':
        if cur:
            adimlar.append(cur)
        cur = dict(insn_bayt=o['insn'], dec_bayt=o['decoded'], ebx_bayt=o['ebx_ani'])
    elif cur is None:
        continue
    elif t == 'XOR':
        cur['dec_dword'] = o['decoded']
        cur['insn_dword'] = o['insn']
        cur['ebx_dword'] = o['ebx_ani']
    elif t == 'ANAHTAR_GUNCELLE':
        cur.setdefault('anahtar_dx', []).append(o['ebx_once'] ^ o['ebx_sonra'])
    elif t == 'ESI_ILERLE':
        cur['esi_delta'] = (o['esi_sonra'] - o['esi_once']) & 0xFFFFFFFF
        cur['esi_yeni'] = o['esi_sonra']
        adimlar.append(cur)
        cur = None
    elif t == 'EBP_YAZ':
        cur.setdefault('ebp_yaz', []).append((o['ebp'], o['deger']))
    elif t == 'EBP_OKU':
        cur.setdefault('ebp_oku', []).append((o['ebp'], o['okunan']))
    elif t == 'SLOT_YAZ':
        cur.setdefault('slot_yaz', []).append((o['slot_reg_eax'], o['deger']))
if cur:
    adimlar.append(cur)
print(f"rekonstrükte adım: {len(adimlar)}")

# --- SLOT YAZIMLARI: slot numarası = eax/4 ---
slot_yazimlari = []
for i, a in enumerate(adimlar):
    for eax, deger in a.get('slot_yaz', []):
        slot = eax // 4 if eax % 4 == 0 and eax < 64 else None
        slot_yazimlari.append(dict(adim=i, insn=a['insn_bayt'], slot=slot,
                                   eax=eax, deger=deger))
print(f"slot yazımı: {len(slot_yazimlari)} · slot'lu: "
      f"{sum(1 for s in slot_yazimlari if s['slot'] is not None)}")

# --- SLOT PROFİLİ: her slot'a giden değerler ---
slot_profili = defaultdict(list)
for s in slot_yazimlari:
    if s['slot'] is not None:
        slot_profili[s['slot']].append(s['deger'])
print('\n=== SLOT ROL TABLOSU (16 slot) ===')
for slot in sorted(slot_profili):
    vs = slot_profili[slot]
    c = Counter(vs)
    prof = []
    for v, n in c.most_common(4):
        etiket = ('İMAJ' if 0x10000000 <= v < 0x10c03000 else
                  ('YIĞIN' if 0x2f0000 <= v < 0x300000 else
                   ('küçük' if v < 0x10000 else 'değer')))
        prof.append(f"0x{v:x}×{n}({etiket})")
    print(f"  slot {slot:>2}: {len(vs):>3} yazım · {' · '.join(prof[:4])}")

# --- EBP ÇERÇEVESİ SOYU ---
ebp_yaz = [(a['insn_bayt'], pos, deger) for a in adimlar
           for pos, deger in a.get('ebp_yaz', [])]
ebp_oku = [(a['insn_bayt'], pos, deger) for a in adimlar
           for pos, deger in a.get('ebp_oku', [])]
print(f"\nEBP-yaz: {len(ebp_yaz)} · EBP-oku: {len(ebp_oku)}")
poz_yaz = defaultdict(list)
for insn, pos, deger in ebp_yaz:
    poz_yaz[pos].append((insn, deger))
print('=== EBP ÇERÇEVESİ KONUM TABLOSU (yazılan) ===')
for pos in sorted(poz_yaz):
    vs = poz_yaz[pos]
    ornek = ' · '.join(f"0x{d:x}@#{i:,}" for i, d in vs[:3])
    print(f"  [0x{pos:08x}] ×{len(vs)}: {ornek}")

# --- segment haritasıyla birleştir: hangi adım hangi akışta ---
akis_sinirlar = [  # (baş_insn, ad, son) — 1e çıktısından MOB
    (400037, 0x105732b3, 'S0'), (406084, 0x106ea6ae, 'S1a'),
    (409907, 0x105a4fac, 'S2'), (415041, 0x105a526e, 'S2b'),
    (416914, 0x105af508, 'S3'), (421053, 0x106ea6ae, 'S1b'),
    (424876, 0x10b8bfda, 'S4'), (430001, 0x10b8c29c, 'S4b'),
    (431862, 0x10b533a5, 'S5'), (437612, 0x10bd2b8c, 'S6a'),
    (441441, 0x10b87143, 'S7'), (448552, 0x10608ca7, 'S8'),
    (451458, 0x10bd2b8c, 'S6b'), (455286, 0x106f7bdc, 'S9'),
    (459676, 0x106b0549, 'S10'), (463496, 0x106de63c, 'S11'),
    (469472, 0x10741188, 'S12a'), (473294, 0x10bc3152, 'S13'),
    (521131, 0x10bc3525, 'S13b'), (533684, 0x105d1319, 'S14'),
    (537930, 0x10741188, 'S12b'), (541750, 0x106f0ae8, 'S15'),
]
def segment_bul(insn):
    ad = None
    for bas, a, isim in akis_sinirlar:
        if insn >= bas:
            ad = (isim, a)
    return ad

print('\n=== SEGMENT BAZLI ADIM DAĞILIMI ===')
seg_adim = defaultdict(list)
for a in adimlar:
    seg = segment_bul(a['insn_bayt'])
    if seg:
        seg_adim[seg[0]].append(a)
for (isim,) in [(s,) for s in seg_adim]:
    adl = seg_adim[isim]
    slotlar = [s['slot'] for a in adl for s in
               [dict(slot=(sx // 4 if sx % 4 == 0 and sx < 64 else None))
                for sx, dv in a.get('slot_yaz', [])] if s['slot'] is not None]
    print(f"  {isim:<5} adım={len(adl):>3} · slot-yazım={len(slotlar):>3} "
          f"· slotlar={dict(Counter(slotlar))}")

# --- VM→CRC köprüsü: son akış (S15) sonu + CRC başlangıcı (#556,660+) ---
print('\n=== VM→CRC KÖPRÜSÜ (S15 sonu, #556,6xx) ===')
son = [k for k in kayitlar if 556500 <= k[0] <= 556760]
for k in son[:36]:
    t = talimat(k[1])
    ts = f"{t[0]} {t[1]}" if t else '???'
    print(f"  #{k[0]:,} 0x{k[1]:08x} {ts:<28} eax=0x{k[2]:08x} ebx=0x{k[3]:08x} "
          f"ecx=0x{k[4]:08x} edx=0x{k[5]:08x} esi=0x{k[6]:08x} edi=0x{k[7]:08x} "
          f"ebp=0x{k[8]:08x}")

json.dump(dict(
    adimlar=adimlar,
    slot_yazimlari=slot_yazimlari,
    ebp_yaz=ebp_yaz, ebp_oku=ebp_oku,
), open('/home/z/my-project/work/v390/v409_svm_tam_program.json', 'w'),
    default=lambda x: hex(x) if isinstance(x, int) else x)
print('\n→ work/v390/v409_svm_tam_program.json')
