#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V469-0b: TOHUM KEŞFİ v2 — sınıf doğruluğu hedefli yürüyüş.

v1 bulguları: toplam yakın (-%3,8) ama sınıflar yanlış (uzak-zincir 0).
v2 düzeltmeleri:
  A) aday = mov reg,[esi/edi] — KAYNAK konum (depolama ayıklandı)
  B) dispatch sonu = xor ebx,R ... add ebp,R (aynı R, ≤4 talimat arayla)
  C) iki rejimli yürüyüş:
     - boru rejimi: koşulsuz jmp takip, jcc düşüş
     - kuyruk rejimi (dispatch sonrası ≤40 talimat): kararlanabilir jcc
       (cmp esi/edi vs esp-türetilmiş → stream>yığın → ja/jb KESİN),
       jmp ebp → 'jmp-ebp'; push ebp;ret → 'push-ebp-ret';
       pencere aşımı → 'uzak-zincir' (genişletilmiş yürüyüşle tramplen)
"""
import struct
import time
from collections import Counter

from capstone import Cs, CS_ARCH_X86, CS_MODE_32

BIN = '/home/z/my-project/work/binaries'
JCC_KUME = {'jo', 'jno', 'js', 'jns', 'je', 'jne', 'jb', 'jae', 'jbe',
            'ja', 'jeq', 'jne', 'jl', 'jge', 'jle', 'jg', 'js', 'jns',
            'jp', 'jnp', 'jcxz', 'jecxz'}


def bolumler(D):
    pe = struct.unpack_from('<I', D, 0x3c)[0]
    nsec = struct.unpack_from('<H', D, pe + 6)[0]
    opt = struct.unpack_from('<H', D, pe + 20)[0]
    out = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        isim = D[o:o + 8].rstrip(b'\x00').decode('ascii', 'replace')
        vsz, va, rsz, rp = struct.unpack_from('<IIII', D, o + 8)
        out.append({'ad': isim, 'vsz': vsz, 'va': va, 'rsz': rsz, 'rp': rp})
    return out


def rva2off(bol, rva):
    for b in bol:
        if b['va'] <= rva < b['va'] + max(b['vsz'], b['rsz']):
            if rva - b['va'] < b['rsz']:
                return b['rp'] + (rva - b['va'])
    return None


class Yuruyus:
    """İki rejimli hizalı yürüyüş (Y158 boru + Y161 kuyruk)."""

    def __init__(self, D, bol):
        self.D, self.bol = D, bol
        self.md = Cs(CS_ARCH_X86, CS_MODE_32)
        self.md.detail = True

    def insn(self, eip):
        off = rva2off(self.bol, eip)
        if off is None:
            return None
        try:
            return next(self.md.disasm(self.D[off:off + 16], eip))
        except StopIteration:
            return None

    # --- kararlanabilir jcc (Y161): cmp esi/edi, esp-türetilmiş ---
    @staticmethod
    def jcc_karar(prev, j_mn, j_ops):
        """Önceki cmp talimatından jcc kararı; None = kararlanamaz."""
        if prev is None or prev[0] != 'cmp':
            return None
        a, b = prev[1], prev[2]
        # esp-türetilmiş tarafı bul
        def esp_turet(x):
            return 'esp' in x or 'sp' in x.replace('esp', '')
        sol_esp, sag_esp = esp_turet(a), esp_turet(b)
        sol_akis = a.startswith('edi') or a.startswith('esi')
        sag_akis = b.startswith('edi') or b.startswith('esi')
        if not ((sol_akis and sag_esp) or (sol_esp and sag_akis)):
            return None
        # stream(esi/edi) > yığın(esp-türetilmiş) her zaman
        if sol_akis:                 # cmp akis, esp... → akis > esp
            return j_mn in ('ja', 'jae', 'jne', 'jg', 'jge')
        return j_mn in ('jb', 'jbe', 'jne', 'jl', 'jle')

    def site_siniflandir(self, eip0, boru_sinir=300, kuyruk_pencere=40,
                         genis_sinir=800):
        """Yürüyüş: (sınıf, dispatch_sonu_rva, tramplen_rva, boru_uzunluk)."""
        eip, adim = eip0, 0
        son_cmp = None          # (mn, sol, sag)
        kuyruk = False          # dispatch sonrası rejim
        kuyruk_adim = 0
        evrim_R = None          # xor ebx,R'deki R
        evrim_yas = 99
        disp_son = None
        gorulen = set()
        while adim < (genis_sinir if kuyruk else boru_sinir):
            ins = self.insn(eip)
            if ins is None:
                return None
            if eip in gorulen:
                return None
            gorulen.add(eip)
            adim += 1
            m, ops = ins.mnemonic, ins.op_str
            parca = [p.strip() for p in ops.split(',')] if ops else []

            if kuyruk:
                kuyruk_adim += 1
                if kuyruk_adim > kuyruk_pencere:
                    # pencere aşımı → genişletilmiş arama (uzak-zincir adayı)
                    return self._uzak_zincir(eip, gorulen, genis_sinir)
            # kuyruk terminalleri
            if m == 'jmp':
                if ops == 'ebp':
                    return ('jmp-ebp', disp_son, None, adim)
                try:
                    eip = int(ops, 16)
                    continue
                except ValueError:
                    return None
            if m.startswith('ret'):
                return None if not kuyruk else ('ret-?', disp_son, None, adim)
            if m == 'push' and ops == 'ebp':
                i2 = self.insn(eip + 1)
                if i2 is not None and i2.mnemonic.startswith('ret'):
                    return ('push-ebp-ret', disp_son, None, adim)
                return None
            if m.startswith('j'):
                if kuyruk:
                    karar = self.jcc_karar(son_cmp, m, ops)
                    if karar is None:
                        return None       # kararlanamaz jcc kuyrukta → başarısız
                    if karar:
                        try:
                            eip = int(ops, 16)
                            continue
                        except ValueError:
                            return None
                    eip = ins.address + ins.size
                    continue
                eip = ins.address + ins.size   # boru: düşüş
                continue
            # cmp izleme (kuyruk kararı için)
            if m == 'cmp' and len(parca) == 2:
                son_cmp = (m, parca[0], parca[1])
            # dispatch sonu tespiti
            if m == 'xor' and len(parca) == 2:
                if parca[0] == 'ebx' and parca[1] != 'ebx':
                    evrim_R, evrim_yas = parca[1], 0
                elif parca[1] == 'ebx':
                    evrim_R, evrim_yas = None, 99   # karışım — evrim sıfırla
            elif evrim_R is not None:
                evrim_yas += 1
                if evrim_yas > 4:
                    evrim_R = None
            if m == 'add' and len(parca) == 2 and parca[0] == 'ebp' \
                    and parca[1] == evrim_R:
                disp_son = eip
                kuyruk = True
                kuyruk_adim = 0
            eip = ins.address + ins.size
        return None

    def _uzak_zincir(self, eip, gorulen, genis_sinir):
        """Y161: pencere aşımı sonrası tramplen arayışı."""
        son_cmp = None
        adim = 0
        while adim < genis_sinir:
            ins = self.insn(eip)
            if ins is None or eip in gorulen:
                return ('uzak-zincir', None, None, adim)
            gorulen.add(eip)
            adim += 1
            m, ops = ins.mnemonic, ins.op_str
            parca = [p.strip() for p in ops.split(',')] if ops else []
            if m == 'jmp':
                if ops == 'ebp':
                    return ('uzak-zincir/jmp-ebp', None, None, adim)
                try:
                    eip = int(ops, 16)
                    continue
                except ValueError:
                    return ('uzak-zincir', None, None, adim)
            if m.startswith('ret'):
                return ('uzak-zincir/ret', None, None, adim)
            if m == 'push' and ops == 'ebp':
                i2 = self.insn(eip + 1)
                if i2 is not None and i2.mnemonic.startswith('ret'):
                    return ('uzak-zincir/tramplen', None, eip, adim)
                return ('uzak-zincir', None, None, adim)
            if m.startswith('j'):
                karar = self.jcc_karar(son_cmp, m, ops)
                if karar is None:
                    return ('uzak-zincir/kararsiz', None, None, adim)
                if karar:
                    try:
                        eip = int(ops, 16)
                        continue
                    except ValueError:
                        return ('uzak-zincir', None, None, adim)
                eip = ins.address + ins.size
                continue
            if m == 'cmp' and len(parca) == 2:
                son_cmp = (m, parca[0], parca[1])
            eip = ins.address + ins.size
        return ('uzak-zincir/asiri', None, None, adim)


def tara(D, bol, sec_adi):
    sec = next(b for b in bol if b['ad'] == sec_adi)
    veri = D[sec['rp']:sec['rp'] + sec['rsz']]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.skipdata = True
    adaylar = []
    for ins in md.disasm(veri, sec['va']):
        if ins.mnemonic != 'mov':
            continue
        parca = [p.strip() for p in ins.op_str.split(',')]
        if len(parca) != 2:
            continue
        src = parca[1]
        if src in ('dword ptr [esi]', 'dword ptr [edi]',
                   'word ptr [esi]', 'word ptr [edi]',
                   'byte ptr [esi]', 'byte ptr [edi]'):
            adaylar.append(ins.address)
    print(f'  aday: {len(adaylar):,} mov reg,[esi/edi]')
    Y = Yuruyus(D, bol)
    sinif = Counter()
    siteler = []
    for a in adaylar:
        r = Y.site_siniflandir(a)
        if r:
            sinif[r[0]] += 1
            siteler.append((a, r))
    return adaylar, siteler, sinif


def main():
    t0 = time.time()
    hedefler = [
        ('metin2-mobware-v3.dll', '.retard1',
         {'push-ebp-ret': 1373, 'jmp-ebp': 816, 'uzak-zincir': 633}),
        ('Singularity_final.UNPACKED.dll', '.UzA0',
         {'uzak-zincir': 316, 'TOPLAM': 2106}),
    ]
    for dosya, sec, hedef in hedefler:
        D = open(f'{BIN}/{dosya}', 'rb').read()
        bol = bolumler(D)
        print(f'\n=== {dosya} · {sec} ===')
        adaylar, siteler, sinif = tara(D, bol, sec)
        toplam = sum(v for k, v in sinif.items()
                     if k.split('/')[0] == 'uzak-zincir' or k in
                     ('push-ebp-ret', 'jmp-ebp'))
        print(f'  sınıflar: {dict(sinif)}')
        print(f'  TOPLAM site: {toplam}   hedef: {hedef}')
    print(f'\nsüre: {time.time()-t0:.1f}s')


if __name__ == '__main__':
    main()
