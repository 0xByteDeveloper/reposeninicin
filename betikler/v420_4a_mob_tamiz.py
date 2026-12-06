#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-4a: MOB TAM-İZ EMÜLASYONU — KOD-FARK ENVANTERİNİN TAMAMLANMASI
(V420 önerisi madde 4).

V418-4a penceresi (#546.900-#973.042) 426.143 talimatta 426.142 birebir
oynatılmıştı. Bu betik KALAN aralıkları kapatır: #1→#546.900 (baş: init +
yürüyüşler + kapılar) ve #973.042→#999.999 (kuyruk: bölge-4 sonu + bölge-5
başı) — tek geçişte 1→999.999, oracle-güdümlü mekanizmalarla:
  · API kapıları (4 adet, iz-dışı EIP — tek satır): iz durum enjeksiyonu
  · rdtsc (30 adet, baş bölgesinde): eax iz değerinden
  · tohum-boşluğu doldurma (V419-3e mekanizması)
  · bilinen kod-overlay 0x10be804f→0x09 (Y311/V418-4d)
  · motor #11 (bsf/bsr PF/SF — V420-2a/2b/2c) — 0-546.9k'daki 2 cmovp
    pini (#171.305, #303.520) ve 7 SF pini DOĞAL doğrulanır
  · çözümsüz sapmada: kaydet + izle yeniden senkronize (re-sync) —
    TÜM sapma noktaları envanter için toplanır
  · SAPMA-SONRASI KOD-FARK ANALİZİ: her sapma yerinde tek-bayt yamalar
    (8 konum × 256 değer) denenir — iz-sonraki durumu üreten yama = kod-fark
    adayı (0x10be804f yöntemi, V418-4d)
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
N0 = 1
SON = 999_999
KOD_OVERLAY = {0x10be804f: 0x09}

t0 = time.time()

# ---- MOB imajı (v380 zaten MOB yüklü; overlay uygula) ----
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


vm.img_read = overlay_img_read
print(f'motor: MOB imajı + overlay { {hex(k): hex(v) for k, v in KOD_OVERLAY.items()} }')

# ---- iz (tam 1M) ----
iz = {}
with open(f'{W}/v415t1_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            iz[n] = tuple(int(x, 16) for x in p[1:10])
print(f'iz: {len(iz)} satır · {time.time()-t0:.0f} sn', flush=True)

# ---- tohum: ilk-kapsayan okuma (tüm okuma olayları) ----
yo = json.load(open(f'{W}/v415t1_olay_okuma.json'))
tohum = {}
for i, a, v, e_ in yo:
    a_, v_ = int(a, 16), int(v, 16)
    for k in range(4):
        if (a_ + k) not in tohum:
            tohum[a_ + k] = (v_ >> (8 * k)) & 0xFF
print(f'okuma olayı: {len(yo)} · tohum: {len(tohum)} bayt', flush=True)

# ---- CPU kurulumu: iz satır #1 ----
REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
cpu = vm.CPU()
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
for a, b_ in tohum.items():
    cpu.mem[a] = b_
# V420-4a: IAT ön-tohumu — harness koşu-öncesi doldurdu, okuma olayına
# düşmüyor (iz-dışı API satırlarından türetildi: 0x105cd090 = GetModuleHandleA)
cpu.mem[0x105cd090] = 0x50
cpu.mem[0x105cd091] = 0x2b
cpu.mem[0x105cd092] = 0x80
cpu.mem[0x105cd093] = 0x77
# 0x105cd068 = LocalAlloc (iz #58.887: mov ecx,[0x105cd068] → 0x77802e80)
cpu.mem[0x105cd068] = 0x80
cpu.mem[0x105cd069] = 0x2e
cpu.mem[0x105cd06a] = 0x80
cpu.mem[0x105cd06b] = 0x77
# V420-4a rev3: NTDLL İMAJI TOHUMU — harness'in build_win7_ntdll inşası
# (v372_ntdll_win7 · deterministik ✓ · MZ=0x5a4d · e_lfanew=0x40 ·
#  export RVA=0x1000 boyut=0xd80e — iz-pinleri #151.385 edx=0x77c00040 ve
#  #151.396 edx=0xd80e ile birebir). PE-yürüyüşü (MZ kontrolü, e_lfanew,
#  export dizisi, isim tablosu) artık DOĞAL çalışır — oracle'sız.
import importlib.util as _ilu
_spec_n = _ilu.spec_from_file_location(
    'v372n', '/home/z/my-project/scripts/v372_ntdll_win7.py')
_v372n = _ilu.module_from_spec(_spec_n)
_spec_n.loader.exec_module(_v372n)
_nt_img, _nt_stub, _nt_meta = _v372n.build_win7_ntdll(0x77C00000)
for _ofs, _bayt in enumerate(_nt_img):
    cpu.mem[0x77C00000 + _ofs] = _bayt
print(f'ntdll tohumu: {len(_nt_img):,} bayt @0x77C00000 '
      f'(stub {len(_nt_stub)}) · {time.time()-t0:.0f} sn', flush=True)
# V420-4a rev4: SAHTE KERNEL32 (0x77800000) + USER32 (0x77a00000) tohumu —
# v367b_fake_modules.make_module_image inşası, iz-pinleriyle DOĞRULANDI:
#   MZ/e_lfanew=0x40/export RVA=0x1000/boyut=0x7d6 (iz #216.064-079) ·
#   LocalAlloc=0x77802e80 · GetModuleHandleA=0x77802b50 ·
#   IsWow64Process=0x77802e10 (api_insn iz-günlüğü ile birebir)
from v367b_fake_modules import make_module_image, K32_EXPORTS, U32_EXPORTS
_k32_img, _k32_stub = make_module_image(0x77800000, 'kernel32.dll', K32_EXPORTS)
for _ofs, _bayt in enumerate(_k32_img):
    cpu.mem[0x77800000 + _ofs] = _bayt
_u32_img, _ = make_module_image(0x77a00000, 'user32.dll', U32_EXPORTS)
for _ofs, _bayt in enumerate(_u32_img):
    cpu.mem[0x77a00000 + _ofs] = _bayt
assert _k32_stub.get('LocalAlloc') == 0x77802e80
assert _k32_stub.get('GetModuleHandleA') == 0x77802b50
assert _k32_stub.get('IsWow64Process') == 0x77802e10
print(f'kernel32 tohumu: {len(_k32_img):,} B @0x77800000 (stub eşleşti ✓) · '
      f'user32: {len(_u32_img):,} B @0x77a00000 · {time.time()-t0:.0f} sn',
      flush=True)
cpu.eip = eip0
cpu.insn = N0

# ---- izleme ----
YAZILAN = set()
_mw = cpu.mem_write


def mw_izli(adr, n, v):
    for k in range(n):
        YAZILAN.add(adr + k)
    return _mw(adr, n, v)
cpu.mem_write = mw_izli
TOHUM_AD = set(tohum.keys())

SEG = [(1, 546_900, 'baş'), (546_900, 973_042, 'orta(V418)'),
       (973_042, 1_000_000, 'kuyruk')]
API_KAPI = []        # (insn, adres)
RDTSC_INJ = []       # (insn, eax)
FS_ENJ = []          # fs: TEB okumaları (oracle)
BOSLUK = []          # tohum-boşlukları
SAPMA_KAYIT = []     # çözümsüz sapmalar (re-sync noktaları)
KOD_FARK = []        # tek-bayt yama adayları (statik ≠ çalışma-zamanı)
eslesme = Counter()
toplam = Counter()
for lo, hi, ad in SEG:
    toplam[ad] = sum(1 for k in iz if lo <= k < hi)
seg_adi = None

SON_IZ = []
for n in sorted(iz):
    for lo, hi, ad in SEG:
        if lo <= n < hi:
            seg_adi = ad
            break
    eip_b = iz[n][0]
    # ---- API KAPISI: iz-dışı EIP → tek satır atla, iz durum enjekte ----
    if cpu.eip != eip_b:
        # re-sync modunda EIP ayrımı: sapma kaydettik mi?
        # (aşağıda çözümsüz sapma → izle senkron → bu noktada eşleşmeli;
        #  eşleşmiyorsa bu bir sapma-kaydıydı)
        SAPMA_KAYIT.append({'insn': n, 'tur': 'EIP', 'motor': hex(cpu.eip),
                            'iz': hex(eip_b)})
        # yeniden senkronize
        (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s, esp_s,
         ebp_s) = iz[n]
        cpu.R.update(eax=eax_s, ebx=ebx_s, ecx=ecx_s, edx=edx_s, esi=esi_s,
                     edi=edi_s, esp=esp_s, ebp=ebp_s)
        cpu.eip = eip_s
        cpu.insn = n
        continue
    ham = vm.img_read(cpu.eip, 16)
    if ham is None:
        API_KAPI.append({'insn': n, 'adres': hex(cpu.eip)})
        # API tek satır: sonraki iz satırından devam
        if n + 1 in iz:
            (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s, esp_s,
             ebp_s) = iz[n + 1]
            cpu.R.update(eax=eax_s, ebx=ebx_s, ecx=ecx_s, edx=edx_s,
                         esi=esi_s, edi=edi_s, esp=esp_s, ebp=ebp_s)
            cpu.eip = eip_s
            cpu.insn = n + 1
        continue
    try:
        insn = next(vm.md.disasm(ham, cpu.eip))
    except StopIteration:
        SAPMA_KAYIT.append({'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip)})
        if n + 1 in iz:
            cpu.R.update(**dict(zip(REG_SIRA, iz[n + 1][1:])))
            cpu.eip = iz[n + 1][0]
            cpu.insn = n + 1
        continue
    onceki_durum = {r: cpu.R[r] for r in REG_SIRA}
    # ---- V420-4a: rep string talimatları — iz satır-başına BİR tekrar ----
    _mn = insn.mnemonic
    if _mn.startswith('rep ') and _mn.split()[-1] in (
            'movsb', 'movsw', 'movsd', 'stosb', 'stosw', 'stosd',
            'lodsb', 'lodsw', 'lodsd'):
        _cekirdek = _mn.split()[-1]
        _b = {'movsb': 1, 'movsw': 2, 'movsd': 4, 'stosb': 1, 'stosw': 2,
              'stosd': 4, 'lodsb': 1, 'lodsw': 2, 'lodsd': 4}[_cekirdek]
        _adim = -_b if cpu.df else _b
        if cpu.R['ecx'] == 0:
            # İZ MODELİ: ecx=0 durum satırı — ESKİ EIP ile loglanır; EIP şimdi ilerler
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
            # ecx 0'a düşse bile EIP sabit kalır (ecx=0 satırı eski EIP ister)
            cpu.eip = insn.address
        cpu.insn = n + 1
        SON_IZ.append((n, _mn))
        if len(SON_IZ) > 12:
            SON_IZ.pop(0)
        sonraki_n = n + 1
        if sonraki_n in iz and iz[sonraki_n] == \
                ((cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)):
            eslesme[seg_adi] += 1
        continue
    # ---- V420-4a: FS-bölge okumaları (TEB) — motor FS tabanı bilmiyor ----
    if 'fs:' in insn.op_str:
        # oracle enjeksiyonu: hedef yazmacı iz değerinden (dış giriş gibi)
        sonraki_n = n + 1
        if sonraki_n in iz:
            beklenen_f = iz[sonraki_n]
            cpu.R.update(**dict(zip(REG_SIRA, beklenen_f[1:])))
            cpu.eip = beklenen_f[0]
            cpu.insn = sonraki_n
            FS_ENJ.append({'insn': n, 'talimat': f'{insn.mnemonic} '
                                                  f'{insn.op_str}'})
            eslesme[seg_adi] += 1
        continue
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        SAPMA_KAYIT.append({'insn': n, 'tur': 'CALISTIR', 'mesaj': str(exc),
                            'talimat': f'{insn.mnemonic} {insn.op_str}'})
        if n + 1 in iz:
            cpu.R.update(**dict(zip(REG_SIRA, iz[n + 1][1:])))
            cpu.eip = iz[n + 1][0]
            cpu.insn = n + 1
        continue
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32

    SON_IZ.append((n, f'{insn.mnemonic} {insn.op_str}'))
    if len(SON_IZ) > 12:
        SON_IZ.pop(0)

    sonraki_n = n + 1
    if sonraki_n not in iz:
        break
    beklenen = iz[sonraki_n]
    gercek = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
    if beklenen == gercek:
        eslesme[seg_adi] += 1
        continue
    farkli = [REG_SIRA[i - 1] for i in range(9)
              if beklenen[i] != gercek[i]]
    # ---- RDTSC enjeksiyonu ----
    if insn.mnemonic == 'rdtsc' and set(farkli) <= {'eax', 'edx'}:
        RDTSC_INJ.append({'insn': n, 'eax': hex(beklenen[1]),
                          'edx': hex(beklenen[4])})
        cpu.R['eax'] = beklenen[1]
        cpu.R['edx'] = beklenen[4]
        eslesme[seg_adi] += 1
        continue
    # ---- tohum-boşluğu doldurma (MOV alt-reg, bellek kaynak) ----
    bosluk_doldu = False
    try:
        if (insn.mnemonic in ('mov', 'movzx', 'movsx') and len(farkli) == 1
                and (']' in insn.op_str or 'ptr' in insn.op_str)):
            mn2, par2 = vm.parcala(insn)
            if (len(par2) == 2
                    and (par2[0] in vm.SUBREG or par2[0] in REG_SIRA)
                    and (']' in par2[1] or 'ptr' in par2[1])):
                adr, n_oku = vm.bellek_operand(par2[1], cpu)
                # V420-4a: 32-bit MOV genişletmesi YALNIZ imaj-dışı adreslerde
                # (harness bölgesi: ntdll 0x77c00000+, yığın, yığın-öbek,
                # TEB) — imaj içi okumalar kod-fark envanteri için SIKI kalır.
                # V420-4a rev2: imaj-dışı ESRAK TOHUMLAR yeniden doldurulur —
                # harness (API içleri: LocalAlloc öbek yazımları, yığın
                # kullanımı) belleği GÖRÜNMEZDE yeniden yazar; eski tohum baytı
                # bayat olabilir. İmaj içi: kesinlikle sıkı.
                _imaj_ici = False
                for va, vs, ra, rs in vm.SEC:
                    if va <= (adr - 0x10000000) < va + max(vs, rs):
                        _imaj_ici = True
                        break
                if par2[0] in vm.SUBREG:
                    _imaj_ici = False        # alt-yazmaç MOV'lar her yerde serbest
                hedef_bayt = set(range(adr, adr + n_oku))
                _bayat = bool(hedef_bayt & TOHUM_AD) and not _imaj_ici
                if ((not (hedef_bayt & (TOHUM_AD | YAZILAN)) and not _imaj_ici)
                        or _bayat):
                    tam_ad = farkli[0]
                    iz_deger = beklenen[1 + REG_SIRA.index(tam_ad)]
                    bits2 = vm.boyut_bul(par2[0])
                    bek_deger = iz_deger & ((1 << bits2) - 1)
                    for k in range(n_oku):
                        cpu.mem[adr + k] = (bek_deger >> (8 * k)) & 0xFF
                        TOHUM_AD.add(adr + k)
                    BOSLUK.append({'insn': n, 'adres': hex(adr),
                                   'boyut': n_oku, 'deger': hex(bek_deger),
                                   'talimat': insn.mnemonic + ' ' + insn.op_str,
                                   'segment': seg_adi})
                    # yeniden çalıştır
                    for r in REG_SIRA:
                        cpu.R[r] = onceki_durum[r]
                    cpu.eip = insn.address
                    devam2 = vm.calistir(cpu, insn)
                    cpu.insn = n + 1
                    cpu.eip = (insn.address + insn.size) & M32 \
                        if devam2 else cpu.eip & M32
                    bosluk_doldu = True
    except Exception:
        bosluk_doldu = False
    if bosluk_doldu:
        gercek2 = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
        if iz.get(n + 1) == gercek2:
            eslesme[seg_adi] += 1
        continue
    # ---- ÇÖZÜMSÜZ SAPMA: kod-fark adayı ara + kaydet + senkronize ----
    _kf_aday = []
    try:
        ham8 = _gercek_img_read(insn.address, 8)
        if ham8 is not None:
            beklenen_kf = iz[sonraki_n]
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
                    # durumu geri kur ve yamalı talimatı çalıştır
                    for r in REG_SIRA:
                        cpu.R[r] = onceki_durum[r]
                    cpu.eip = insn.address
                    _devam2 = vm.calistir(cpu, _ins2)
                    _eip2 = (_ins2.address + _ins2.size) & M32 if _devam2 \
                        else cpu.eip & M32
                    _sonuc2 = (_eip2,) + tuple(cpu.R[r] for r in REG_SIRA)
                    if _sonuc2 == beklenen_kf:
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
                         'adaylar': _kf_aday})
    SAPMA_KAYIT.append({'insn': n, 'tur': 'YAZMAÇ', 'yazmaclar': farkli,
                        'talimat': f'{insn.mnemonic} {insn.op_str} @'
                                   f'{hex(insn.address)}',
                        'segment': seg_adi,
                        'kod_fark_aday': len(_kf_aday)})
    cpu.R.update(**dict(zip(REG_SIRA, iz[sonraki_n][1:])))
    cpu.eip = iz[sonraki_n][0]
    cpu.insn = sonraki_n

print(f'\n===== SONUÇ ({time.time()-t0:.0f} sn) =====')
for lo, hi, ad in SEG:
    print(f'  {ad:14s}: {eslesme[ad]:,}/{toplam[ad]:,} birebir')
print(f'API kapısı: {len(API_KAPI)} · rdtsc: {len(RDTSC_INJ)} · '
      f'fs-TEB: {len(FS_ENJ)} · tohum-boşluğu: {len(BOSLUK)} · '
      f'çözümsüz sapma: {len(SAPMA_KAYIT)} · KOD-FARK adayı: {len(KOD_FARK)}')
for kf in KOD_FARK:
    print('  KOD-FARK:', kf['insn'], kf['eip'], kf['statik'], '→',
          [(a['konum'], hex(a['statik']), hex(a['aday']), a['talimat'])
           for a in kf['adaylar']])
for s in SAPMA_KAYIT[:20]:
    print('  SAPMA:', s)
json.dump({'eslesme': dict(eslesme), 'toplam': dict(toplam),
           'api_kapi': API_KAPI, 'rdtsc': RDTSC_INJ, 'fs_enjeksiyon': FS_ENJ,
           'bosluk': BOSLUK, 'sapma_kayit': SAPMA_KAYIT, 'kod_fark': KOD_FARK},
          open(f'{W}/v420_4a_mob_tamiz.json', 'w'), indent=1)
print(f'→ v420_4a_mob_tamiz.json')
