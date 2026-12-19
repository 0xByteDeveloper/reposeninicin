#!/usr/bin/env python3
"""V498 — Yol A cerrahisi v2 (OFT hatası düzeltildi).
OFT artık gerçek thunk DİZİSİ: [hint_rva, 0]; her slot'a FT[0] başlangıç
değeri olarak hint_rva yazılır (yükleyici çözüp üzerine yazar).
EP = 0x29da (WinMainCRTStartup ikiz stub'ı → __tmainCRTStartup 0x4025a6).
"""
import struct

KAYNAK = '/home/z/my-project/work/unp/loader.UNPACKED.exe'
CIKTI  = '/home/z/my-project/work/unp/loader.OEP.exe'

SLOTLAR = [
    (0x8f034, 'KERNEL32.dll',  'QueryPerformanceCounter'),
    (0x8f138, 'msvcp140.dll',  '_Mtx_lock'),
    (0x8f148, 'msvcp140.dll',  '_Mtx_unlock'),
    (0x8f2b4, 'USER32.dll',    'ScreenToClient'),
    (0x8f2c8, 'USER32.dll',    'MessageBoxA'),
    (0x8f3c4, 'WS2_32.dll',    'send'),
    (0x8f3e4, 'ucrtbase.dll',  'strtol'),
    (0x8f3fc, 'ucrtbase.dll',  'free'),
    (0x8f454, 'ucrtbase.dll',  '_errno'),
    (0x8f51c, 'ucrtbase.dll',  'strncpy'),
]
EP_RVA, SUBSYS = 0x29da, 2

data = bytearray(open(KAYNAK, 'rb').read())
e = struct.unpack_from('<I', data, 0x3c)[0]
nsec = struct.unpack_from('<H', data, e+6)[0]
opthdrsz = struct.unpack_from('<H', data, e+20)[0]
so = e + 24 + opthdrsz
secs = []
for i in range(nsec):
    o = so + 40*i
    vs, va, rs, rp = struct.unpack_from('<IIII', data, o+8)
    secs.append((va, vs, rp, rs))

def rva2raw(rva):
    for va, vs, rp, rs in secs:
        if va <= rva < va+vs and rva-va < rs:
            return rp + (rva-va)
    return None

# ---- 1) EP + Subsystem ----
struct.pack_into('<I', data, e+24+16, EP_RVA)
struct.pack_into('<H', data, e+24+68, SUBSYS)

# ---- 2) .idata bölümü ----
YENI_VA   = 0x8a6000
YENI_RAW  = (len(data) + 0x1ff) & ~0x1ff
YENI_BOYUT = 0x600
o = so + 40*nsec
data[o:o+8] = b'.idata\0\0'
struct.pack_into('<IIII', data, o+8, YENI_BOYUT, YENI_VA, YENI_BOYUT, YENI_RAW)
struct.pack_into('<I', data, o+36, 0x42000040)
struct.pack_into('<H', data, e+6, nsec+1)

blob = bytearray(YENI_BOYUT)
konum = 0x180                    # isim/hint alanı

dll_rva, hint_rva = {}, []
def yaz(s, hint=False):
    global konum
    d = (b'\x00\x00' if hint else b'') + s.encode() + b'\x00'
    blob[konum:konum+len(d)] = d
    rva = YENI_VA + konum
    konum = (konum + len(d) + 1) & ~1
    return rva
for slot, dll, isim in SLOTLAR:
    if dll not in dll_rva:
        dll_rva[dll] = yaz(dll)
    hint_rva.append(yaz(isim, hint=True))

# OFT thunk dizileri: [hint_rva, 0] — 0x100'den (tanımlayıcılar 0x00-0xDC)
oft_rva = []
for i in range(len(SLOTLAR)):
    base = 0x100 + 8*i
    struct.pack_into('<II', blob, base, hint_rva[i], 0)
    oft_rva.append(YENI_VA + base)

# tanımlayıcılar 0x00'dan
for i, (slot, dll, isim) in enumerate(SLOTLAR):
    struct.pack_into('<IIIII', blob, 20*i, oft_rva[i], 0, 0, dll_rva[dll], slot)
struct.pack_into('<20s', blob, 20*len(SLOTLAR), b'\x00'*20)

data += b'\x00' * (YENI_RAW - len(data))
data += blob

# ---- 3) slot ön-değerleri (FT[0] = hint_rva) ----
for i, (slot, dll, isim) in enumerate(SLOTLAR):
    raw = rva2raw(slot)
    struct.pack_into('<I', data, raw, hint_rva[i])

# ---- 4) DataDirectory ----
dd = e + 24 + 96
struct.pack_into('<II', data, dd+8*1,  YENI_VA, 20*(len(SLOTLAR)+1))
struct.pack_into('<II', data, dd+8*12, 0x8f034, 0x4ec)
struct.pack_into('<I', data, e+24+56, YENI_VA + YENI_BOYUT)

open(CIKTI, 'wb').write(bytes(data))
print(f'YAZILDI: {CIKTI} ({len(data)} B) — EP 0x{EP_RVA:x}, subsys {SUBSYS}')

# ---- 5) doğrulama: mini import okuyucu ----
d = open(CIKTI, 'rb').read()
ek = struct.unpack_from('<I', d, 0x3c)[0]
impr = struct.unpack_from('<I', d, ek+24+96+8)[0]
print(f'import dir RVA 0x{impr:x} — doğrulama:')
raw_base = impr - YENI_VA + (len(d) - YENI_BOYUT)  # blob başlangıcı
# blob dosya konumu: veri ekinden
blob_off = None
for va, vs, rp, rs in []:
    pass
# .idata raw = dosya sonundan 0x600
blob_off = len(d) - YENI_BOYUT
for i in range(len(SLOTLAR)+1):
    oft, ts, fw, nm, ft = struct.unpack_from('<IIIII', d, blob_off+20*i)
    if oft == 0 and nm == 0:
        print(f'  [sonlandırıcı @ {i}] OK'); break
    no = nm - YENI_VA + blob_off
    dll = d[no:d.find(b'\0', no)].decode('latin1')
    to = oft - YENI_VA + blob_off
    t0 = struct.unpack_from('<I', d, to)[0]
    ho = t0 - YENI_VA + blob_off + 2
    fn = d[ho:d.find(b'\0', ho)].decode()
    # slot değeri
    slot_raw = rva2raw(ft)
    slot_val = struct.unpack_from('<I', d, slot_raw)[0]
    print(f'  {dll:16s} {fn:26s} FT 0x{ft:x} (slot={hex(slot_val)}) {"OK" if slot_val==t0 else "SLOT HATALI!"}')
EOF_GUARD = None
