#!/usr/bin/env python3
"""V381-1b: MOTORU SABİT FAZA UYGULA — mega-çevrim (33,488 insn) saf-python koşusu.
Yöntem:
  - IV: kl[M-2] kaydından (EBP/EBX/ESI), EDI=ilk [edi] okuması, ESP=deneme
  - tohum: snapshot sayfası (8KB @0x2f6000) + write-log'un snapshot→insn0 arası yazmaları
  - motor yaması: EIP yığında ise img_read None → cpu.mem'den kod oku
  - doğrulama: motor yazar_log vs kl[M-1 : M+1096] (1097 kayıt, insn# dahil)
"""
import sys, json, struct
sys.path.insert(0, '/home/z/my-project/scripts')
import importlib.util
spec = importlib.util.spec_from_file_location('m', '/home/z/my-project/scripts/v380_motor.py')
m = importlib.util.module_from_spec(spec)
sys.modules['m'] = m
spec.loader.exec_module(m)   # __main__ bloğu çalışmaz (modül adı 'm')

CPU, calistir, img_read, md = m.CPU, m.calistir, m.img_read, m.md
M32 = m.M32
WORK = '/home/z/my-project/work'
BASE = 0x10000000

kl = json.load(open(f'{WORK}/v378/v378a_keylog.json'))
yo = json.load(open(f'{WORK}/v378/v378a_olay_yazma.json'))
kr = json.load(open(f'{WORK}/v378/v378a_kdf_reads.json'))
snap_idx = sorted(json.load(open(f'{WORK}/v378/v378a_snap_idx.json')), key=lambda s: s[0])

# ---- çevrim başı M: #126,779,526 (v381_1a) ----
M = None
for i, k in enumerate(kl):
    if k[0] == 126779526:
        M = i; break
assert M is not None and M >= 2
kOnce2 = kl[M-2]   # motor IV kaynağı
print(f'M={M} (#{kl[M][0]:,}), IV kaydı kl[M-2]=#{kOnce2[0]:,}: yazar={kOnce2[1]:#x} EBX={kOnce2[2]:#x} ESI={kOnce2[3]:#x} EBP={kOnce2[4]:#x}')

insn0 = kOnce2[0] + 1
# EIP: yazar talimatının hemen SONRASI (kod imajda — sabit fazda EBP dispatch hedefi değil)
ham0 = img_read(kOnce2[1], 16)
ins0 = next(md.disasm(ham0, kOnce2[1]))
EIP0 = ins0.address + ins0.size
print(f'yazar talimatı: {ins0.mnemonic} {ins0.op_str} @ {kOnce2[1]:#x} ({ins0.size} bayt) → EIP0={EIP0:#x}')
IV = {'ebp': kOnce2[4], 'ebx': kOnce2[2], 'esi': kOnce2[3],
      'edi': 0x10b86628, 'esp': 0x2f705c, 'eax': 0, 'ecx': 0, 'edx': 0,
      'insn0': insn0}
hedef = kl[M-1 : M+1096]   # motorun üretmesi gereken dilim
print(f'insn0 = #{insn0:,}, hedef dilim: {len(hedef)} kayıt (kl[M-1]=#{hedef[0][0]:,} → kl[M+1095]=#{hedef[-1][0]:,})')

# ---- tohum: snapshot + ara yazmalar ----
sInsn, sOfs, sSz = None, None, None
for s in snap_idx:
    if s[0] <= insn0: sInsn, sOfs, sSz = s
print(f'snapshot #{sInsn:,} (insn0 {insn0-sInsn:,} insn önce)')
snap = open(f'{WORK}/v378/v378a_snap.bin','rb').read()[sOfs:sOfs+sSz]

cpu = CPU()
for i, b in enumerate(snap):
    if b: cpu.mem[0x2f6000 + i] = b
ara_yazma = 0
for w in yo:
    if sInsn < w[0] < insn0:
        adr = int(w[1], 16); sz = w[2]; val = int(w[3], 16)
        for k2 in range(sz):
            cpu.mem[adr + k2] = (val >> (8*k2)) & 0xFF
        ara_yazma += 1
print(f'tohum: snapshot {sum(1 for b in snap if b)} nonzero bayt + {ara_yazma} ara yazma')

# ---- yazmaç IV ----
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = IV['ebp'], IV['ebx'], IV['esi'], IV['edi'], IV['esp']
cpu.R['eax'], cpu.R['ecx'], cpu.R['edx'] = 0, 0, 0
cpu.eip = EIP0
cpu._kl_last = IV['ebx']          # kl[M-2] sonrası ebx
insn_say = insn0

# ---- koşu (yığın kodu destekli) ----
def kod_oku(eip, cpu, n=16):
    ham = img_read(eip, n)
    if ham is not None: return ham
    return bytes(cpu.mem.get(eip + i, 0) for i in range(n))

maks_insn = insn0 + 40_000
hata = None
kod_yigin = 0
while insn_say < maks_insn and len(cpu.yazar_log) < len(hedef) + 8:
    ham = kod_oku(cpu.eip, cpu)
    if img_read(cpu.eip, 16) is None and any((cpu.eip+i) in cpu.mem for i in range(4)):
        kod_yigin += 1
    try:
        insn = next(md.disasm(ham, cpu.eip))
    except StopIteration:
        hata = f'disasm başarısız: {cpu.eip:#x} @ #{insn_say:,}'; break
    # kanca (v380 modeli)
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi, cpu.R['esi'], cpu.R['ebp']))
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    try:
        devam = calistir(cpu, insn)
    except ValueError as ex:
        hata = f'{ex} @ #{insn_say:,}'; break
    insn_say += 1
    cpu.insn = insn_say
    if not devam: cpu.eip = cpu.eip & M32
    else: cpu.eip = (insn.address + insn.size) & M32

print(f'\nKOŞU: {len(cpu.yazar_log)} yazar kaydı, insn #{insn_say:,}, son EIP {cpu.eip:#x}, yığın-kod talimatı: {kod_yigin}')
if hata: print('HATA:', hata)

# ---- karşılaştırma ----
eslesen = 0; ilk_fark = None
for j, (mo, hedef_k) in enumerate(zip(cpu.yazar_log, hedef)):
    if mo == hedef_k or (mo[2], mo[3], mo[4]) == (hedef_k[2], hedef_k[3], hedef_k[4]):
        eslesen += 1
    elif ilk_fark is None:
        ilk_fark = (j, mo, hedef_k)
print(f'\nKARŞILAŞTIRMA: {eslesen}/{min(len(cpu.yazar_log), len(hedef))} kayıt birebir (yeniEBX, ESI, EBP)')
if ilk_fark:
    j, mo, hedef_k = ilk_fark
    print(f'İLK FARK (hedef kayıt {j+1} = kl[M{j-1:+d}]):')
    print(f'  motor : yazar={mo[1]:#x} yeniEBX={mo[2]:#x} ESI={mo[3]:#x} EBP={mo[4]:#x} (#{mo[0]:,})')
    print(f'  keylog: yazar={hedef_k[1]:#x} yeniEBX={hedef_k[2]:#x} ESI={hedef_k[3]:#x} EBP={hedef_k[4]:#x} (#{hedef_k[0]:,})')
else:
    print('TAM EŞLEŞME!')
# ilk 3 ve son 3
print('\nmotor ilk 3:')
for mo in cpu.yazar_log[:3]: print(f'  yazar={mo[1]:#x} EBX={mo[2]:#x} ESI={mo[3]:#x} EBP={mo[4]:#x} (#{mo[0]:,})')
print('keylog ilk 3:')
for hk in hedef[:3]: print(f'  yazar={hk[1]:#x} EBX={hk[2]:#x} ESI={hk[3]:#x} EBP={hk[4]:#x} (#{hk[0]:,})')
print('motor son 3:')
for mo in cpu.yazar_log[-3:]: print(f'  yazar={mo[1]:#x} EBX={mo[2]:#x} ESI={mo[3]:#x} EBP={mo[4]:#x} (#{mo[0]:,})')
print('keylog son 3:')
for hk in hedef[-3:]: print(f'  yazar={hk[1]:#x} EBX={hk[2]:#x} ESI={hk[3]:#x} EBP={hk[4]:#x} (#{hk[0]:,})')

json.dump({'eslesen': eslesen, 'toplam': min(len(cpu.yazar_log), len(hedef)),
           'ilk_fark': ilk_fark, 'hata': hata},
          open('/home/z/my-project/work/v380/v381_1b_sonuc.json','w'))
