# -*- coding: utf-8 -*-
# V493-a: Mobware UNPACKED DLL menü-string xref + gömülü PE taraması
import struct, sys

P = "/home/z/my-project/download/TEK_PROJE/work/binaries/metin2-mobware-v3.UNPACKED.dll"
d = open(P, "rb").read()
print("dosya:", len(d), "bayt")

# --- PE header parse ---
e_lfanew = struct.unpack_from("<I", d, 0x3C)[0]
assert d[e_lfanew:e_lfanew+4] == b"PE\0\0"
coff = e_lfanew + 4
machine, nsec, _, _, opt_size, chars = struct.unpack_from("<HHIIIH", d, coff)
opt = coff + 20
magic = struct.unpack_from("<H", d, opt)[0]
imgbase = struct.unpack_from("<I", d, opt + 28)[0]
sizeofimage = struct.unpack_from("<I", d, opt + 56)[0]
entry = struct.unpack_from("<I", d, opt + 16)[0]
print("machine=%x nsec=%d optmagic=%x ImageBase=%08X SizeOfImage=%08X EntryPoint=%08X" % (machine, nsec, magic, imgbase, sizeofimage, entry))

secs = []
so = opt + opt_size
for i in range(nsec):
    nm = d[so:so+8].rstrip(b"\0").decode("latin1")
    vsz, va, rsz, ro = struct.unpack_from("<IIII", d, so+8)
    secs.append((nm, va, vsz, ro, rsz))
    print("sec %-8s VA=%08X VSZ=%08X RAW=%08X RSZ=%08X" % (nm, imgbase+va, vsz, ro, rsz))
    so += 40

def off2rva(off):
    for nm, va, vsz, ro, rsz in secs:
        if ro <= off < ro + rsz:
            return va + (off - ro)
    return None

def rva2off(rva):
    for nm, va, vsz, ro, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return ro + (rva - va)
    return None

# --- 1) WaitHack Radius RVA dogrulama ---
i = d.find(b"WaitHack Radius")
rva = off2rva(i)
print("\n[1] 'WaitHack Radius' file-off=%X -> RVA=%08X -> VA=%08X (kullanici IDA: 0x1011EBD8)" % (i, rva, imgbase + rva))
for s in [b"Detector Radius", b"Show Npc", b"Show Ores", b"Show Monsters", b"Exploit Radius", b"Skill 1", b"Mob Filter"]:
    j = d.find(s)
    if j >= 0:
        r = off2rva(j)
        print("    %-20s off=%X RVA=%08X VA=%08X" % (s.decode(), j, r, imgbase + r))

# --- 2) KOD XREF taramasi: bu VA'larin little-endian goruntusu ---
targets = []
for s in [b"WaitHack Radius", b"Detector Radius", b"Show Npc", b"Show Ores", b"Show Stones",
          b"Show Bosses", b"Show Portals", b"Show Players", b"Show Monsters", b"Exploit Radius",
          b"Hit Mobs", b"Hit Players", b"Mob Filter", b"Skill 1", b"Safe Damage"]:
    j = d.find(s)
    if j >= 0:
        r = off2rva(j)
        va = imgbase + r
        targets.append((s.decode(), va))

print("\n[2] XREF taramasi (VA immediate'leri):")
text_secs = [(nm, va, vsz, ro, rsz) for nm, va, vsz, ro, rsz in secs if nm in (".text", ".vmp0", ".vmp1", ".rdata", ".data")]
for name, va in targets:
    pat = struct.pack("<I", va)
    hits = []
    start = 0
    while True:
        k = d.find(pat, start)
        if k < 0: break
        rva_hit = off2rva(k)
        secnm = "?"
        for nm, v, vsz, ro, rsz in secs:
            if ro <= k < ro + rsz: secnm = nm
        hits.append((k, rva_hit, secnm))
        start = k + 1
        if len(hits) > 12: break
    print("  %-18s VA=%08X -> %d xref:" % (name, va, len(hits)), ["off=%X rva=%08X(%s)" % h for h in hits[:6]])

# --- 3) Gomulu PE taramasi ---
print("\n[3] Gomulu PE/MZ taramasi:")
mz_hits = []
start = 0x400
while True:
    k = d.find(b"MZ", start)
    if k < 0: break
    try:
        lf = struct.unpack_from("<I", d, k+0x3C)[0]
        if 0 < lf < 0x400 and k + lf + 24 <= len(d) and d[k+lf:k+lf+4] == b"PE\0\0":
            mz_hits.append(k)
    except Exception: pass
    start = k + 2
print("  gecerli MZ+PE isaretleri:", [hex(h) for h in mz_hits[:20]], "toplam:", len(mz_hits))

# --- 4) DLL'nin import tablosu ---
print("\n[4] Import dizinini coz (UNPACKED):")
idata_rva = struct.unpack_from("<I", d, opt + 96 + 8)[0]  # imports dir (opt+96 data_dir[1])
k = rva2off(idata_rva)
while True:
    oft, ts, fc, namerva, fthunk = struct.unpack_from("<IIIII", d, k)
    if namerva == 0: break
    no = rva2off(namerva)
    dllname = d[no:d.find(b"\0", no)].decode("latin1")
    funcs = []
    to = rva2off(fthunk if fthunk else oft)
    while True:
        t = struct.unpack_from("<I", d, to)[0]
        if t == 0: break
        if t & 0x80000000:
            funcs.append("#%d" % (t & 0xFFFF))
        else:
            fo = rva2off(t)
            fn = d[fo+2:d.find(b"\0", fo+2)].decode("latin1")
            funcs.append(fn)
        to += 4
    print("  %-22s %d fonksiyon: %s" % (dllname, len(funcs), ", ".join(funcs[:8])))
    k += 20
