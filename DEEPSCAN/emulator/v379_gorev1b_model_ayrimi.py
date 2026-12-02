#!/usr/bin/env python3
"""V379 Görev 1b: DELTA MODELİ AYRIMI — keyless vs key-aware pipeline.
Site 0x105af16e-190 gerçek akışı (v377b ring #128,058,006-020):
  sub esi,4; mov edx,[esi]; xor edx,ebx; xor edx,0x14b93b02;
  rol edx,1; add edx,0x24fe7638; ror edx,3; xor ebx,edx; add ebp,edx
Model A (V378 Y93): delta = rol1→add→ror3 (D)            [anahtarsız]
Model B:            delta = rol1→add→ror3 (D ^ k ^ C1)   [anahtarlı]
Kanıt: kdf_reads @#128,058,007 okunan adres+değer, keylog @#128,058,017 EBX/ESI/EBP."""
import json

WORK = '/home/z/my-project/work'
M32 = 0xFFFFFFFF
C1, C2 = 0x14b93b02, 0x24fe7638

def rol(x, n): return ((x << n) | (x >> (32-n))) & M32
def ror(x, n): return ((x >> n) | (x << (32-n))) & M32

# --- keylog kaydı #128,058,017 ---
kl = json.load(open(f'{WORK}/v377/v377b_keylog.json'))
rec = [r for r in kl if r[0] == 128058017]
print("keylog @#128,058,017:", rec)
# [insn, writer_eip, yeni_EBX, ESI, EBP]
_, _, ebx_yeni, esi, ebp = rec[0]
print(f"yeni_EBX=0x{ebx_yeni:08x}  ESI=0x{esi:08x}  EBP(kayıt anı)=0x{ebp:08x}")

# --- kdf_reads: #128,058,007 okuması ---
kr = json.load(open(f'{WORK}/v377/v377b_kdf_reads.json'))
print("\nkdf_reads ilk kayıt formatı:", kr[0])
pencere = [r for r in kr if 128058000 <= (r[0] if isinstance(r[0], int) else int(r[0])) <= 128058020]
print("#128,058,000-020 arası okumalar:")
for r in pencere:
    print("  ", r)
