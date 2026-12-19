#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V443-3: YENİ FAZ — b197 sonrası yürüyüş-sonu fazının ilk karakterizasyonu.
V443-1 bulgusu: b197 komitinden (+39.494)'den sonra b198 yürüyüşü YOK —
+39,494 zincir kanunu b116'dan beri İLK KEZ kırıldı. Ardından 6 far-jmp
(0xEA) segment geçişi (geçiş=6 · atlanan-seg=6 · ~2,116M sayılmayan
talimat) ve yeni bir faz. Bu betik:
  1) 6 geçiş döngüsünün izden profilini çıkarır (devam EIP dizileri);
  2) yürüyüş-sonrası fazın EIP histogramını üretir (hangi döngüler);
  3) B=0x00000000 sentinel olayının bağlamını çözer;
  4) son EIP 0x106c2047 (mov [esi],edx) çevresini kaydeder.
Çıktı: v443_3_yeni_faz.json
"""
import json
import struct
import time
from collections import Counter
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v443u1_tamiz.txt'
M32 = 0xFFFFFFFF
t0 = time.time()

D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll', 'rb').read()
pe = struct.unpack_from('<I', D, 0x3c)[0]
nsec = struct.unpack_from('<H', D, pe + 6)[0]
opt = struct.unpack_from('<H', D, pe + 20)[0]
BOL = []
for i in range(nsec):
    o = pe + 24 + opt + i * 40
    vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
    BOL.append((va, vsz, rsz, rp))
ILK = min(b[0] for b in BOL)
md = Cs(CS_ARCH_X86, CS_MODE_32)


def va2off(a):
    img = a - 0x10000000
    if img < ILK:
        return img
    for sva, vsz, rsz, rp in BOL:
        if sva <= img < sva + max(vsz, rsz):
            if img - sva < rsz:
                return rp + (img - sva)
    return None


def coz(a, n=1):
    o = va2off(a)
    if o is None:
        return ['(imge-dışı)'] * n
    out = []
    for i in md.disasm(D[o:o + 15 * n], a):
        out.append(f'{i.mnemonic} {i.op_str}')
        if len(out) >= n:
            break
    return out


GECISLER = [
    (120_851_633, 121_342_076, 0x1074e9be),
    (121_402_530, 121_943_582, 0x1057fa50),
    (121_992_086, 122_658_639, 0x106b3586),
    (122_706_977, 122_944_374, 0x10bc6d50),
    (122_968_926, 123_058_657, 0x10bc6d50),
    (123_085_723, 123_176_074, 0x106fa116),
]
B197_KOMIT = 120_489_888

# ---- 1-2) tek geçiş: geçiş dizileri + yürüyüş-sonrası histogram ----
print('1) geçiş döngüleri + 2) faz histogramı (tek geçiş)...')
gecis_ilk = {r: [] for _, r, _ in GECISLER}
hist = Counter()
son_satirlar = []
n_iz = 0
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 2:
            continue
        n = int(p[0])
        n_iz += 1
        eip = int(p[1], 16)
        if n > B197_KOMIT:
            hist[eip] += 1
        if n in gecis_ilk and len(gecis_ilk[n]) < 14:
            gecis_ilk[n].append((eip, line.rstrip('\n')))
        if n_iz > 21_699_980:   # son ~20 satır
            son_satirlar.append(line.rstrip('\n'))
print(f'   iz {n_iz:,} satır · yürüyüş-sonrası talimat '
      f'{sum(hist.values()):,} · tekil EIP {len(hist):,} '
      f'({time.time()-t0:.0f} sn)')

print('\n1) GEÇİŞ DÖNGÜLERİ (devam eden ilk talimatlar):')
gecis_kayit = []
for lo, r, _ in GECISLER:
    satirlar = []
    for eip_t, line_t in gecis_ilk[r]:
        p = line_t.split()
        satirlar.append({'insn': int(p[0]), 'eip': hex(eip_t),
                         'komut': coz(eip_t)[0]})
    gecis_kayit.append({'atlama_öncesi': lo, 'devam': r,
                        'ilk_talimatlar': satirlar})
    print(f"  {lo:,} → {r:,}:")
    for s in satirlar[:6]:
        print(f"    @{s['insn']:,} {s['eip']}: {s['komut']}")

print('\n2) YÜRÜYÜŞ-SONRASI EIP HİSTOGRAMI (ilk 15):')
top = hist.most_common(15)
for eip, c in top:
    print(f'  {eip:#010x}: {c:,} × ({coz(eip)[0]})')

# ---- 3) B=0 sentinel bağlamı ----
print('\n3) B=0x00000000 sentinel (@123.207.352 civarı):')
sentinel = []
with open(IZ) as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        n = int(p[0])
        if 123_207_330 <= n <= 123_207_360:
            sentinel.append({'insn': n, 'eip': hex(int(p[1], 16)),
                             'eax': p[2], 'ecx': p[4],
                             'komut': coz(int(p[1], 16))[0]})
for s in sentinel[:14]:
    print(f"  @{s['insn']:,} {s['eip']}: eax={s['eax']} ecx={s['ecx']} · "
          f"{s['komut']}")

# ---- 4) son talimatlar ----
print('\n4) SON TALİMATLAR (iz sonu):')
son_kayit = []
for line in son_satirlar[-12:]:
    p = line.split()
    if len(p) < 2:
        continue
    kayit = {'insn': int(p[0]), 'eip': hex(int(p[1], 16)),
             'komut': coz(int(p[1], 16))[0]}
    son_kayit.append(kayit)
    print(f"  @{kayit['insn']:,} {kayit['eip']}: {kayit['komut']}")

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'bulgu': 'b197 = yürüyüş bölgesi SONU — +39.494 zincir kanunu b116''dan '
             'beri ilk kez kırıldı; ardından 6 far-jmp segment geçişli yeni '
             'faz (~2,116M sayılmayan talimat)',
    'gecis_donguleri': gecis_kayit,
    'faz_histogram_ilk20': [{'eip': hex(e), 'adet': c, 'komut': coz(e)[0]}
                            for e, c in hist.most_common(20)],
    'faz_istatistik': {'talimat': sum(hist.values()), 'tekil_eip': len(hist)},
    'sentinel_b0': sentinel,
    'son_talimatlar': son_kayit,
    'v444_hedefi': 'yeni fazın gelişimi — bütçe 128M+ ile faz-uzatma; '
                   'yeni yürüyüş bölgesi başlangıcı mı, el-sıkışma mı, '
                   'bölüm-deşifre mi?',
}
json.dump(SONUC, open(f'{W}/v443_3_yeni_faz.json', 'w'), indent=1)
print(f'\n→ v443_3_yeni_faz.json ({time.time()-t0:.0f} sn)')
