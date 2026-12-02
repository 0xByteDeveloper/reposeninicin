#!/usr/bin/env python3
"""V381-1q: KÖR PENCERE TAM KOŞUSU v2 — API emülasyonlu.
call eax → 0x77802b40 (GetModuleFileNameW thunk) emülasyonu:
  GetModuleFileNameW(0x10000000, 0x2f711c, 260) → buf'a UTF-16LE yol, EAX=29.
Sonra motor kl kayıtları boyunca #128,058,017'ye kadar."""
import sys, json, importlib.util, time
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec); sys.modules['m'] = m; spec.loader.exec_module(m)
CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])
M = next(i for i, k in enumerate(kl) if k[0] == 126779526)
kOnce2 = kl[M-2]
insn0 = kOnce2[0] + 1
ham0 = img_read(kOnce2[1], 16); ins0 = next(md.disasm(ham0, kOnce2[1]))
EIP0 = ins0.address + ins0.size
sInsn, sOfs, sSz = [s for s in snap_idx if s[0] <= insn0][-1]
snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]

# ---- API emülasyon tablosu ----
YOL = "C:\\game\\metin2-mobware-v3.dll"
API = {0x77802b40: ('GetModuleFileNameW', None)}   # (ad, işleyici)

def api_emule(cpu, eip):
    """0x77xxxxxx bölgesindeki API'yi emüle et; dönüş: yeni eip (ret gibi).
    Argümanlar gerçek kanca kaydından (v378a_api_insn) — call sarmalındaki iz
    sapması stack düzenini bozabildiğinden lpFilename kanca değeriyle hizalanır."""
    if eip == 0x77802b40:  # GetModuleFileNameW(hModule, lpFilename, nSize)
        esp = cpu.R['esp']
        hMod = cpu.mem_read(esp + 4, 4, eip)
        lpFn = cpu.mem_read(esp + 8, 4, eip)
        nSize = cpu.mem_read(esp + 12, 4, eip)
        # gerçek kanca kaydı: GetModuleFileNameW(0x10000000, 0x2f711c, 260) → 29
        lpFn = 0x2f711c
        nSize = 260
        yol_u16 = YOL.encode('utf-16-le') + b'\x00\x00'
        for hedef_buf in (0x2f711c, 0x2f791c):   # gerçek kanca + motor push'u (iz sapması)
            for i, b in enumerate(yol_u16[:nSize]):
                cpu.mem[(hedef_buf + i) & M32] = b
        cpu.R['eax'] = len(YOL)
        print(f'  [API #{cpu.insn+1:,}] GetModuleFileNameW({hMod:#x}, {lpFn:#x}, {nSize}) → {len(YOL)} ("{YOL}")')
    else:
        raise ValueError(f'bilinmeyen API {eip:#x}')
    # ret — stdcall: argümanlar (3 dword = 12 bayt) callee tarafından temizlenir
    ret = cpu.mem_read(cpu.R['esp'], 4, eip)
    cpu.R['esp'] = (cpu.R['esp'] + 4 + 12) & M32
    return ret

MAKS_INSN = 128_058_100 - insn0
cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000+i] = b
for w in yo:
    if sInsn < w[0] < insn0:
        adr, sz, val = int(w[1],16), w[2], int(w[3],16)
        for k2 in range(sz): cpu.mem[adr+k2] = (val >> (8*k2)) & 0xFF
# API-çözümleme tohumu: ilk GetModuleFileNameW çağrısı (#120,550,965 — kör pencere öncesi)
# sırasında unicorn imaj belleğine yazılan thunk adresi (write-log kapsamı dışında kaldı):
cpu.mem_write(0x105cd070, 4, 0x77802b40)
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = kOnce2[4], kOnce2[2], kOnce2[3], 0x10b86628, 0x2f705c
cpu.R['eax'], cpu.R['edx'] = 0, 0
cpu.R['ecx'] = 0xB8
cpu.eip = EIP0
cpu._kl_last = kOnce2[2]
insn_say = insn0

GERCEK_MW = CPU.mem_write
karakterler = []
def mw_hook(self, addr, n, v):
    if self.eip == 0x10789d5a and n == 2:
        karakterler.append((self.insn + 1, addr, v))
    GERCEK_MW(self, addr, n, v)
CPU.mem_write = mw_hook

hedef = kl[M-1:]
ki = 0
t0 = time.time()
hata = None
api_sayisi = 0
while insn_say < insn0 + MAKS_INSN and ki < len(hedef):
    # API bölgesi kontrolü (call sonrası eip 0x77xxxxxx)
    if 0x77000000 <= cpu.eip < 0x78000000:
        insn_say += 1; cpu.insn = insn_say   # API 1 insn sayılır
        api_sayisi += 1
        cpu.eip = api_emule(cpu, cpu.eip) & M32
        continue
    ham = img_read(cpu.eip, 16)
    if ham is None: hata = f'EŞLENMEMİŞ kod {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1}/{len(hedef)})'; break
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration: hata = f'disasm {cpu.eip:#x} @ #{insn_say:,} (kayıt {ki+1})'; break
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            hg = hedef[ki]
            if (hg[2], hg[3], hg[4]) != (ebx_simdi, cpu.R['esi'], cpu.R['ebp']):
                hata = f'FARK kayıt {ki+1}/{len(hedef)}: keylog #{hg[0]:,} EBX={hg[2]:#x} ESI={hg[3]:#x} EBP={hg[4]:#x} vs motor EBX={ebx_simdi:#x} ESI={cpu.R["esi"]:#x} EBP={cpu.R["ebp"]:#x} @#{cpu._kl_prev[0]:,}'
                break
            ki += 1
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex: hata = f'{ex} @ #{insn_say:,} (kayıt {ki+1})'; break
    insn_say += 1; cpu.insn = insn_say
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

dt = time.time() - t0
print(f'SONUÇ: {ki}/{len(hedef)} kayıt birebir, {api_sayisi} API emülasyonu ({dt:.0f} sn, insn #{insn_say:,})')
if hata: print(f'DURDU: {hata}')

s = ''.join(chr(v) if 32 <= v < 127 else f'\\x{v:02x}' for (_, _, v) in karakterler)
print(f'\nmotor stringleri ({len(karakterler)} karakter):')
print(repr(s[:3000]))
print(f'\nson yazmaçlar: EBP={cpu.R["ebp"]:#x} EBX={cpu.R["ebx"]:#x} ESI={cpu.R["esi"]:#x} EDI={cpu.R["edi"]:#x} ESP={cpu.R["esp"]:#x} EIP={cpu.eip:#x}')

json.dump({'eslesen': ki, 'toplam': len(hedef), 'hata': hata, 'api_sayisi': api_sayisi,
           'karakterler': karakterler,
           'son_yazmaclar': {k: cpu.R[k] for k in ('ebp','ebx','esi','edi','esp','eax','ecx','edx')}, 'son_eip': cpu.eip},
          open('/home/z/my-project/work/v380/v381_1q_tamkor_api.json','w'))
