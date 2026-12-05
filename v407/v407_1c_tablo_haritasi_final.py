#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V407-1c (Görev 1 — FINAL): tablolu mimarinin tam haritası, junk-tolerant sınıflayıcı.

Biçim çeşitliliği (V407-1b dökümünden):
  (a) İKİ-CHUNK döngü: fetch+xor+and+lookup → jmp → [shr KEY,8; xor KEY,DST;
      xor KEY,S0; dec; jne geri]   (iz3 @0x10721d6d biçimi)
  (b) TEK-CHUNK döngü: fetch+xor+and+lookup → (junk) → shr KEY,8 → (junk) →
      xor KEY,DST → jmp …          (iz1 @0x10b77b33, örnek @0x10556f81)
Junk ailesi: clc/stc/cmc/cld/test/cmp/nop/push/pop/xchg/bts/btr — anlamsız.

Anlamsal imza (junk'suz öz):
  movzx R, byte [M]      ; bayt fetch (M=imleç yazmacı)
  xor R, KEY             ; anahtarla karıştır
  and R, 0xff            ; 8-bit indirgeme
  mov R, [R*4 + TABLO]   ; S-kutusu lookup
  shr KEY, 8             ; akümülatör kaydır
  xor KEY, R             ; S-çıktısını kat
  [xor KEY, TABLO[0]]    ; S[0]-kanunu sabiti
  dec CT; jne fetch      ; döngü
"""
import json
import struct
from collections import Counter
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32

CIKTI = '/home/z/my-project/download/v407_tablo_haritasi.json'
md = Cs(CS_ARCH_X86, CS_MODE_32)

SIB_IDX = {0x85: 'eax', 0x8d: 'ecx', 0x95: 'edx', 0x9d: 'ebx',
           0xad: 'ebp', 0xb5: 'esi', 0xbd: 'edi'}
MODRM_DST = {0x04: 'eax', 0x0c: 'ecx', 0x14: 'edx', 0x1c: 'ebx',
             0x24: 'esp', 0x2c: 'ebp', 0x34: 'esi', 0x3c: 'edi'}
REGS = ('eax', 'ecx', 'edx', 'ebx', 'esi', 'edi', 'ebp')
JUNK_MN = {'clc', 'stc', 'cmc', 'cld', 'std', 'nop', 'wait', 'sahf', 'lahf',
           'pushf', 'popf', 'pushfd', 'popfd'}


def pe_yukle(yol):
    pe = pefile.PE(yol)
    base = pe.OPTIONAL_HEADER.ImageBase
    sec = [(base + s.VirtualAddress, s.Misc_VirtualSize,
            s.Name.decode(errors='replace').rstrip('\x00'),
            s.PointerToRawData, s.SizeOfRawData) for s in pe.sections]
    return base, sec, pe.__data__, pe.OPTIONAL_HEADER.SizeOfImage


def va2off(va, sec):
    for (b, vs, ad, ptr, rsz) in sec:
        if b <= va < b + max(vs, rsz):
            o = ptr + (va - b)
            if o < ptr + rsz:
                return o
    return None


def dis(va, n, sec, veri):
    o = va2off(va, sec)
    if o is None:
        return []
    return list(md.disasm(veri[o:o + n], va))


def is_anlamsiz(ins):
    """junk/etkisiz talimat mı? (yan-etkisiz bayrak/yerel işlemler)"""
    m, ops = ins.mnemonic, ins.op_str
    if m in JUNK_MN:
        return True
    if m in ('test', 'cmp') :
        return True
    if m in ('bts', 'btr', 'bt', 'bswap') and not ops.startswith('e'):
        return True
    if m in ('xchg',) and ops.split(',')[0].strip() in ('ah', 'al', 'bh', 'bl',
                                                        'ch', 'cl', 'dh', 'dl'):
        return True
    return False


def analiz(yol, dll_adi):
    base, sec, veri, size = pe_yukle(yol)
    img_lo, img_hi = base, base + size
    ham = []
    n = len(veri)
    for off in range(0x400, n - 7):
        if veri[off] != 0x8b or veri[off + 1] not in MODRM_DST:
            continue
        if veri[off + 2] not in SIB_IDX:
            continue
        tbl = struct.unpack_from('<I', veri, off + 3)[0]
        if not (base <= tbl < img_hi):
            continue
        tbl_off = va2off(tbl, sec)
        if tbl_off is None or tbl_off + 1024 > n:
            continue
        va = bolum = None
        for (b, vs, ad, ptr, rsz) in sec:
            if ptr <= off < ptr + rsz:
                va, bolum = b + (off - ptr), ad
                break
        if va:
            ham.append((va, bolum, MODRM_DST[veri[off + 1]],
                        SIB_IDX[veri[off + 2]], tbl, tbl_off))

    siteler = []
    for (va, bolum, dst, idx, tbl, tbl_off) in ham:
        tablo = struct.unpack_from('<256I', veri, tbl_off)
        # --- geriye hizalı en uzun anlamlı akış ---
        fetch = key = maske = imlec = None
        for bas in range(va - 64, va):
            ins = dis(bas, va - bas + 8, sec, veri)
            if not ins:
                continue
            idx_v = next((j for j, x in enumerate(ins) if x.address == va), None)
            if idx_v is None:
                continue
            bek = bas
            ok = True
            for x in ins[:idx_v]:
                if x.address != bek:
                    ok = False
                    break
                bek += x.size
            if not ok or bek != va:
                continue
            for x in ins[:idx_v]:
                if x.mnemonic == 'movzx' and 'byte ptr' in x.op_str:
                    fetch = x.address
                    hedef = x.op_str.split(',')[0].strip()
                    imlec = x.op_str[x.op_str.index('[') + 1:x.op_str.index(']')]
            if fetch is None:
                continue
            for x in ins[:idx_v]:
                if x.mnemonic == 'xor' and x.op_str.startswith(hedef + ','):
                    aday = x.op_str.split(',')[1].strip()
                    if aday in REGS and aday != hedef:
                        key = aday
                if x.mnemonic == 'and' and x.op_str == f"{hedef}, 0xff":
                    maske = x.address
            if fetch and key:
                break
        # --- ileriye: tüketici (junk toleranslı, chunk-sonu jmp/jcc) ---
        shr8 = xor_kat = s0 = None
        sonraki_ins = dis(va + 7, 56, sec, veri)
        jmp_hedef = None
        for x in sonraki_ins:
            m, ops = x.mnemonic, x.op_str
            if m == 'shr' and key and ops == f"{key}, 8":
                shr8 = x.address
            elif m == 'xor' and key and ops.startswith(f"{key}, {dst}"):
                xor_kat = x.address
            elif m == 'xor' and key and ops.startswith(f"{key}, 0x"):
                s0 = (x.address, int(ops.split(', ')[1], 16))
            elif m in ('jmp', 'call', 'ret', 'retf'):
                if m == 'jmp' and ops.startswith('0x'):
                    jmp_hedef = int(ops, 16)
                break
            elif m.startswith('j'):
                break
        # jmp hedefinde de ara (iki-chunk biçimi)
        if jmp_hedef and (shr8 is None or xor_kat is None or s0 is None):
            tins = dis(jmp_hedef, 48, sec, veri)
            for x in tins:
                m, ops = x.mnemonic, x.op_str
                if m == 'shr' and key and ops == f"{key}, 8" and shr8 is None:
                    shr8 = x.address
                elif m == 'xor' and key and ops.startswith(f"{key}, {dst}") \
                        and xor_kat is None:
                    xor_kat = x.address
                elif m == 'xor' and key and ops.startswith(f"{key}, 0x") \
                        and s0 is None:
                    s0 = (x.address, int(ops.split(', ')[1], 16))
                elif m in ('jmp', 'ret', 'retf') or (m.startswith('j') and m != 'jmp'):
                    break
        # sınıflama
        if fetch and key and shr8 and xor_kat:
            tip = 'hash-dongusu'
        elif fetch and key:
            tip = 's-kutusu-baska'
        else:
            # jmp REG (switch) kontrolü
            tip = 'veri-load'
            for x in sonraki_ins[:4]:
                if x.mnemonic == 'jmp' and x.op_str in REGS:
                    tip = 'switch-jmp'
                    break
        siteler.append(dict(
            va=f"0x{va:08x}", bolum=bolum, hedef=dst, indeks=idx,
            tablo=f"0x{tbl:08x}", tablo_uniq=len(set(tablo)),
            fetch=(f"0x{fetch:08x}" if fetch else None),
            anahtar=key, imlec=imlec,
            maske=(f"0x{maske:08x}" if maske else None),
            shr8=(f"0x{shr8:08x}" if shr8 else None),
            xor_kat=(f"0x{xor_kat:08x}" if xor_kat else None),
            s0_sabit=(f"0x{s0[1]:08x}" if s0 else None),
            s0_kanunu=(s0[1] == tablo[0] if s0 else None),
            tip=tip,
            tablo_ilk=[hex(v) for v in tablo[:4]],
        ))
    return siteler


SONUC = {}
for ad, yol in (('MOB', '/home/z/my-project/work/binaries/metin2-mobware-v3.UNPACKED.dll'),
                ('SING', '/home/z/my-project/work/binaries/Singularity_final.UNPACKED.dll')):
    siteler = analiz(yol, ad)
    gercek = [s for s in siteler if s['tip'] in ('hash-dongusu', 's-kutusu-baska')]
    print(f"\n===== {ad}: ham={len(siteler)} =====")
    print("  tipler:", dict(Counter(s['tip'] for s in siteler)))
    print("  anahtar:", dict(Counter(s['anahtar'] for s in gercek)))
    print("  imleç:", dict(Counter(s['imlec'] for s in gercek if s['imlec'])))
    print("  tablo uniq==256:",
          sum(1 for s in siteler if s['tablo_uniq'] == 256))
    s0t = [s for s in siteler if s['s0_kanunu'] is not None]
    print(f"  S[0]-kanunu: {sum(1 for s in s0t if s['s0_kanunu'])}/{len(s0t)}")
    farkli_tablo = len(set(s['tablo'] for s in gercek))
    print(f"  farklı tablo (sınıflılar): {farkli_tablo}")
    if ad == 'MOB':
        for t in ('0x10780a9c', '0x10b46d28', '0x1075d7e0'):
            k = [s for s in siteler if s['tablo'] == t]
            print(f"  bilinen {t}: " + (f"anahtar={k[0]['anahtar']} tip={k[0]['tip']} "
                                        f"S0={k[0]['s0_kanunu']}" if k else 'YOK'))
    SONUC[ad] = siteler

json.dump(SONUC, open(CIKTI, 'w'), ensure_ascii=False, indent=1)
print(f"\nyazıldı: {CIKTI}")
