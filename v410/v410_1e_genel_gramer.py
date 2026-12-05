#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V410-1e — LEHÇE-Bağımsız SVM ADIM ÇIKARICISI (genel gramer)
================================================================
V409-1f grameri yalnız ana lehçeyi (xor eax,ebx / add esi) yakaladı;
S0/S5/S14 (+S3/S8'in eksikleri) KAYIPTI. Bu betik genel sinyallerle
çalışır — YAZMAÇ-ROL DÖNÜŞÜMÜNE BAĞIMSIZ:
  · ANAHTAR-GÜNCELLEME: `xor ebx,REG` / `xor bl,REG8` → REG değeri =
    ÇÖZÜLMÜŞ değer (tüm 17 formül ailesinde ortak: çözülen değer anahtara
    XOR'lanır). 8-bit = bayt-adımı, 32-bit = dword-adımı.
  · SLOT-YAZIMI: `mov dword ptr [esp + REG], REG2` → slot = REG/4.
  · İLERLEME: `add {esi,edi}, REG` + `jmp {esi,edi}` → zincir-dispatch.
  · ÇERÇEVE: `mov REG, [ebp|esi]` (geri-oku) / `mov [ebp|esi], REG` (yaz).
Doğrulama: ana lehçe segmentlerinde V409'un 1.103 adımıyla birebir
eşleşmeli (yerleşik test). Çıktı: v410_1e_tam_program.json"""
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
# kayıt: [insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp] (hex string)
K = []
for r in iz:
    K.append((int(r[0]), int(r[1], 16), *[int(x, 16) for x in r[2:]]))
print(f"iz: {len(K)} kayıt · insn {K[0][0]:,}-{K[-1][0]:,}")

REG_ADI = {2: 'eax', 3: 'ebx', 4: 'ecx', 5: 'edx', 6: 'esi', 7: 'edi', 8: 'ebp', 9: 'esp'}

# --- genel olay çıkarımı ---
olaylar = []
for i in range(len(K) - 1):
    insn, eip, eax, ebx, ecx, edx, esi, edi, ebp, esp = K[i]
    t = talimat(eip)
    if not t:
        continue
    m, o = t
    osz = o.replace(' ', '')
    # ANAHTAR-GÜNCELLEME (genel): xor ebx,REG (32) veya xor bl,REG8 (8)
    if m == 'xor':
        if osz.startswith('ebx,'):
            src = osz[4:]
            val = {'eax': eax, 'ecx': ecx, 'edx': edx, 'esi': esi, 'edi': edi}.get(src)
            if val is not None:
                olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR32', cozumlu=val, src=src))
        elif osz.startswith('bl,'):
            src = osz[3:]
            val = {'al': eax & 0xFF, 'cl': ecx & 0xFF, 'dl': edx & 0xFF}.get(src)
            if val is not None:
                olaylar.append(dict(insn=insn, eip=eip, tip='ANAHTAR8', cozumlu=val, src=src))
        # DECODE-xor: xor REG,ebx / xor REG8,bl (çözüm ara-adımı — kayda gerek yok,
        # anahtar-güncellemesi nihai çözülmüş değeri taşır)
    elif m == 'mov' and osz.startswith('dwordptr[esp+'):
        # mov [esp+REG], REG2  veya  [esp+0x..] — slot yazımı
        try:
            kapat = osz.index(']')
            hedef = osz[:kapat+1]
            kaynak = osz[kapat+2:]
            # [esp+edx] biçimi
            idx_reg = None
            if '+edx]' in hedef: idx_reg = edx
            elif '+eax]' in hedef: idx_reg = eax
            elif '+ecx]' in hedef: idx_reg = ecx
            elif '+edi]' in hedef: idx_reg = edi
            elif '+esi]' in hedef: idx_reg = esi
            elif '+ebp]' in hedef: idx_reg = ebp
            if idx_reg is not None and kaynak in ('edx', 'eax', 'ecx', 'esi', 'edi', 'ebx'):
                olaylar.append(dict(insn=insn, eip=eip, tip='SLOT',
                                    indeks=idx_reg, kaynak=kaynak))
        except ValueError:
            pass
    elif m == 'add' and (osz.startswith('esi,') or osz.startswith('edi,')):
        hedef = osz[:3]
        src = osz[4:]
        val = {'eax': eax, 'ecx': ecx, 'edx': edx, 'esi': esi, 'edi': edi}.get(src)
        if val is not None:
            olaylar.append(dict(insn=insn, eip=eip, tip='ILERLE', hedef=hedef,
                                miktar=val, src=src))
    elif m == 'mov' and osz in ('edx,dwordptr[ebp]', 'ecx,dwordptr[ebp]',
                                'eax,dwordptr[ebp]', 'edx,dwordptr[esi]',
                                'ecx,dwordptr[esi]', 'eax,dwordptr[esi]',
                                'ecx,dwordptr[edi]', 'eax,dwordptr[edi]'):
        olaylar.append(dict(insn=insn, eip=eip, tip='CERCEVE_OKU', kaynak=osz))
    elif m == 'mov' and (osz.startswith('dwordptr[ebp],') or osz.startswith('dwordptr[esi],')):
        olaylar.append(dict(insn=insn, eip=eip, tip='CERCEVE_YAZ', hedef=osz))

print(f"olaylar: {len(olaylar)} · {Counter(o['tip'] for o in olaylar)}")

# --- adımları kur: ANAHTAR8 (bayt) → [SLOT] → ANAHTAR32 (dword) → [ILERLE] ---
adimlar = []
cur = None
for o in olaylar:
    t = o['tip']
    if t == 'ANAHTAR8':
        if cur:
            adimlar.append(cur)
        cur = dict(insn_bayt=o['insn'], dec_bayt=o['cozumlu'], eip=o['eip'],
                   kaynak8=o['src'])
    elif cur is None:
        continue
    elif t == 'SLOT':
        cur.setdefault('slot_yaz', []).append((o['indeks'], o['kaynak'], o['eip']))
    elif t == 'ANAHTAR32':
        cur['dec_dword'] = o['cozumlu']
        cur['insn_dword'] = o['insn']
        cur['kaynak32'] = o['src']
    elif t == 'ILERLE':
        cur['ilerleme'] = (o['hedef'], o['miktar'])
        adimlar.append(cur)
        cur = None
    elif t == 'CERCEVE_OKU':
        cur.setdefault('cerceve_oku', []).append((o['kaynak'], o['insn']))
    elif t == 'CERCEVE_YAZ':
        cur.setdefault('cerceve_yaz', []).append((o['hedef'], o['insn']))
if cur:
    adimlar.append(cur)
print(f"genel gramerle adım: {len(adimlar)}")

# --- doğrulama: ana lehçe segmentleri V409'la eşleşiyor mu? ---
eski = json.load(open('/home/z/my-project/download/v409_mob_svm_programi.json'))['adimlar']
har = json.load(open('/home/z/my-project/download/v409_akis_haritasi.json'))
def parz(s):
    s = s.replace('#', '').replace(',', '')
    if '(' in s: s = s.split('(')[0]
    lo, hi = s.split('-')
    return int(lo), int(hi)
segs = {}
for m_ in har['mob_segmentler']:
    lo, hi = parz(m_['insn'])
    segs[m_['ad']] = (lo, hi)

print('\n=== DOĞRULAMA (ana lehçe segmentleri) ===')
toplam_eski = 0
for ad in ['S1a', 'S2', 'S2b', 'S4', 'S4b', 'S6a', 'S6b', 'S7', 'S9', 'S10', 'S11', 'S12a', 'S12b', 'S13', 'S13b', 'S15']:
    lo, hi = segs[ad]
    eski_adim = [a for a in eski if lo <= a['insn_bayt'] <= hi]
    yeni_adim = [a for a in adimlar if lo <= a['insn_bayt'] <= hi]
    toplam_eski += len(eski_adim)
    durum = 'EŞİT' if len(eski_adim) == len(yeni_adim) else f'eski={len(eski_adim)} yeni={len(yeni_adim)}'
    print(f"  {ad:5s}: {durum}")

# --- eksik segmentlerin adımları ---
print('\n=== EKSİK SEGMENTLER (S0/S5/S14/S3/S8) — genel gramerle ===')
for ad in ['S0', 'S5', 'S14', 'S3', 'S8']:
    lo, hi = segs[ad]
    yeni = [a for a in adimlar if lo <= a['insn_bayt'] <= hi]
    slotlar = [(s[0] // 4) for a in yeni for s in a.get('slot_yaz', []) if s[0] % 4 == 0 and s[0] < 64]
    print(f"  {ad:4s}: {len(yeni)} adım · slot-yazım={len(slotlar)} · slotlar={dict(Counter(slotlar))}")
    # bayt değerleri (dec_bayt → slot×4)
    baytlar = Counter(a['dec_bayt'] for a in yeni)
    print(f"        dec_bayt dağılımı (ilk 10): {baytlar.most_common(10)}")

# --- tüm akışın tam adım tablosu: segment-segment özet ---
print('\n=== TAM FAZ ÖZETİ (22 segment, genel gramer) ===')
ozet = {}
for ad, (lo, hi) in sorted(segs.items(), key=lambda x: x[1][0]):
    yeni = [a for a in adimlar if lo <= a['insn_bayt'] <= hi]
    slotlar = [s for a in yeni for s in a.get('slot_yaz', []) if s[0] % 4 == 0 and s[0] < 64]
    ozet[ad] = dict(adim=len(yeni), slot_yazim=len(slotlar),
                    slotlar=sorted(set(s[0] // 4 for s in slotlar)))
    print(f"  {ad:5s} adım={len(yeni):>3} slotYaz={len(slotlar):>3}")

json.dump(dict(adimlar=adimlar, ozet=ozet),
          open('/home/z/my-project/work/v392/v410_1e_tam_program.json', 'w'),
          default=lambda x: hex(x) if isinstance(x, int) else x)
print('\n→ work/v392/v410_1e_tam_program.json')
