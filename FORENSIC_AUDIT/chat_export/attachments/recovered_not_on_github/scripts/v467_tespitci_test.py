#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V467-2: TESPİTÇİ TEST PAKETİ — TP/TN senaryoları.

TP (tespit edilmeli):
  1. MOB_packed  → PACKED VMProtect 3.9.4 ailesi
  2. SING_packed → PACKED VMProtect 3.9.4 ailesi
TN (tespit edilmemeli / doğru farklı teşhis):
  3. MOB_unpack  → ACILMIS (önceden açılmış; VM akışı hâlâ paketli)
  4. SING_unpack → ACILMIS
  5. sentetik temiz PE → TEMIZ
  6. ELF (python3) → PE-DEGIL
  7. rastgele bayt → PE-DEGIL
"""
import json
import os
import struct
import subprocess
import sys

TESPITCI = '/home/z/my-project/download/vmp394_tespitci.py'
BIN = '/home/z/my-project/work/binaries'
TMP = '/tmp/v467_test'
os.makedirs(TMP, exist_ok=True)

# --- sentetik temiz PE (rsz dolu, LZMA yok) --------------------------------
def sentetik_pe():
    dosya = f'{TMP}/temiz_ornek.dll'
    # tek tampon: MZ@0 · PE@0x80 · bölümler@0x80+24+0xE0=0x178 · gövde@0x400
    buf = bytearray(0x1000)
    buf[0:2] = b'MZ'
    struct.pack_into('<I', buf, 0x3c, 0x80)
    struct.pack_into('<I', buf, 0x80, 0x4550)      # PE\0\0
    struct.pack_into('<H', buf, 0x84, 0x14c)       # i386
    struct.pack_into('<H', buf, 0x86, 3)           # 3 bölüm
    struct.pack_into('<H', buf, 0x94, 0xE0)        # opt boyut
    struct.pack_into('<H', buf, 0x96, 0x2102)      # DLL | EXEC
    struct.pack_into('<H', buf, 0x98, 0x10b)       # PE32 sihirli
    struct.pack_into('<I', buf, 0x98 + 16, 0x1000) # EP rva → .text
    bt = 0x80 + 24 + 0xE0
    for i, ad in enumerate(('.text', '.rdata', '.data')):
        o = bt + i * 40
        buf[o:o + 6] = ad.encode() + b'\0\0'
        struct.pack_into('<III', buf, o + 8, 0x1000, 0x1000 * (i + 1), 0x400)
    buf[0x400:0x1000] = b'\x90' * 0xC00
    open(dosya, 'wb').write(buf)
    return dosya


def rastgele():
    dosya = f'{TMP}/rastgele.bin'
    open(dosya, 'wb').write(struct.pack('<800Q', *range(800)))
    return dosya


TESTLER = [
    ('TP', f'{BIN}/metin2-mobware-v3.dll', 'PACKED'),
    ('TP', f'{BIN}/Singularity_final.dll', 'PACKED'),
    ('TN', f'{BIN}/metin2-mobware-v3.UNPACKED.dll', 'ACILMIS'),
    ('TN', f'{BIN}/Singularity_final.UNPACKED.dll', 'ACILMIS'),
    ('TN', sentetik_pe(), 'TEMIZ'),
    ('TN', '/usr/bin/python3.13', 'PE-DEGIL'),
    ('TN', rastgele(), 'PE-DEGIL'),
]


def main():
    sonuclar = []
    gecen = 0
    for sinif, yol, beklenen in TESTLER:
        r = subprocess.run([sys.executable, TESPITCI, yol, '--json'],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)[0]
        except Exception:
            d = {'teshis': f'HATA: {r.stderr[-120:]}'}
        tes = d.get('teshis', '?')
        # beklenen anahtar teşhis metninin başında mı?
        ok = beklenen in tes
        gecen += ok
        sonuclar.append({
            'sinif': sinif, 'dosya': os.path.basename(yol),
            'beklenen': beklenen, 'bulunan': tes, 'guven': d.get('guven'),
            'sonuc': 'GECTI' if ok else 'KALDI',
        })
        print(f"[{'✓' if ok else '✗'}] {sinif} {os.path.basename(yol):45s} "
              f"→ {tes}  (güven {d.get('guven', '-')})")

    ozet = {'tur': 'V467-2 tespitçi test paketi',
            'gecen': gecen, 'toplam': len(TESTLER),
            'tum_gecit': gecen == len(TESTLER),
            'testler': sonuclar}
    cikti = '/home/z/my-project/work/v393/v467_tespitci_test.json'
    json.dump(ozet, open(cikti, 'w'), indent=1, ensure_ascii=False)
    print(f"\n{gecen}/{len(TESTLER)} test geçti → {cikti}")
    return 0 if gecen == len(TESTLER) else 1


if __name__ == '__main__':
    sys.exit(main())
