#!/usr/bin/env python3
"""V498 — Yol A cerrahisi v3 (ÇAPA + FF15 BİRLEŞİK import dizini).
Keşif: yazarın mutasyonlu çağrıları .dumbass#2'deki VMP çözücü stub'larından
geçer; çözücüler 0x88d0xx çapa thunks'lerini (LoadLibraryA/GetProcAddress)
kullanır. Tarif:
  1) EP → 0x8a422 (mainCRTStartup; call __security_init_cookie@0x48a8e1;
     jmp __tmainCRTStartup@0x48a2a0 — 0xBB40E64E sabitiyle KANITLI)
  2) Subsystem → 2 (GUI)
  3) Yeni .idata: orijinal 24 çapa tanımlayıcısı (birebir kopya) + bizim
     10 FF15-slot tanımlayıcısı + sonlandırıcı → DD[1] burayı gösterir
  4) DD[12] → orijinal çapa IAT (0x88d000+0xf0)
Böylece: çapa thunks bağlanır (VMP çözücüler çalışır, mutasyonlu çağrılar
runtime'da çözülür) + temiz CRT kodunun 10 slotu YÜKLEME ANINDA bağlanır.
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
EP_RVA, SUBSYS = 0x8a422, 2
CAPA_DIR_RVA = 0x7328f8     # orijinal çapa import dizini (.dumbass#2)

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

# ---- 1) orijinal çapa tanımlayıcılarını oku ----
capa_raw = rva2raw(CAPA_DIR_RVA)
capa_descs = []
i = 0
while True:
    d = data[capa_raw+20*i:capa_raw+20*i+20]
    if d == b'\x00'*20:
        break
    capa_descs.append(bytes(d))
    i += 1
print(f'çapa tanımlayıcıları: {len(capa_descs)} adet')

# ---- 2) .idata bölümü ----
YENI_VA = 0x8a6000
YENI_RAW = (len(data) + 0x1ff) & ~0x1ff
YENI_BOYUT = 0x600
o = so + 40*nsec
data[o:o+8] = b'.idata\0\0'
struct.pack_into('<IIII', data, o+8, YENI_BOYUT, YENI_VA, YENI_BOYUT, YENI_RAW)
struct.pack_into('<I', data, o+36, 0x42000040)
struct.pack_into('<H', data, e+6, nsec+1)

blob = bytearray(YENI_BOYUT)
# önce bizim tanımlayıcılar (0x00'dan), sonra çapa kopyası, sonra sonlandırıcı
konum = 0x320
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

# OFT dizileri (bizim 10) @0x100
oft_rva = []
for i in range(len(SLOTLAR)):
    base = 0x2c0 + 8*i
    struct.pack_into('<II', blob, base, hint_rva[i], 0)
    oft_rva.append(YENI_VA + base)

# tanımlayıcılar: bizimkiler 0x00'dan
for i, (slot, dll, isim) in enumerate(SLOTLAR):
    struct.pack_into('<IIIII', blob, 20*i, oft_rva[i], 0, 0, dll_rva[dll], slot)
# çapa kopyaları
off = 20*len(SLOTLAR)
for d in capa_descs:
    blob[off:off+20] = d
    off += 20
# sonlandırıcı
blob[off:off+20] = b'\x00'*20
print(f'toplam tanımlayıcı: {len(SLOTLAR)} bizim + {len(capa_descs)} çapa + sonlandırıcı')

data += b'\x00' * (YENI_RAW - len(data))
data += blob

# ---- 3) slot ön-değerleri ----
for i, (slot, dll, isim) in enumerate(SLOTLAR):
    raw = rva2raw(slot)
    struct.pack_into('<I', data, raw, hint_rva[i])

# ---- 4) EP + Subsystem + DataDirectory ----
struct.pack_into('<I', data, e+24+16, EP_RVA)
struct.pack_into('<H', data, e+24+68, SUBSYS)
dd = e + 24 + 96
toplam_desc = len(SLOTLAR) + len(capa_descs)
struct.pack_into('<II', data, dd+8*1,  YENI_VA, 20*(toplam_desc+1))
struct.pack_into('<II', data, dd+8*12, 0x88d000, 0xf0)      # orijinal çapa IAT
struct.pack_into('<I', data, e+24+56, YENI_VA + YENI_BOYUT)

open(CIKTI, 'wb').write(bytes(data))
print(f'YAZILDI: {CIKTI} ({len(data)} B)')

# ---- doğrulama ----
import hashlib
d = open(CIKTI, 'rb').read()
blob_off = len(d) - YENI_BOYUT
print('--- doğrulama (ilk 5 + son 5 tanımlayıcı) ---')
for i in list(range(5)) + list(range(toplam_desc-4, toplam_desc+1)):
    oft, ts, fw, nm, ft = struct.unpack_from('<IIIII', d, blob_off+20*i)
    etiket = 'BİZİM' if i < len(SLOTLAR) else 'ÇAPA'
    if oft == 0 and nm == 0:
        print(f'  [{i}] SONLANDIRICI'); break
    if i < len(SLOTLAR):
        no = nm - YENI_VA + blob_off
        dll = d[no:d.find(b'\x00', no)].decode('latin1')
        to = oft - YENI_VA + blob_off
        t0 = struct.unpack_from('<I', d, to)[0]
        ho = t0 - YENI_VA + blob_off + 2
        fn = d[ho:d.find(b'\x00', ho)].decode('latin1')
        print(f'  [{i}] {etiket} {dll}!{fn} FT→0x{ft:x}')
    else:
        print(f'  [{i}] {etiket} OFT=0x{oft:x} Name=0x{nm:x} FT=0x{ft:x}')
print('SHA256:', hashlib.sha256(d).hexdigest())
