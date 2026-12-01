#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V375-1: MOBWARE bütünlük kontrol tablosunun tam rekonstrüksiyonu (offline).

Veri kaynakları (hepsi mevcut koşu artefaktları — yeni koşu YOK):
  - work/v374/mseg_eiplog.json : 197 prolog kaydı (EAX=start, EDX=len)  @0x10b51143
  - work/v374/mepi_eiplog.json : 197 epilog kaydı (EAX=end,  ECX=rawCRC) @0x106141e0
  - work/binaries/metin2-mobware-v3.dll : E-dizisi @RVA 0x6CF710 + segment baytları
Soru: hangi segmentin CRC'si hangi E[i] ile karşılaştırılıyor, deltalar ne?
"""
import json, struct, zlib, sys
import pefile

DLL = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
V374 = '/home/z/my-project/work/v374'
BASE = 0x10000000
E_RVA = 0x6CF710

pe = pefile.PE(DLL)
data = open(DLL, 'rb').read()

def rva2off(rva):
    for s in pe.sections:
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            off = s.PointerToRawData + (rva - s.VirtualAddress)
            if off < s.PointerToRawData + s.SizeOfRawData:
                return off
    return None

def sec_of(va):
    rva = va - BASE
    for s in pe.sections:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        if s.VirtualAddress <= rva < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return nm
    return '??'

def seg_bytes(start_va, ln):
    """Segmentin RUNTIME baytları = dosya baytları (IAT sayfası hariç — hash dışı)."""
    out = bytearray()
    for va in range(start_va, start_va + ln):
        off = rva2off(va - BASE)
        out.append(data[off] if off is not None else 0)
    return bytes(out)

def crc_raw(b):
    """VMP ham CRC: yansıtılmış CRC-32 adımı, init=0, final XOR yok."""
    return zlib.crc32(b, 0)

# --- E-dizisini dosyadan oku (geniş: 512 dword) ---
eoff = rva2off(E_RVA)
E = list(struct.unpack_from('<512I', data, eoff))
print(f"E-dizisi @RVA 0x{E_RVA:x} (dosya ofseti 0x{eoff:x}): ilk 48 dword")
for i in range(0, 48, 8):
    print('  ' + ' '.join(f'E[{i+j:3d}]={E[i+j]:08x}' for j in range(8)))

# --- prolog + epilog kayıtları ---
prog = json.load(open(f'{V374}/mseg_eiplog.json'))   # (insn, eip, EAX, EBX, ECX, EDX, ESI, EDI, EBP, ESP)
epi  = json.load(open(f'{V374}/mepi_eiplog.json'))
assert len(prog) == len(epi) == 197
segs = []
for p, e in zip(prog, epi):
    start, ln = int(p[2], 16), int(p[5], 16)
    end, raw  = int(e[2], 16), int(e[4], 16)
    assert start + ln == end, f"prolog/epilog uyumsuz: {start:#x}+{ln:#x} != {end:#x}"
    segs.append(dict(start=start, len=ln, end=end, raw=raw))

print(f"\n197 segment: toplam {sum(s['len'] for s in segs):,} bayt")
print(f"İlk 6 segment: " + '; '.join(f"#{i} {s['start']:#x}+{s['len']:#x} [{sec_of(s['start'])}]" for i, s in enumerate(segs[:6])))

# --- 1) Python CRC modeli doğrulaması (raw = zlib.crc32(b,0)) ---
mismatch_model = 0
for i, s in enumerate(segs):
    fc = crc_raw(seg_bytes(s['start'], s['len']))
    if fc != s['raw']:
        mismatch_model += 1
        if mismatch_model <= 5:
            print(f"  MODEL UYUŞMAZLIĞI seg#{i}: py={fc:08x} emul={s['raw']:08x}")
print(f"\n[1] CRC modeli: {197-mismatch_model}/197 segment birebir (dosya baytları == emülatör rawCRC)")

# --- 2) final CRC seti: final = not(raw) ---
for s in segs:
    s['final'] = s['raw'] ^ 0xFFFFFFFF

# --- 3) vAdd'de görülen hesaplanan taraflar hangi segmente ait? ---
gosterge = {
    'X1(check1)=0x2cbf9ddc': 0x2cbf9ddc,
    'X2(check2)=0x5bb8a33e': 0x5bb8a33e,
    'H3(check3)=0xc2b1f28c': 0xc2b1f28c,
    'chk4a=0xb5b6ba00':      0xb5b6ba00,
}
print("\n[3] Hesaplanan tarafların segment eşleşmesi (final=not(raw) üzerinden):")
for ad, v in gosterge.items():
    hit = [i for i, s in enumerate(segs) if s['final'] == v]
    hit2 = [i for i, s in enumerate(segs) if s['raw'] == v]
    print(f"  {ad}: final eşleşme={hit} raw eşleşme={hit2}")

# --- 4) E[i] ↔ segment eşleşmesi: -E[i] == final_j ? ---
print("\n[4] E[i] ↔ segment final CRC eşleşmeleri (ilk 64 E girişi):")
negE = [(-E[i]) & 0xFFFFFFFF for i in range(512)]
final2seg = {s['final']: i for i, s in enumerate(segs)}
raw2seg = {s['raw']: i for i, s in enumerate(segs)}
esit, farkli = [], []
for i in range(64):
    j = final2seg.get(negE[i])
    if j is not None:
        esit.append((i, j))
    else:
        farkli.append(i)
print(f"  birebir eşleşen (i→seg): {esit}")
print(f"  eşleşmeyen E[i]: {farkli}")

# --- 5) eşleşmeyenler için: -E[i] XOR final_j küçük mü? (yakınlık analizi) ---
print("\n[5] Eşleşmeyen E[i] için en yakın segment (XOR mesafesi):")
for i in farkli[:16]:
    best = min(range(197), key=lambda j: bin(negE[i] ^ segs[j]['final']).count('1'))
    d = negE[i] ^ segs[best]['final']
    ar = (negE[i] - segs[best]['final']) & 0xFFFFFFFF
    print(f"  E[{i:3d}]: -E={negE[i]:08x} en yakın seg#{best} final={segs[best]['final']:08x} "
          f"XOR={d:08x}({bin(d).count('1')}bit) ARİT=d{ar if ar < 0x80000000 else ar - 0x100000000:+d}")

# --- 6) tam kontrol: E[i] ↔ seg i (aynı endeks) deltası ---
print("\n[6] Aynı-endeks hipotezi: D_i = final_i + E_i (0 = geçer):")
D = []
for i in range(min(197, 512)):
    d = (segs[i]['final'] + E[i]) & 0xFFFFFFFF
    ds = d if d < 0x80000000 else d - 0x100000000
    D.append(ds)
nz = [(i, d) for i, d in enumerate(D) if d != 0]
print(f"  sıfır-olmayan delta sayısı: {len(nz)}/197")
print(f"  ilk 30 sıfır-olmayan: {[(i, hex(d & 0xFFFFFFFF) if d>=0 else hex(d)) for i, d in nz[:30]]}")

json.dump(dict(E_first512=[f'{x:08x}' for x in E],
               segments=[dict(idx=i, start=hex(s['start']), ln=s['len'], raw=f"{s['raw']:08x}",
                              final=f"{s['final']:08x}", sec=sec_of(s['start']),
                              D_sameidx=D[i]) for i, s in enumerate(segs)]),
          open('/home/z/my-project/work/v375/kontrol_tablosu.json', 'w'), indent=1)
print("\n→ work/v375/kontrol_tablosu.json yazıldı")
