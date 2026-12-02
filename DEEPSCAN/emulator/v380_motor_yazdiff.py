#!/usr/bin/env python3
"""Motor yazma günlüğü vs gerçek olay_yazma — İLK değer farkını bul."""
import importlib.util, json
spec = importlib.util.spec_from_file_location('motor', '/home/z/my-project/scripts/v380_motor.py')
motor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(motor)

yo = json.load(open('/home/z/my-project/work/v378/v378a_olay_okuma.json'))
yw = json.load(open('/home/z/my-project/work/v378/v378a_olay_yazma.json'))
hucre_ilk = {}
for insn, ad, v, e in yo:
    i = int(insn); a = int(ad, 16)
    if i >= 128050025 and 0x2f7058 <= a <= 0x2f710c and a not in hucre_ilk:
        hucre_ilk[a] = int(v, 16)

IV = {'ebp': 0x10bd2aab, 'ebx': 0xe9103b4b, 'esi': 0x10b87f42,
      'edi': 0x2f70fc, 'esp': 0x2f705c, 'eax': 0, 'ecx': 0, 'edx': 0,
      'insn0': 128050025}

# motorun kendi yazma günlüğü: CPU'ya yazma kancası eklemek yerine —
# bellek yazmalarını sarmalayarak izle
cpu = motor.CPU()
cpu.R['ebp'], cpu.R['ebx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'] = IV['ebp'], IV['ebx'], IV['esi'], IV['edi'], IV['esp']
for a, v in hucre_ilk.items(): cpu.mem_write(a, 4, v)
cpu.eip = IV['ebp']
insn_say = IV['insn0']

motor_yazmalar = []   # (insn, addr, boyut, deger, eip)
orijinal_mem_write = cpu.mem_write
def izleme_mem_write(addr, n, v):
    motor_yazmalar.append((insn_say, addr & 0xFFFFFFFF, n, v, cpu.eip))
    orijinal_mem_write(addr, n, v)
cpu.mem_write = izleme_mem_write

hata = None
for adim in range(6000):
    ham = motor.img_read(cpu.eip, 16)
    if ham is None:
        hata = f'EŞLENMEMİŞ {cpu.eip:#x} @ #{insn_say:,}'
        break
    insn = next(motor.md.disasm(ham, cpu.eip))
    ebx_simdi = cpu.R['ebx']
    if ebx_simdi != cpu._kl_last:
        if cpu._kl_last is not None:
            cpu.yazar_log.append((cpu._kl_prev[0], cpu._kl_prev[1], ebx_simdi, cpu.R['esi'], cpu.R['ebp']))
        cpu._kl_last = ebx_simdi
    cpu._kl_prev = (insn_say, cpu.eip)
    devam = motor.calistir(cpu, insn)
    insn_say += 1
    cpu.insn = insn_say
    if not devam: cpu.eip = cpu.eip & motor.M32
    else: cpu.eip = (insn.address + insn.size) & motor.M32
    if insn_say > 128054376: break

print(f'motor: {len(motor_yazmalar):,} yazma, hata: {hata}')
# gerçek yazmalar (aynı pencere): [insn, addr, sz, DEĞER, EIP]
gercek = [(int(i), int(a, 16), int(s), int(v, 16), int(e, 16)) for i, a, s, v, e in yw
          if 128050025 <= int(i) <= 128054376]
print(f'gerçek: {len(gercek):,} yazma')
# hizala: (insn, addr) anahtarlı — ilk farkı bul
gercek_idx = {}
for i, a, s, v, e in gercek:
    gercek_idx[(i, a)] = (s, v, e)
farklar = []
for i, a, s, v, e in motor_yazmalar:
    g = gercek_idx.get((i, a))
    if g is None:
        farklar.append((i, hex(a), 'YOK', f'motor sz={s} deger={v:#x} eip={e:#x}'))
    elif g[1] != v:
        farklar.append((i, hex(a), f'gerçek {g[1]:#x} (eip {g[2]:#x})', f'motor {v:#x} (eip {e:#x})'))
    if len(farklar) > 12: break
print(f'\nİLK FARKLAR ({len(farklar)}):')
for f in farklar[:12]:
    print(f'  #{f[0]:,} [{f[1]}]: gerçek={f[2]} | {f[3]}')
# gerçek olup motorun YAPMADIĞI yazmalar
motor_idx = {(i, a) for i, a, s, v, e in motor_yazmalar}
eksik = [(i, hex(a), hex(v), hex(e)) for i, a, s, v, e in gercek if (i, a) not in motor_idx][:8]
print(f'\nmotorun YAPMADIĞI gerçek yazmalar (ilk 8 / toplam {sum(1 for i,a,s,v,e in gercek if (i,a) not in motor_idx)}):')
for x in eksik:
    print(f'  #{x[0]:,} [{x[1]}] ← {x[2]} (eip {x[3]})')
