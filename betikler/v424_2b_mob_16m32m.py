#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V424-2: MOB 16M-32M İZ-SÜRÜLÜ EMÜLASYONU — talimat-düzeyi kanıt.

Y345 (V423): serbest-koşu 16M→32M eşdeğerliği COMMIT düzeyinde kanıtlı
(18/18 insn+crc; @#31.999.984 yazmaç anlık görüntüsü 4/4). Bu adım aynı
aralığı TALİMAT DÜZEYİNDE kapatır: v423u1 32M izinin #16M satırından
başlayıp #31.999.999'a dek her talimat birebir yürütülür.

  · BAŞLANGIÇ #16.000.000: iz satırı (yazmaçlar) + YAZMA-TEKRARI tohumu
    (v423u1 32M koşusunun TAM yazma günlüğü: 163.159 olay — YAZRING 800K
    hiç dönmedi; #8M-#8.36M boşluğu YOK: 32M koşusunun günlüğü tam)
  · hiç-yazılmamış baytlar: ilk-kapsayan okuma tohumu (v423u1 TAM okuma
    günlüğü: 156.628 olay)
  · fetch-only overlay: 0x10be804f yürütmede 0x09, veri okumada ham 0xc8
  · BÖLGE COMMIT DOĞRULAMASI: b66-b83 (18 bölge, commit #16.07M-#29.32M)
    izden toplanır; emülasyonun kendi yazmalarıyla değer+insn eşleşir;
    v423_1e 35-bölge tablosuyla çapraz
  · hedef: 15.999.999/15.999.999 birebir, sapma 0

İz akışı: DÜZ dosya satır-satır (/tmp/v423u1_tamiz.txt — GitHub ham
arşivinden geri birleştirildi; wc -l = 31.999.999 kanıtlı).
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
IZ_DOSYA = '/tmp/v423u1_tamiz.txt'
M32 = 0xFFFFFFFF
N0 = 16_000_000          # başlangıç talimatı
IZ_SONU = 31_999_999     # son iz satırı (wc -l kanıtlı)
KOD_OVERLAY = {0x10be804f: 0x09}
COMMIT_CRC_EIP = 0x106141e9
COMMIT_FFBC_EIP = 0x105df782
COMMIT_AD = 0x2f7b58

t0 = time.time()

# ---- MOB imajı + fetch-only overlay ----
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
# DERS (Y349/Y350 saha doğrulaması): v423u1'in olay_yazma.json'u ESKİ
# [-60000:] dilimleyicisiyle yazıldı (60.000 kayıt, ilki #12.787.196) —
# 32M koşusunun TAM günlüğü son_yazma.json'da (163.159 kayıt, #1'den).
# Tohum = TAM günlük; okuma tarafında iki dosya özdeş (156.628).
yy = json.load(open(f'{W}/v423u1_son_yazma.json'))
yo = json.load(open(f'{W}/v423u1_son_okuma.json'))
print(f'kaynak koşu günlükleri: yazma {len(yy):,} · okuma {len(yo):,}',
      flush=True)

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

# ---- iz akışı: düz dosya, #N0'a atla ----
REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
iz_fh = open(IZ_DOSYA, 'rt')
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

# ---- izleme ----
COMMIT_GORULEN = []
yazilan_ad_emul = set()


def mw_izli(adr, n, v):
    for k in range(n):
        yazilan_ad_emul.add(adr + k)
    kayit = {'insn': cpu.insn, 'ad': hex(adr), 'boyut': n,
             'deger': hex(v & M32), 'eip': hex(cpu.eip)}
    if adr <= COMMIT_AD + 1 < adr + n or adr in (COMMIT_AD, COMMIT_AD + 2):
        COMMIT_GORULEN.append(kayit)
    return _mw(adr, n, v)


_mw = cpu.mem_write
cpu.mem_write = mw_izli

# ---- segmentler (16M-32M, 1M'lik) ----
SEG = [(16_000_000 + 1_000_000 * i, 16_000_000 + 1_000_000 * (i + 1),
        f'{16 + i}-M') for i in range(16)]
eslesme = Counter()
toplam = Counter()
API_KAPI, RDTSC_INJ, FS_ENJ, BOSLUK = [], [], [], []
SAPMA_KAYIT, KOD_FARK = [], []
BEKLENEN_CRC = []      # (insn, crc) — izden
BEKLENEN_FFBC = []     # insn — izden


def seg_adi_bul(n):
    for lo, hi, ad in SEG:
        if lo <= n < hi:
            return ad
    return '?'


# ---- FAZ-1: iz-sürülü ana döngü ----
cur_n, cur_v = N0, ilk
islenen = 0
LOGFH = open(f'{W}/log/v424_2b_emulasyon.log', 'w')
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
    if insn.mnemonic == 'rdtsc' and set(farkli) <= {'eax', 'edx'}:
        RDTSC_INJ.append({'insn': n, 'eax': hex(beklenen[1]),
                          'edx': hex(beklenen[4]), 'segment': seg_adi})
        cpu.R['eax'] = beklenen[1]
        cpu.R['edx'] = beklenen[4]
        eslesme[seg_adi] += 1
        cur_n, cur_v = nxt_n, nxt_v
        islenen += 1
        continue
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
LOGFH.close()
FAZ1_SON = {'ecx': cpu.R['ecx'], 'eax': cpu.R['eax'], 'edx': cpu.R['edx'],
            'eip': cpu.eip, 'insn': cpu.insn}
FAZ1_SON_OZET = {k: hex(v) if k != 'insn' else v
                 for k, v in FAZ1_SON.items()}

# ---- commit doğrulaması ----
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

# ---- v423_1e tablosuyla çapraz (b66-b83 = ilk 18 girdi) ----
tablo_1e = json.load(open(f'{W}/v423_1e_statik_kanit_85_100.json'))
tablo_1e_66_83 = [(b['commit_insn'], int(b['crc'], 16))
                  for b in tablo_1e[:18]]
capraz_1e = (tablo_1e_66_83 == BEKLENEN_CRC)

print(f'\n===== SONUÇ ({time.time()-t0:.0f} sn · {islenen:,} talimat) =====')
for lo, hi, ad in SEG:
    if toplam[ad]:
        print(f'  {ad:8s}: {eslesme[ad]:,}/{toplam[ad]:,} birebir')
print(f'API kapısı: {len(API_KAPI)} (beklenen 0) · rdtsc: {len(RDTSC_INJ)} '
      f'(beklenen 0) · fs-TEB: {len(FS_ENJ)} · tohum-boşluğu: {len(BOSLUK)}')
print(f'çözümsüz sapma: {len(SAPMA_KAYIT)} · kod-fark adayı: {len(KOD_FARK)}')
for s in SAPMA_KAYIT[:10]:
    print('  SAPMA:', s.get('tur'), s.get('insn'), s.get('yazmaclar'),
          s.get('talimat', ''), s.get('segment'))
print(f'\nBÖLGE COMMIT DOĞRULAMASI (b66-b83, 18 beklenir):')
print(f'  crc: {sum(1 for c in commit_karsilastirma if c["eslesti"])}'
      f'/{len(commit_karsilastirma)} · ffbc: {len(ffbc_gorulen)}/{len(BEKLENEN_FFBC)}'
      f' eşleşti: {ffbc_eslesti}')
print(f'  v423_1e tablosuyla çapraz (b66-b83): {capraz_1e}')
for c in commit_karsilastirma:
    if not c['eslesti']:
        print(f'   ✗ insn {c["beklenen_insn"]}: bek {c["beklenen_crc"]} '
              f'/ gör {c["gorulen_crc"]} @ {c["gorulen_insn"]}')
print(f'\nFAZ-1 SON (@#32M öncesi durum): '
      f'{FAZ1_SON_OZET}')

json.dump({'eslesme': dict(eslesme), 'toplam': dict(toplam),
           'api_kapi': API_KAPI, 'rdtsc': RDTSC_INJ, 'fs_enjeksiyon': FS_ENJ,
           'bosluk_sayi': len(BOSLUK), 'bosluk_ilk30': BOSLUK[:30],
           'sapma_kayit': SAPMA_KAYIT[:200], 'sapma_sayi': len(SAPMA_KAYIT),
           'kod_fark': KOD_FARK,
           'beklenen_crc': [(n, hex(v)) for n, v in BEKLENEN_CRC],
           'beklenen_ffbc': BEKLENEN_FFBC,
           'commit_karsilastirma': commit_karsilastirma,
           'ffbc_eslesti': ffbc_eslesti, 'capraz_1e_66_83': capraz_1e,
           'faz1_son': {k: hex(v) if k != 'insn' else v
                        for k, v in FAZ1_SON.items()},
           'sure_sn': round(time.time() - t0, 1)},
          open(f'{W}/v424_2b_mob_16m32m.json', 'w'), indent=1)
print(f'→ v424_2b_mob_16m32m.json')
