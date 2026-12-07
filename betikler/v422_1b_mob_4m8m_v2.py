#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V422-1b: MOB 4M-8M EMÜLASYONU rev2 — FETCH-ONLY OVERLAY.
V422-1a bulgusu: 0x10be804f baytı YÜRÜTMEDE 0x09'a deşifre edilir
(V418-#9 fetch-kanalı) ama VERİ OKUMASINDA ham 0xc8 kalır (bölge-20 CRC
yürüyüşü izdeki ESI=0xc8 @#5.043.504). Düzeltme: overlay yalnız EIP-fetch
(disasm) kanalına; veri okumaları ham imajdan. Beklenen: 4M/4M sapma 0.

V421-3a 1M-4M'i kapattı (3M/3M birebir, çözümsüz sapma 0). v421t7 8M izi
ile 4M sonrası KALAN 4M talimat emüle edilir:

  · BAŞLANGIÇ #4.000.000: iz satırından yazmaçlar + YAZMA-TEKRARI tohumu
    (8M koşusunun TAM yığın-yazma günlüğü: 60.000 yazma; ≤4M olanlar
    sırada tekrarlanır → #4M anında yığın durumu HASSAS)
  · hiç-yazılmamış baytlar: ilk-kapsayan okuma tohumu (tüm koşu)
  · 4M sonrası API YOK (son api #227.181) · rdtsc YOK (son #532.453) —
    saf hesap fazı; sapma = motor hatası veya kod-fark
  · BÖLGE COMMIT DOĞRULAMASI: 0x2f7b58←crc (EIP 0x106141e9) ve
    0x2f7b5a←0xffbc (EIP 0x105df782) — 4M+ 12 crc + 12 ffbc beklenir
    (bölge 17-28; bölge-17 öngörüsü crc 0x84b1e915 @#4.240.693)
  · EK: 8M sonundaki ECX = bölge-29 yürüyüşünün ara-CRC'si (yürüyüş 544.
    baytta kesildi — statik önek-CRC ile karşılaştırılır)

İz akışı: DÜZ dosya satır-satır (710 MB dekomprese; gzip maliyeti yok).
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
N0 = 4_000_000          # başlangıç talimatı
KOD_OVERLAY = {0x10be804f: 0x09}
COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
COMMIT_AD = 0x2f7b58

t0 = time.time()

# ---- MOB imajı + overlay (v420_4a/v421_3a ile aynı) ----
_gercek_img_read = vm.img_read


def overlay_img_read(adres, n):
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


# FETCH-ONLY: vm.img_read HAM kalır (veri okumaları ham 0xc8 okur);
# overlay yalnız disasm fetch'inde uygulanır (V422-1b)
print('motor: MOB imajı · overlay 0x10be804f→0x09 YALNIZ fetch kanalı',
      flush=True)


def fetch_read(adres, n):
    ham = _gercek_img_read(adres, n)
    if ham is None:
        return None
    if any(a in KOD_OVERLAY for a in range(adres, adres + n)):
        ham = bytearray(ham)
        for k2 in range(n):
            a = adres + k2
            if a in KOD_OVERLAY:
                ham[k2] = KOD_OVERLAY[a]
        return bytes(ham)
    return ham

# ---- olay günlükleri (8M koşusunun TAM yığın kanalları) ----
yy = json.load(open(f'{W}/v421t7_olay_yazma.json'))   # (insn,ad,boyut,deger,eip)
yo = json.load(open(f'{W}/v421t7_olay_okuma.json'))   # (insn,ad,deger,eip)
print(f'yazma olayı: {len(yy):,} · okuma olayı: {len(yo):,}', flush=True)

beklenen_crc = [(n, int(v, 16)) for n, a, s, v, e in yy
                if int(e, 16) == COMMIT_CRC_EIP and n > N0]
beklenen_ffbc = [n for n, a, s, v, e in yy
                 if int(e, 16) == COMMIT_FFBC_EIP and n > N0]
print(f'beklenen commit (4M sonrası): {len(beklenen_crc)} crc · '
      f'{len(beklenen_ffbc)} 0xffbc', flush=True)

# ---- tohum: yazma-tekrarı (≤N0) + ilk-kapsayan okuma (hiç-yazılmayan) ----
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
iz_fh = open(f'{W}/v421t7_tamiz.txt', 'rt')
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
COMMIT_GORULEN = []
yazilan_ad_emul = set()


def mw_izli(adr, n, v):
    for k in range(n):
        yazilan_ad_emul.add(adr + k)
    if adr <= COMMIT_AD + 1 < adr + n or adr in (COMMIT_AD, COMMIT_AD + 2):
        COMMIT_GORULEN.append({'insn': cpu.insn, 'ad': hex(adr), 'boyut': n,
                               'deger': hex(v & M32), 'eip': hex(cpu.eip)})
    return _mw(adr, n, v)


_mw = cpu.mem_write
cpu.mem_write = mw_izli

# ---- segmentler ----
SEG = [(4_000_000 + 500_000 * i, 4_000_000 + 500_000 * (i + 1),
        f'{4 + i/2:.1f}M-{4.5 + i/2:.1f}M') for i in range(8)]
eslesme = Counter()
toplam = Counter()

API_KAPI, RDTSC_INJ, FS_ENJ, BOSLUK = [], [], [], []
SAPMA_KAYIT, KOD_FARK = [], []
SON_IZ = []
SON_ECX = None      # bölge-29 yürüyüş ara-CRC'si (8M sonu)


def seg_adi_bul(n):
    for lo, hi, ad in SEG:
        if lo <= n < hi:
            return ad
    return '?'


# ---- ana döngü (akış: cur + nxt) — v421_3a ile birebir aynı model ----
cur_n, cur_v = N0, ilk
islenen = 0
LOGFH = open(f'{W}/log/v422_1b_emulasyon.log', 'w')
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
        SON_IZ.append((n, _mn))
        if len(SON_IZ) > 12:
            SON_IZ.pop(0)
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
    SON_IZ.append((n, f'{insn.mnemonic} {insn.op_str}'))
    if len(SON_IZ) > 12:
        SON_IZ.pop(0)

    beklenen = nxt_v
    gercek = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
    if beklenen == gercek:
        eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        if islenen % 500_000 == 0:
            msj = (f'#{n:,} · eşleşme {sum(eslesme.values()):,} · '
                   f'sapma {len(SAPMA_KAYIT)} · commit {len(COMMIT_GORULEN)} '
                   f'· {time.time()-t0:.0f} sn')
            print(msj, flush=True)
            LOGFH.write(msj + '\n')
            LOGFH.flush()
        continue
    farkli = [REG_SIRA[i - 1] for i in range(9) if beklenen[i] != gercek[i]]
    # ---- rdtsc enjeksiyonu (4M sonrası beklenmez) ----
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
    # ---- çözümsüz sapma: kod-fark adayı ara + kaydet + senkronize ----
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
                        'kod_fark_aday': len(_kf_aday),
                        'son_iz': [f'#{a} {b}' for a, b in SON_IZ[-6:]]})
    cpu.R.update(**dict(zip(REG_SIRA, nxt_v[1:])))
    cpu.eip = nxt_v[0]
    cpu.insn = nxt_n
    cur_n, cur_v = nxt_n, nxt_v
    islenen += 1

SON_ECX = cpu.R['ecx']   # 8M sonundaki CRC yazmacı (bölge-29 ara)
SON_EAX = cpu.R['eax']   # yürüyüş imleci (bölge-29 taban + kaçıncı bayt)
SON_EDX = cpu.R['edx']   # kalan bayt sayacı
iz_fh.close()
LOGFH.close()

# ---- bölge commit değer-düzeyi doğrulaması (EIP filtreli) ----
crc_gorulen = [(c['insn'], int(c['deger'], 16)) for c in COMMIT_GORULEN
               if c['ad'] == hex(COMMIT_AD) and c['boyut'] == 4
               and c['eip'] == hex(COMMIT_CRC_EIP)]
ffbc_gorulen = [c['insn'] for c in COMMIT_GORULEN
                if c['eip'] == hex(COMMIT_FFBC_EIP)]
# Sayaç geleneği: yazma-günlüğü insn = emülasyon insn + 1 (kanıtlanmış)
commit_karsilastirma = []
for (n_b, v_b), (n_g, v_g) in zip(beklenen_crc, crc_gorulen):
    commit_karsilastirma.append({
        'beklenen_insn': n_b, 'gorulen_insn': n_g,
        'beklenen_crc': hex(v_b), 'gorulen_crc': hex(v_g),
        'eslesti': (v_b == v_g and n_b - n_g == 1)})
ffbc_eslesti = (len(beklenen_ffbc) == len(ffbc_gorulen)
                and all(n_b - n_g == 1 for n_b, n_g in
                        zip(beklenen_ffbc, ffbc_gorulen)))

print(f'\n===== SONUÇ ({time.time()-t0:.0f} sn · {islenen:,} talimat) =====')
for lo, hi, ad in SEG:
    if toplam[ad]:
        print(f'  {ad:22s}: {eslesme[ad]:,}/{toplam[ad]:,} birebir')
print(f'API kapısı: {len(API_KAPI)} (beklenen 0) · rdtsc: {len(RDTSC_INJ)} '
      f'(beklenen 0) · fs-TEB: {len(FS_ENJ)} · tohum-boşluğu: {len(BOSLUK)}')
print(f'çözümsüz sapma: {len(SAPMA_KAYIT)} · kod-fark adayı: {len(KOD_FARK)}')
for kf in KOD_FARK[:10]:
    print('  KOD-FARK:', kf['insn'], kf['eip'], kf['statik'], '→',
          [(a['konum'], hex(a['statik']), hex(a['aday']), a['talimat'])
           for a in kf['adaylar'][:4]])
for s in SAPMA_KAYIT[:20]:
    print('  SAPMA:', s.get('tur'), s.get('insn'), s.get('yazmaclar'),
          s.get('talimat', ''), s.get('segment'))
print(f'\nBÖLGE COMMIT DOĞRULAMASI (17-28):')
print(f'  crc: {sum(1 for c in commit_karsilastirma if c["eslesti"])}'
      f'/{len(commit_karsilastirma)} · 0xffbc dizisi eşleşti: {ffbc_eslesti}')
for c in commit_karsilastirma:
    print(f'   insn {c["beklenen_insn"]:>9,}: {c["beklenen_crc"]} '
          f'{"✓" if c["eslesti"] else "✗ görülen " + c["gorulen_crc"]}')
print(f'\n8M SONU DURUM: ECX={SON_ECX:#x} (bölge-29 ara-CRC?) · '
      f'EAX={SON_EAX:#x} · EDX={SON_EDX:#x}')

json.dump({'eslesme': dict(eslesme), 'toplam': dict(toplam),
           'api_kapi': API_KAPI, 'rdtsc': RDTSC_INJ, 'fs_enjeksiyon': FS_ENJ,
           'bosluk_sayi': len(BOSLUK), 'bosluk_ilk30': BOSLUK[:30],
           'sapma_kayit': SAPMA_KAYIT[:200], 'sapma_sayi': len(SAPMA_KAYIT),
           'kod_fark': KOD_FARK,
           'commit_karsilastirma': commit_karsilastirma,
           'ffbc_eslesti': ffbc_eslesti,
           'commit_gorulen_tum': COMMIT_GORULEN,
           'son_durum': {'ecx': hex(SON_ECX), 'eax': hex(SON_EAX),
                         'edx': hex(SON_EDX)},
           'sure_sn': round(time.time() - t0, 1)},
          open(f'{W}/v422_1b_mob_4m8m.json', 'w'), indent=1)
print(f'→ v422_1b_mob_4m8m.json')
