#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V446-1c: STACK-SBOX DİNAMİK ÇIKARIMI.

V446-1 bulgusu: handler gövdelerinde yinelenen imza
    mov r32, dword ptr [esp + ecx]     (ecx = çözülmüş bayt)
— yığında 256 girişli DWORD ikame tablosu (SBOX) okuması.
Ayrıca `xor bl, cl` (kayan anahtar) ve `sub esi,4 / lea ebp,[ebp-4]`
(çıktı imleci) imzaları aynı gövdelerde.

BU BETİK:
  1) tüm handler gövdelerinden [esp+ecx] okuma talimatlarının EIP'lerini
     toplar (statik disasm — v446_1 çıktısından);
  2) izde bu EIP'lerde (ecx=indeks) → sonraki satırdaki hedef yazmaç
     değeri = tablo[içerik] çiftlerini toplar;
  3) SBOX içeriğini (256 dword) dinamik olarak yeniden kurar;
  4) tablo taban adresi (esp) kararlılığını ölçer;
  5) kayan-anahtar (xor bl,cl / xor ebx,r) güncellemelerinin sayısını ve
     anahtar-bayt (BL) değer uzayını çıkarır.

Çıktı: v446_1c_sbox.json (+ tablo dökümü)
"""
import gzip
import json
import struct
import time
from collections import Counter, defaultdict

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

W = '/home/z/my-project/work/v393'
IZ = f'{W}/v445u1_tamiz.txt.gz'
t0 = time.time()

# ---- 1) statik: [esp+ecx] okuma EIP'leri (tüm handler gövdelerinden) ----
D = open('/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll',
         'rb').read()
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


hv = json.load(open(f'{W}/v446_1_handler_govde.json'))
sbox_eip = {}      # eip -> hedef yazmaç adı (eax/ecx/edx…)
keyupd_eip = Counter()
outcur_eip = Counter()
for kat in ('l1', 'l2'):
    for g in hv[kat]['govdeler']:
        for t in g['talimatlar']:
            m, op = t['m'], t['op']
            if m == 'mov' and op.startswith('dword ptr [esp + ecx]'):
                hedef = op.split(',', 1)[1].strip()
                sbox_eip[int(t['eip'], 16)] = hedef
            if m == 'xor' and op in ('bl, cl', 'ebx, eax', 'ebx, ecx',
                                     'ebx, edx', 'bl, bh', 'bl, al'):
                keyupd_eip[(t['eip'], op)] += g['calisma']
            if (m in ('sub', 'lea') and
                    op.split(',')[0].strip() in ('esi', 'ebp')):
                outcur_eip[(t['eip'], m, op)] += g['calisma']

print(f'1) SBOX-okuma EIP: {len(sbox_eip)} tekil · '
      f'anahtar-güncelleme imzası: {len(keyupd_eip)} · '
      f'çıktı-imleç imzası: {len(outcur_eip)}')

# hedef yazmaç → sonraki satırdaki değeri okumak için yazmaç indeksi
REGIDX = {'eax': 2, 'ebx': 3, 'ecx': 4, 'edx': 5, 'esi': 6, 'edi': 7,
          'esp': 8, 'ebp': 9}

# ---- 2) izden dinamik SBOX ----
tablo = defaultdict(Counter)     # (esp_taban, ecx) -> {deger: say}
taban_sayac = Counter()
sbox_okuma = 0
tutarsiz = 0
onceki = None   # (insn, eip, regs)
aktif_hedef = None

with gzip.open(IZ, 'rt', errors='replace') as f:
    for line in f:
        p = line.split()
        if len(p) < 10:
            continue
        regs = [int(x, 16) for x in p[2:10]]
        eip = int(p[1], 16)

        if onceki is not None:
            pe_, pr = onceki
            if pe_ in sbox_eip:
                hedef = sbox_eip[pe_]
                idx = pr[4] & 0xff              # ecx (indeks)
                deger = regs[REGIDX[hedef] - 2]  # sonraki satırdaki hedef reg
                esp_t = pr[6]                    # esp (yazmaç sırası: esi=6? — dikkat)
                # düzelt: pr = [eax,ebx,ecx,edx,esi,edi,esp,ebp]
                esp_t = pr[6]
                taban = esp_t & ~0               # taban = esp değeri
                tablo[(taban, idx)][deger] += 1
                taban_sayac[taban] += 1
                sbox_okuma += 1
        onceki = (eip, regs)

print(f'2) SBOX okuma: {sbox_okuma:,} · taban sayısı: {len(tablo)} '
      f'({time.time()-t0:.0f} sn)')
print('   taban dağılımı:', taban_sayac.most_common(6))

# ---- 3) SBOX tutarlılığı: aynı taban+indeks → aynı değer mi? ----
caks = 0
top = 0
for (taban, idx), degerler in tablo.items():
        top += 1
        if len(degerler) > 1:
            caks += 1
print(f'3) tutarlılık: {top} (taban,indeks) hücresi · {caks} çoklu-değer')

# birleşik tablo (en sık taban üzerinden)
en_taban = taban_sayac.most_common(1)[0][0] if tablo else None
sbox = {}
if en_taban is not None:
    for (tb, idx), degerler in tablo.items():
        if tb == en_taban:
            sbox[idx] = degerler.most_common(1)[0][0]

SONUC = {
    'zaman': time.strftime('%Y-%m-%d %H:%M:%S'),
    'sbox_okuma_eip_sayisi': len(sbox_eip),
    'sbox_okuma_toplam': sbox_okuma,
    'taban_dagilimi': [(hex(t), c) for t, c in taban_sayac.most_common(8)],
    'taban_ensik': hex(en_taban) if en_taban else None,
    'hucre_sayisi': len(sbox),
    'coklu_deger_hucresi': caks,
    'sbox': {hex(k): hex(v) for k, v in sorted(sbox.items())},
    'anahtar_guncelleme_imzalari': [
        {'eip': e, 'op': o, 'adet': c} for (e, o), c in keyupd_eip.most_common(10)],
    'cikti_imlec_imzalari': [
        {'eip': e, 'm': m, 'op': o, 'adet': c}
        for (e, m, o), c in outcur_eip.most_common(10)],
}
json.dump(SONUC, open(f'{W}/v446_1c_sbox.json', 'w'), indent=1,
          ensure_ascii=False)
print(f'4) SBOX tablosu: {len(sbox)} hücre → v446_1c_sbox.json')
print(f'   ilk 8: {[(hex(k), hex(v)) for k, v in sorted(sbox.items())[:8]]}')
print(f'tamam ({time.time()-t0:.0f} sn)')
