#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V423-1c: MOB 8M-16M EMÜLASYONU + BÖLGE-66 ÖNGÖRÜ TESTİ (serbest-koşu).

V422-1b 4M-8M'i kapattı (4M/4M birebir, sapma 0, fetch-only overlay).
Bu tur 16M iziyle (v422t9) kalan 8M talimat emüle edilir:

  · BAŞLANGIÇ #8.000.000: iz satırından yazmaçlar + YAZMA-TEKRARI tohumu
    (v421t7 8M koşusunun TAM yığın-yazma günlüğü: 60.000 olay, tamamı
    ≤#7.991.281 — halka dönmedi; determinizm: 16M izinin ilk 8M satırı
    8M iziyle birebir → yazmalar da aynı)
  · hiç-yazılmamış baytlar: ilk-kapsayan okuma tohumu (v422t9 16M koşusunun
    TAM okuma günlüğü: 126.532 olay, #23'ten — halka dönmedi)
  · fetch-only overlay: 0x10be804f yürütmede 0x09, veri okumada ham 0xc8
  · BÖLGE COMMIT DOĞRULAMASI: beklenen commitler İZDEN toplanır (cur EIP
    0x106141e9 → nxt ECX; cur EIP 0x105df782 → ffbc) — 37 crc (bölge 29-65)
    + ffbc dizisi; v422_3b tablosuyla çapraz kontrol
  · SERBEST-KOŞU (faz-2): iz #16M'de biter — bölge-66 yürüyüşü 26.048/30.610
    baytta. Emülasyon izsiz devam eder: bölge-66 commit crc'si öngörüyle
    karşılaştırılır (0x9d6e2a6d @~#16.073.007), ffbc + bölge-67 yürüyüş-başı
    (döngü-A boşluk-tespiti: ≥1.000 talimat sessizlik = yeni yürüyüş) kayda
    geçer — 32M izi (v423u1) zemin gerçekliğini verir.

İz akışı: DÜZ dosya satır-satır (1.4 GB; gzip maliyeti yok).
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
N0 = 8_000_000          # başlangıç talimatı
IZ_SONU = 15_999_999    # iz satır sayısı (wc -l ile kanıtlı; bütçe 16M ama
                        # son talimatın ön-durumu yazılmamış — V422-1b deseni)
SERBEST_SINIR = 95_000_000   # faz-2 tavanı: bölge-84 dev yürüyüş commit'i (~#91.94M) sonrası + marj (V423-1d)
KOD_OVERLAY = {0x10be804f: 0x09}
COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
COMMIT_AD = 0x2f7b58
DONGU_A = 0x10721d6d    # M1 yürüyüş döngü-A girişi

t0 = time.time()

# ---- MOB imajı + fetch-only overlay (v422_1b ile birebir) ----
_gercek_img_read = vm.img_read


def fetch_read(adres, n):
    ham = _gercek_img_read(adres, n)
    if ham is None:
        return None
    if any(a in KOD_OVERLAY for a in range(adres, adres + n)):
        ham = bytearray(ham)
        for k in range(n):
            a = adres + k
            if a in KOD_OVERLAY:
                ham[k] = KOD_OVERLAY[a]
        return bytes(ham)
    return ham


print('motor: MOB imajı · overlay 0x10be804f→0x09 YALNIZ fetch kanalı',
      flush=True)

# ---- tohum günlükleri ----
# v421t7 (8M koşusu) yazma günlüğü: TAM (halka dönmedi; 60.000 olay tamamı
# ≤#7.991.281) — 16M koşusunun ≤8M yazmaları determinizm sayesinde aynı.
yy = json.load(open(f'{W}/v421t7_olay_yazma.json'))
# v422t9 (16M koşusu) okuma günlüğü: TAM (126.532 olay, #23'ten itibaren)
yo = json.load(open(f'{W}/v422t9_olay_okuma.json'))
print(f'yazma olayı (8M koşusu): {len(yy):,} · okuma olayı (16M koşusu): '
      f'{len(yo):,}', flush=True)

# ---- tohum: yazma-tekrarı (≤N0 — hepsi) + ilk-kapsayan okuma ----
cpu = vm.CPU()
yazilan_ad = set()
for n, a, s, v, e in yy:                # sıralı → son yazma kazanır
    if n > N0:
        break
    a_, v_ = int(a, 16), int(v, 16)
    for k in range(s):
        cpu.mem[a_ + k] = (v_ >> (8 * k)) & 0xFF
        yazilan_ad.add(a_ + k)
tohum_ad = set()
for i, a, v, e in yo:                   # tüm koşu (bayt hiç yazılmadıysa sabit)
    a_, v_ = int(a, 16), int(v, 16)
    for k in range(4):
        if (a_ + k) not in yazilan_ad and (a_ + k) not in tohum_ad:
            cpu.mem[a_ + k] = (v_ >> (8 * k)) & 0xFF
            tohum_ad.add(a_ + k)
print(f'tohum: yazma-tekrarı {len(yazilan_ad):,} bayt · okuma-ilk '
      f'{len(tohum_ad):,} bayt · {time.time()-t0:.0f} sn', flush=True)

# ---- iz akışı: düz dosya satır-satır, #N0'a atla ----
REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
iz_fh = open(f'{W}/v422t9_tamiz.txt', 'rt')
atlandi = 0
for line in iz_fh:
    atlandi += 1
    p = line.split()
    assert len(p) == 10 and p[0].isdigit() and int(p[0]) == atlandi, \
        f'iz satır bozuk @{atlandi}: {line[:60]}'
    if atlandi == N0:
        ilk = tuple(int(x, 16) for x in p[1:10])
        break
print(f'iz: {atlandi:,} satır atlandı → #N0 (eip={ilk[0]:#x}) · '
      f'{time.time()-t0:.0f} sn', flush=True)
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = ilk
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
cpu.eip = eip0
cpu.insn = N0

# ---- izleme: commit yazmaları + emülasyon-içi yazılan adresler ----
COMMIT_GORULEN = []          # faz-1 (iz-kapsamlı) commit yazmaları
COMMIT_SERBEST = []          # faz-2 (serbest-koşu) commit yazmaları
yazilan_ad_emul = set()


def mw_izli(adr, n, v):
    for k in range(n):
        yazilan_ad_emul.add(adr + k)
    kayit = {'insn': cpu.insn, 'ad': hex(adr), 'boyut': n,
             'deger': hex(v & M32), 'eip': hex(cpu.eip),
             'faz': 2 if cpu.insn >= IZ_SONU else 1}
    if adr <= COMMIT_AD + 1 < adr + n or adr in (COMMIT_AD, COMMIT_AD + 2):
        (COMMIT_SERBEST if cpu.insn >= IZ_SONU
         else COMMIT_GORULEN).append(kayit)
    return _mw(adr, n, v)


_mw = cpu.mem_write
cpu.mem_write = mw_izli

# ---- segmentler (8M-16M, 1M'lik) ----
SEG = [(8_000_000 + 1_000_000 * i, 8_000_000 + 1_000_000 * (i + 1),
        f'{8 + i}-M') for i in range(8)]
eslesme = Counter()
toplam = Counter()

API_KAPI, RDTSC_INJ, FS_ENJ, BOSLUK = [], [], [], []
SAPMA_KAYIT, KOD_FARK = [], []
BEKLENEN_CRC = []      # (insn, crc) — izden toplanır
BEKLENEN_FFBC = []     # insn — izden toplanır


def seg_adi_bul(n):
    for lo, hi, ad in SEG:
        if lo <= n < hi:
            return ad
    return '?'


# ---- FAZ-1: iz-sürülü ana döngü (cur + nxt) ----
cur_n, cur_v = N0, ilk
islenen = 0
LOGFH = open(f'{W}/log/v423_1d_emulasyon.log', 'w')
for line in iz_fh:
    p = line.split()
    if len(p) < 10 or not p[0].isdigit():
        continue
    nxt_n = int(p[0])
    nxt_v = tuple(int(x, 16) for x in p[1:10])
    if nxt_n != cur_n + 1:
        print(f'UYARI: iz satır sıçraması {cur_n}→{nxt_n}', flush=True)
        break
    n = cur_n
    seg_adi = seg_adi_bul(n)
    toplam[seg_adi] += 1
    # ---- beklenen commit/ffbc izden topla (cur satır EIP deseni) ----
    if cur_v[0] == COMMIT_CRC_EIP:
        BEKLENEN_CRC.append((n, nxt_v[3]))     # nxt ECX = yazılan crc
    elif cur_v[0] == COMMIT_FFBC_EIP:
        BEKLENEN_FFBC.append(n)
    eip_b = cur_v[0]
    if cpu.eip != eip_b:
        SAPMA_KAYIT.append({'insn': n, 'tur': 'EIP', 'motor': hex(cpu.eip),
                            'iz': hex(eip_b), 'segment': seg_adi})
        cpu.R.update(**dict(zip(REG_SIRA, cur_v[1:])))
        cpu.eip = eip_b
        cpu.insn = n
        cur_n, cur_v = nxt_n, nxt_v
        continue
    ham = fetch_read(cpu.eip, 16)
    if ham is None:
        API_KAPI.append({'insn': n, 'adres': hex(cpu.eip), 'segment': seg_adi})
        cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
        cpu.eip = nxt_v[0]
        cpu.insn = nxt_n
        cur_n, cur_v = nxt_n, nxt_v
        continue
    try:
        insn = next(vm.md.disasm(ham, cpu.eip))
    except StopIteration:
        SAPMA_KAYIT.append({'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip),
                            'segment': seg_adi})
        cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
        cpu.eip = nxt_v[0]
        cpu.insn = nxt_n
        cur_n, cur_v = nxt_n, nxt_v
        continue
    onceki_durum = {r: cpu.R[r] for r in REG_SIRA}
    _mn = insn.mnemonic
    # ---- rep string: iz satır-başına BİR tekrar ----
    if _mn.startswith('rep ') and _mn.split()[-1] in (
            'movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
            'lodsb', 'lodsw', 'lodsd'):
        _cekirdek = _mn.split()[-1]
        _b = {'movsb': 1, 'movsw': 2, 'movsd': 4, 'stosb': 1, 'stosw': 2,
              'stosd': 4, 'lodsb': 1, 'lodsw': 2, 'lodsd': 4}[_cekirdek]
        _adim = -_b if cpu.df else _b
        if cpu.R['ecx'] == 0:
            cpu.eip = (insn.address + insn.size) & M32
        else:
            if _cekirdek.startswith('movs'):
                _v = cpu.mem_read(cpu.R['esi'], _b, cpu.eip)
                cpu.mem_write(cpu.R['edi'], _b, _v)
                cpu.R['esi'] = (cpu.R['esi'] + _adim) & M32
                cpu.R['edi'] = (cpu.R['edi'] + _adim) & M32
            elif _cekirdek.startswith('stos'):
                cpu.mem_write(cpu.R['edi'], _b,
                              cpu.get({1: 'al', 2: 'ax', 4: 'eax'}[_b]))
                cpu.R['edi'] = (cpu.R['edi'] + _adim) & M32
            else:
                cpu.set({1: 'al', 2: 'ax', 4: 'eax'}[_b],
                        cpu.mem_read(cpu.R['esi'], _b, cpu.eip))
                cpu.R['esi'] = (cpu.R['esi'] + _adim) & M32
            cpu.R['ecx'] = (cpu.R['ecx'] - 1) & M32
            cpu.eip = insn.address
        cpu.insn = nxt_n
        if nxt_v == ((cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)):
            eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        continue
    # ---- fs: TEB okuması (oracle) ----
    if 'fs:' in insn.op_str:
        cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
        cpu.eip = nxt_v[0]
        cpu.insn = nxt_n
        FS_ENJ.append({'insn': n, 'talimat': f'{insn.mnemonic} {insn.op_str}',
                       'segment': seg_adi})
        eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        continue
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        SAPMA_KAYIT.append({'insn': n, 'tur': 'CALISTIR', 'mesaj': str(exc),
                            'talimat': f'{insn.mnemonic} {insn.op_str}',
                            'segment': seg_adi})
        cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
        cpu.eip = nxt_v[0]
        cpu.insn = nxt_n
        cur_n, cur_v = nxt_n, nxt_v
        continue
    cpu.insn = nxt_n
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

    beklenen = nxt_v
    gercek = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
    if beklenen == gercek:
        eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        if islenen % 1_000_000 == 0:
            msj = (f'#{n:,} · eşleşme {sum(eslesme.values()):,} · '
                   f'sapma {len(SAPMA_KAYIT)} · commit {len(COMMIT_GORULEN)} '
                   f'· {time.time()-t0:.0f} sn')
            print(msj, flush=True)
            LOGFH.write(msj + '\n')
            LOGFH.flush()
        continue
    farkli = [REG_SIRA[i - 1] for i in range(9) if beklenen[i] != gercek[i]]
    # ---- rdtsc enjeksiyonu (8M sonrası beklenmez) ----
    if insn.mnemonic == 'rdtsc' and set(farkli) <= {'eax', 'edx'}:
        RDTSC_INJ.append({'insn': n, 'eax': hex(beklenen[1]),
                          'edx': hex(beklenen[4]), 'segment': seg_adi})
        cpu.R['eax'] = beklenen[1]
        cpu.R['edx'] = beklenen[4]
        eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        continue
    # ---- tohum-boşluğu doldurma ----
    bosluk_doldu = False
    try:
        if (insn.mnemonic in ('mov', 'movzx', 'movsx') and len(farkli) == 1
                and (']' in insn.op_str or 'ptr' in insn.op_str)):
            mn2, par2 = vm.parcala(insn)
            if (len(par2) == 2
                    and (par2[0] in vm.SUBREG or par2[0] in REG_SIRA)
                    and (']' in par2[1] or 'ptr' in par2[1])):
                adr, n_oku = vm.bellek_operand(par2[1], cpu)
                _imaj_ici = False
                for va, vs, ra, rs in vm.SEC:
                    if va <= (adr - 0x10000000) < va + max(vs, rs):
                        _imaj_ici = True
                        break
                if par2[0] in vm.SUBREG:
                    _imaj_ici = False
                hedef_bayt = set(range(adr, adr + n_oku))
                _bayat = bool(hedef_bayt & tohum_ad) and not _imaj_ici
                if ((not (hedef_bayt & (tohum_ad | yazilan_ad
                                           | yazilan_ad_emul))
                        and not _imaj_ici) or _bayat):
                    tam_ad = farkli[0]
                    iz_deger = beklenen[1 + REG_SIRA.index(tam_ad)]
                    bits2 = vm.boyut_bul(par2[0])
                    bek_deger = iz_deger & ((1 << bits2) - 1)
                    for k in range(n_oku):
                        cpu.mem[adr + k] = (bek_deger >> (8 * k)) & 0xFF
                        tohum_ad.add(adr + k)
                    BOSLUK.append({'insn': n, 'adres': hex(adr),
                                   'boyut': n_oku, 'deger': hex(bek_deger),
                                   'talimat': insn.mnemonic + ' ' + insn.op_str,
                                   'segment': seg_adi})
                    for r in REG_SIRA:
                        cpu.R[r] = onceki_durum[r]
                    cpu.eip = insn.address
                    devam2 = vm.calistir(cpu, insn)
                    cpu.insn = nxt_n
                    cpu.eip = (insn.address + insn.size) & M32 \
                        if devam2 else cpu.eip & M32
                    bosluk_doldu = True
    except Exception:
        bosluk_doldu = False
    if bosluk_doldu:
        gercek2 = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
        if nxt_v == gercek2:
            eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        continue
    # ---- çözümsüz sapma: kod-fark adayı + kaydet + senkronize ----
    _kf_aday = []
    try:
        ham8 = _gercek_img_read(insn.address, 8)
        if ham8 is not None:
            for _konum in range(min(insn.size, 6)):
                for _deger in range(256):
                    if ham8[_konum] == _deger:
                        continue
                    _yeni_ham = bytearray(ham8)
                    _yeni_ham[_konum] = _deger
                    try:
                        _ins2 = next(vm.md.disasm(bytes(_yeni_ham),
                                                  insn.address))
                    except StopIteration:
                        continue
                    for r in REG_SIRA:
                        cpu.R[r] = onceki_durum[r]
                    cpu.eip = insn.address
                    _devam2 = vm.calistir(cpu, _ins2)
                    _eip2 = (_ins2.address + _ins2.size) & M32 if _devam2 \
                        else cpu.eip & M32
                    _sonuc2 = (_eip2,) + tuple(cpu.R[r] for r in REG_SIRA)
                    if _sonuc2 == nxt_v:
                        _kf_aday.append({'konum': _konum,
                                         'statik': ham8[_konum],
                                         'aday': _deger,
                                         'talimat': f'{_ins2.mnemonic} '
                                                    f'{_ins2.op_str}'})
    except Exception:
        pass
    if _kf_aday:
        KOD_FARK.append({'insn': n, 'eip': hex(insn.address),
                         'statik': f'{insn.mnemonic} {insn.op_str}',
                         'adaylar': _kf_aday, 'segment': seg_adi})
    SAPMA_KAYIT.append({'insn': n, 'tur': 'YAZMAÇ', 'yazmaclar': farkli,
                        'talimat': f'{insn.mnemonic} {insn.op_str} @'
                                   f'{hex(insn.address)}',
                        'segment': seg_adi,
                        'kod_fark_aday': len(_kf_aday)})
    cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
    cpu.eip = nxt_v[0]
    cpu.insn = nxt_n
    cur_n, cur_v = nxt_n, nxt_v
    islenen += 1

iz_fh.close()
FAZ1_SON = {'ecx': cpu.R['ecx'], 'eax': cpu.R['eax'], 'edx': cpu.R['edx'],
            'eip': cpu.eip, 'insn': cpu.insn}
print(f'FAZ-1 bitti: {islenen:,} talimat · eşleşme '
      f'{sum(eslesme.values()):,} · beklenen commit {len(BEKLENEN_CRC)} crc '
      f'+ {len(BEKLENEN_FFBC)} ffbc · {time.time()-t0:.0f} sn', flush=True)

# ---- FAZ-2: SERBEST-KOŞU (iz yok) — bölge-66 öngörü testi ----
# cpu durumu = iz satır #16.000.000 (birebir kanıtlı) — talimat #16M'yi
# yürütmek üzere. Döngü-A boşluk tespiti: ≥1.000 talimat sessizlik sonrası
# ilk giriş = yeni yürüyüş-başı (EAX=taban, EDX=boyut).
serbest_dongu_a = []        # (insn, eax, edx) — yürüyüş-başları (boşluk-tespit)
SON_DONGU_A = None
serbest_hata = []
IZ_SON_KONTROL = {}
try:
    while cpu.insn < SERBEST_SINIR:
        if cpu.insn == 31_999_984:
            IZ_SON_KONTROL = {'eip': hex(cpu.eip), 'eax': hex(cpu.R['eax']),
                              'ecx': hex(cpu.R['ecx']), 'edx': hex(cpu.R['edx']),
                              'beklenen_iz': 'eip 10721d6d · eax 107b2754 · '
                                             'ecx 86faf975 · edx 003928ca'}
        if cpu.eip == DONGU_A:
            if SON_DONGU_A is None or cpu.insn - SON_DONGU_A > 1_000:
                serbest_dongu_a.append((cpu.insn, cpu.R['eax'],
                                        cpu.R['edx']))
            SON_DONGU_A = cpu.insn
        ham = fetch_read(cpu.eip, 16)
        if ham is None:
            serbest_hata.append({'insn': cpu.insn, 'tur': 'API-KAPI',
                                 'adres': hex(cpu.eip)})
            break
        try:
            insn = next(vm.md.disasm(ham, cpu.eip))
        except StopIteration:
            serbest_hata.append({'insn': cpu.insn, 'tur': 'DISASM',
                                 'adres': hex(cpu.eip)})
            break
        _mn = insn.mnemonic
        if _mn.startswith('rep ') and _mn.split()[-1] in (
                'movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
                'lodsb', 'lodsw', 'lodsd'):
            _cekirdek = _mn.split()[-1]
            _b = {'movsb': 1, 'movsw': 2, 'movsd': 4, 'stosb': 1, 'stosw': 2,
                  'stosd': 4, 'lodsb': 1, 'lodsw': 2, 'lodsd': 4}[_cekirdek]
            _adim = -_b if cpu.df else _b
            while cpu.R['ecx'] > 0 and cpu.insn < SERBEST_SINIR:
                if _cekirdek.startswith('movs'):
                    _v = cpu.mem_read(cpu.R['esi'], _b, cpu.eip)
                    cpu.mem_write(cpu.R['edi'], _b, _v)
                    cpu.R['esi'] = (cpu.R['esi'] + _adim) & M32
                    cpu.R['edi'] = (cpu.R['edi'] + _adim) & M32
                elif _cekirdek.startswith('stos'):
                    cpu.mem_write(cpu.R['edi'], _b,
                                  cpu.get({1: 'al', 2: 'ax', 4: 'eax'}[_b]))
                    cpu.R['edi'] = (cpu.R['edi'] + _adim) & M32
                else:
                    cpu.set({1: 'al', 2: 'ax', 4: 'eax'}[_b],
                            cpu.mem_read(cpu.R['esi'], _b, cpu.eip))
                    cpu.R['esi'] = (cpu.R['esi'] + _adim) & M32
                cpu.R['ecx'] = (cpu.R['ecx'] - 1) & M32
                cpu.insn += 1
            cpu.eip = (insn.address + insn.size) & M32 if cpu.R['ecx'] == 0 \
                else insn.address
            continue
        if 'fs:' in insn.op_str:
            serbest_hata.append({'insn': cpu.insn, 'tur': 'FS-TEB',
                                 'talimat': f'{insn.mnemonic} {insn.op_str}'})
            break
        if _mn == 'rdtsc':
            serbest_hata.append({'insn': cpu.insn, 'tur': 'RDTSC'})
            # rdtsc sonucu belirsiz — kaydet ve dur (motor default'u kalır)
            break
        try:
            devam = vm.calistir(cpu, insn)
        except Exception as exc:
            serbest_hata.append({'insn': cpu.insn, 'tur': 'CALISTIR',
                                 'mesaj': str(exc),
                                 'talimat': f'{insn.mnemonic} {insn.op_str}'})
            break
        cpu.insn += 1
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
except KeyboardInterrupt:
    pass

FAZ2_SON = {'ecx': cpu.R['ecx'], 'eax': cpu.R['eax'], 'edx': cpu.R['edx'],
            'eip': cpu.eip, 'insn': cpu.insn}
LOGFH.close()

# ---- bölge commit değer-düzeyi doğrulaması (faz-1) ----
crc_gorulen = [(c['insn'], int(c['deger'], 16)) for c in COMMIT_GORULEN
               if c['ad'] == hex(COMMIT_AD) and c['boyut'] == 4
               and c['eip'] == hex(COMMIT_CRC_EIP)]
ffbc_gorulen = [c['insn'] for c in COMMIT_GORULEN
                if c['eip'] == hex(COMMIT_FFBC_EIP)]
commit_karsilastirma = []
for i in range(max(len(BEKLENEN_CRC), len(crc_gorulen))):
    b = BEKLENEN_CRC[i] if i < len(BEKLENEN_CRC) else (None, None)
    g = crc_gorulen[i] if i < len(crc_gorulen) else (None, None)
    commit_karsilastirma.append({
        'beklenen_insn': b[0], 'gorulen_insn': g[0],
        'beklenen_crc': hex(b[1]) if b[1] is not None else None,
        'gorulen_crc': hex(g[1]) if g[1] is not None else None,
        'eslesti': (b[0] == g[0] and b[1] == g[1])})
ffbc_eslesti = (len(BEKLENEN_FFBC) == len(ffbc_gorulen)
                and all(a == b_ for a, b_ in
                        zip(BEKLENEN_FFBC, ffbc_gorulen)))

# ---- v422_3b tablosuyla çapraz kontrol (bölge 29-65) ----
t3b = json.load(open(f'{W}/v422_3b_bolge30_63.json'))
tablo_3b = [(t3b['bolge29']['commit_insn'],
             int(t3b['bolge29']['crc'], 16))]
tablo_3b += [(b['commit_insn'], int(b['crc'], 16))
             for b in t3b['bolge30_plus']]
capraz_3b = (tablo_3b == BEKLENEN_CRC)

# ---- faz-2: bölge-66 öngörü testi ----
ongoru = json.load(open(f'{W}/v422_bolge66_ongoru.json'))
crc_serbest = [(c['insn'], int(c['deger'], 16)) for c in COMMIT_SERBEST
               if c['ad'] == hex(COMMIT_AD) and c['boyut'] == 4
               and c['eip'] == hex(COMMIT_CRC_EIP)]
ffbc_serbest = [c['insn'] for c in COMMIT_SERBEST
                if c['eip'] == hex(COMMIT_FFBC_EIP)]
b66 = None
b67 = None
if len(crc_serbest) >= 1:
    b66 = {'commit_insn': crc_serbest[0][0], 'crc': hex(crc_serbest[0][1]),
           'ongoru_crc': ongoru['crc_ongoru'],
           'ongoru_insn': ongoru['commit_ongoru'],
           'crc_eslesti': crc_serbest[0][1] == int(ongoru['crc_ongoru'], 16),
           'insn_farki': crc_serbest[0][0] - ongoru['commit_ongoru']}
if len(crc_serbest) >= 2:
    b67 = {'commit_insn': crc_serbest[1][0], 'crc': hex(crc_serbest[1][1])}
# yürüyüş-başları: [0] = bölge-66 ORTA-yürüyüş işaretçisi (#16M süreklilik
# kanıtı: EAX=taban+26.048, EDX=4.562 beklenir); bölge-67 başı = bölge-66
# commit'inden SONRA ilk boşluk-girişi
yuruyus_67 = None
if crc_serbest:
    adaylar = [d for d in serbest_dongu_a if d[0] > crc_serbest[0][0]]
    if adaylar:
        i67, e67, d67 = adaylar[0]
        yuruyus_67 = {'yuruyus_basi': i67, 'taban': hex(e67), 'boyut': d67}

print(f'\n===== SONUÇ ({time.time()-t0:.0f} sn · faz-1 {islenen:,} + '
      f'faz-2 {cpu.insn - IZ_SONU:,} talimat) =====')
for lo, hi, ad in SEG:
    if toplam[ad]:
        print(f'  {ad:8s}: {eslesme[ad]:,}/{toplam[ad]:,} birebir')
print(f'API kapısı: {len(API_KAPI)} (beklenen 0) · rdtsc: {len(RDTSC_INJ)} '
      f'(beklenen 0) · fs-TEB: {len(FS_ENJ)} · tohum-boşluğu: {len(BOSLUK)}')
print(f'çözümsüz sapma: {len(SAPMA_KAYIT)} · kod-fark adayı: {len(KOD_FARK)}')
for s in SAPMA_KAYIT[:10]:
    print('  SAPMA:', s.get('tur'), s.get('insn'), s.get('yazmaclar'),
          s.get('talimat', ''), s.get('segment'))
print(f'\nBÖLGE COMMIT DOĞRULAMASI (29-65 beklenir):')
print(f'  crc: {sum(1 for c in commit_karsilastirma if c["eslesti"])}'
      f'/{len(commit_karsilastirma)} · ffbc dizisi eşleşti: {ffbc_eslesti}')
print(f'  v422_3b tablosuyla çapraz: {capraz_3b}')
for c in commit_karsilastirma[:40]:
    if not c['eslesti']:
        print(f'   ✗ insn {c["beklenen_insn"]}: bek {c["beklenen_crc"]} '
              f'/ gör {c["gorulen_crc"]} @ {c["gorulen_insn"]}')
print(f'\nFAZ-1 SON (@#16M öncesi durum): {FAZ1_SON}')
print(f'FAZ-2 SERBEST-KOŞU: commit {crc_serbest} · ffbc {ffbc_serbest}')
print(f'  döngü-A yürüyüş-başları: {serbest_dongu_a[:6]}')
print(f'  BÖLGE-66 TESTİ: {b66}')
print(f'  bölge-67 commit (bonus): {b67}')
print(f'  bölge-67 yürüyüş-başı: {yuruyus_67}')
print(f'  serbest-koşu hata: {serbest_hata}')

json.dump({'eslesme': dict(eslesme), 'toplam': dict(toplam),
           'api_kapi': API_KAPI, 'rdtsc': RDTSC_INJ, 'fs_enjeksiyon': FS_ENJ,
           'bosluk_sayi': len(BOSLUK), 'bosluk_ilk30': BOSLUK[:30],
           'sapma_kayit': SAPMA_KAYIT[:200], 'sapma_sayi': len(SAPMA_KAYIT),
           'kod_fark': KOD_FARK,
           'beklenen_crc': [(n, hex(v)) for n, v in BEKLENEN_CRC],
           'beklenen_ffbc': BEKLENEN_FFBC,
           'commit_karsilastirma': commit_karsilastirma,
           'ffbc_eslesti': ffbc_eslesti, 'capraz_3b': capraz_3b,
           'faz1_son': {k: hex(v) if k != 'insn' else v
                        for k, v in FAZ1_SON.items()},
           'faz2_son': {k: hex(v) if k != 'insn' else v
                        for k, v in FAZ2_SON.items()},
           'faz2_commit_crc': [(n, hex(v)) for n, v in crc_serbest],
           'faz2_ffbc': ffbc_serbest,
           'faz2_dongu_a_baslari': [(n, hex(a), d) for n, a, d
                                    in serbest_dongu_a[:200]],
           'bolge66_test': b66, 'bolge67_commit': b67,
           'bolge67_yuruyus_basi': yuruyus_67,
         'iz_son_kontrol_31999984': IZ_SON_KONTROL,
           'serbest_hata': serbest_hata,
           'sure_sn': round(time.time() - t0, 1)},
          open(f'{W}/v423_1d_mob_bolge84.json', 'w'), indent=1)
print(f'→ v423_1d_mob_bolge84.json')
