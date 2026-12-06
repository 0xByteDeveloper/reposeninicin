#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V420-3a: "…rity_final.dll" → YÜRÜYÜŞ ZİNCİRİ — AD-DEĞİŞTİRME DENEYİ
(V420 önerisi madde 3; Y320'nin izlendirmesi).

Y320 (V419): SING bölge-üretim penceresinde 14 tohum-boşluğu ARDIŞIK yığın
adreslerinde (0x2f76ca→0x2f76e4) TAM 5.790-talimat periyotla — mov ax,word
ptr [ecx] — UTF-16LE "rity_final.dll" okuyor (DLL kendi modül adını işliyor).

DENEY: boşluk-doldurma noktasında (oracle iz-değerini yazan yerde) KASITLI
olarak DEĞİŞTİRİLMİŞ karakter enjekte et, ardından izle karşılaştırmayı
DURDURMA — sapmayı ÖLÇ:
  · ilk-sapma talimatı, sapan yazmaçlar
  · EIP yolu sapıyor mu (kontrol-akışı etkisi = isim dallanma sürüyor)
  · yazmaç-sapması iyileşiyor mu (ölü-okuma) ya da kalıcı mı
  · EDX (bölge-fazı CRC akümülatörü) taban çizgisinden sapıyor mu
  · pencere sonunda anahtar (ebx=0x8128c1fc @#141.307.684) üretiliyor mu

SENARYOLAR:
  A) tek-karakter: 'r'(0x0072) → 's'(0x0073) — yalnız 1. boşluk
  B) isim-başı NUL: 'r' → 0x0000 — en güçlü yapısal değişim (1. boşluk)
  C) tüm-karakterler: her boşluk değeri XOR 0x20 ("RITY_FINAL.DLL")

KONTROL: değişiklik YOK → izle 207.766/207.784 (V419-3e bilinen sonuç).
"""
import json
import sys
import time
from collections import Counter

sys.path.insert(0, '/home/z/my-project/scripts')
import v380_motor as vm

W = '/home/z/my-project/work/v393'
M32 = 0xFFFFFFFF
N0 = 141_100_000
SON = 141_307_784
BASE = 0x10000000
CRC_TABLO = (0x10b51098, 0x10b51098 + 0x400)
SUPURME = (0x10bee415, 0x10bee415 + 0x1014)
FAZ_BASLANGIC = 141_220_000
ANAHTAR_INSN = 141_307_684
ANAHTAR_EBX = 0x8128c1fc

# 14 boşluk: (insn, adres, iz-değeri) — V419-3e kayıtlı
BOSLUKLAR = [
    (141105055, 0x2f76ca, 0x72), (141110845, 0x2f76cc, 0x69),
    (141116635, 0x2f76ce, 0x74), (141122425, 0x2f76d0, 0x79),
    (141128215, 0x2f76d2, 0x5f), (141134005, 0x2f76d4, 0x66),
    (141139795, 0x2f76d6, 0x69), (141145585, 0x2f76d8, 0x6e),
    (141151375, 0x2f76da, 0x61), (141157165, 0x2f76dc, 0x6c),
    (141162955, 0x2f76de, 0x2e), (141168745, 0x2f76e0, 0x64),
    (141174535, 0x2f76e2, 0x6c), (141180325, 0x2f76e4, 0x6c),
]
BOSLUK_SN = {n: (a, v) for n, a, v in BOSLUKLAR}
BOSLUK_AD = {a: (n, v) for n, a, v in BOSLUKLAR}

t0 = time.time()

# ==================== 1) SING imajı ====================
import struct
sing = open('/home/z/my-project/work/binaries/'
            'Singularity_final.UNPACKED.dll', 'rb').read()
e = struct.unpack('<I', sing[0x3C:0x40])[0]
nsec = struct.unpack('<H', sing[e+6:e+8])[0]
so = e + 24 + struct.unpack('<H', sing[e+20:e+22])[0]
SEC_SING = []
for i in range(nsec):
    s = sing[so+40*i:so+40*i+40]
    vs, va, rs, ra = struct.unpack('<IIII', s[8:24])
    SEC_SING.append((va, vs, ra, rs))
img_base = struct.unpack('<I', sing[e+52:e+56])[0]
assert img_base == BASE
vm.img = sing
vm.SEC = SEC_SING

# ==================== 2) iz + tohum (V419-3e ile aynı) ====================
iz = {}
with open(f'{W}/v414s3_tamiz.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 10 and p[0].isdigit():
            n = int(p[0])
            if n < N0:
                continue
            if n > SON:
                break
            iz[n] = tuple(int(x, 16) for x in p[1:10])

yo = json.load(open(f'{W}/v414s3_olay_okuma.json'))
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, e_ in yo
                        if N0 <= int(i) <= SON), key=lambda x: x[0])
tohum = {}
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF
yy = json.load(open(f'{W}/v414s3_olay_yazma.json'))
for ee in yy:
    insn, adres, boyut, deger = int(ee[0]), int(ee[1], 16), int(ee[2]), int(ee[3], 16)
    if insn <= N0:      # pencere-öncesi SON-YAZIM tohumu
        for k in range(boyut):
            tohum[adres + k] = (deger >> (8 * k)) & 0xFF
print(f'iz: {len(iz)} · tohum: {len(tohum)} bayt · {time.time()-t0:.0f} sn',
      flush=True)


def senaryo_deger(scn, insn_n, orijinal):
    """Senaryoya göre enjekte edilecek karakter değeri."""
    if scn == 'kontrol':
        return orijinal
    if scn in ('A_tek', 'B_nul'):
        # yalnız 1. boşlukta değiştir
        if insn_n == BOSLUKLAR[0][0]:
            return (0x73 if scn == 'A_tek' else 0x0000)
        return orijinal
    if scn == 'C_tum':
        return orijinal ^ 0x20
    if scn == 'D_ikinci':          # yalnız 2. karakter 'i'→'j'
        if insn_n == BOSLUKLAR[1][0]:
            return 0x6a
        return orijinal
    if scn == 'E_geri':            # 1. karakter 'r'→'q' (bit-0 temizle)
        if insn_n == BOSLUKLAR[0][0]:
            return 0x71
        return orijinal
    if scn.startswith('P') and scn[1:].isdigit():
        # konum-scan: yalnız k. karakter +1 (harf kaydırma)
        k = int(scn[1:])
        if insn_n == BOSLUKLAR[k][0]:
            return (BOSLUKLAR[k][2] + 1) & 0xFFFF
        return orijinal
    if scn == 'F_ffff':           # 1. karakter → 0xFFFF (NUL-dışı maksimum)
        if insn_n == BOSLUKLAR[0][0]:
            return 0xFFFF
        return orijinal
    if scn == 'N5_nul':           # 6. karakter → NUL (geç sonlandırma)
        if insn_n == BOSLUKLAR[5][0]:
            return 0x0000
        return orijinal
    raise ValueError(scn)


def kosu(scn):
    """Bir senaryo koşusu → sapma ölçümü."""
    cpu = vm.CPU()
    (eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
    cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
                 esp=esp, ebp=ebp)
    for a, b_ in tohum.items():
        cpu.mem[a] = b_
    cpu.eip = eip0
    cpu.insn = N0

    YAZILAN = set()
    _mw = cpu.mem_write

    def mw_izli(adr, n, v):
        for k in range(n):
            YAZILAN.add(adr + k)
        return _mw(adr, n, v)
    cpu.mem_write = mw_izli
    TOHUM_AD = set(tohum.keys())

    REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
    SON_IZ = []
    RDTSC_INJ = 0
    EDX_YORUNGE = []
    anahtar_uretildi = None
    sapma_kayit = None           # ilk KASITLI sapma bilgisi
    ilk_kasitli = None
    eip_sapti_insn = None
    iyilesme_insn = None
    sapmada = False
    eip_sapti = False
    son_eslesme = 0
    eslesme = 0
    enjeksiyonlar = []
    stop = None

    for n in sorted(iz):
        if stop:
            break
        eip_b = iz[n][0]
        if cpu.eip != eip_b:
            # EIP sapması — kontrol-akışı etkisi!
            if not eip_sapti:
                eip_sapti = True
                eip_sapti_insn = n
            if sapmada:
                # kasıtlı sapma sonrası EIP ayrımı: kör sürdürme anlamsız — dur
                stop = {'insn': n, 'tur': 'EIP-SAPMA',
                        'motor': hex(cpu.eip), 'iz': hex(eip_b)}
                break
            # kasıtlı sapma öncesi EIP ayrımı (beklenmez) — dur
            stop = {'insn': n, 'tur': 'EIP-ÖNCE', 'motor': hex(cpu.eip),
                    'iz': hex(eip_b)}
            break
        ham = vm.img_read(cpu.eip, 16)
        if ham is None:
            stop = {'insn': n, 'tur': 'KOD-OKUMA', 'adres': hex(cpu.eip)}
            break
        try:
            insn = next(vm.md.disasm(ham, cpu.eip))
        except StopIteration:
            stop = {'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip)}
            break
        try:
            devam = vm.calistir(cpu, insn)
        except Exception as exc:
            stop = {'insn': n, 'tur': 'CALISTIR', 'mesaj': str(exc)}
            break
        cpu.insn = n + 1
        cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
        if n >= FAZ_BASLANGIC:
            EDX_YORUNGE.append((n, cpu.R['edx']))
        if n == ANAHTAR_INSN:
            anahtar_uretildi = (cpu.R['ebx'] == ANAHTAR_EBX)
        SON_IZ.append((n, f'{insn.mnemonic} {insn.op_str}'))
        if len(SON_IZ) > 12:
            SON_IZ.pop(0)

        sonraki_n = n + 1
        if sonraki_n not in iz:
            break
        beklenen = iz[sonraki_n]
        gercek = (cpu.eip,) + tuple(cpu.R[r] for r in REG_SIRA)
        if beklenen == gercek:
            eslesme += 1
            if sapmada and iyilesme_insn is None:
                iyilesme_insn = n      # sapma İYİLEŞTİ (ölü-okuma?)
            continue
        farkli = [REG_SIRA[i - 1] for i in range(9)
                  if beklenen[i] != gercek[i]]
        # --- rdtsc (dış giriş) ---
        if insn.mnemonic == 'rdtsc' and set(farkli) <= {'eax', 'edx'}:
            cpu.R['eax'] = beklenen[1]
            cpu.R['edx'] = beklenen[4]
            RDTSC_INJ += 1
            eslesme += 1
            continue
        # --- tohum-boşluğu / AD-ENJEKSİYONU noktası ---
        bosluk_doldu = False
        try:
            if (insn.mnemonic == 'mov' and len(farkli) == 1
                    and (']' in insn.op_str or 'ptr' in insn.op_str)):
                mn2, par2 = vm.parcala(insn)
                if (len(par2) == 2 and par2[0] in vm.SUBREG
                        and (']' in par2[1] or 'ptr' in par2[1])):
                    adr, n_oku = vm.bellek_operand(par2[1], cpu)
                    hedef_bayt = set(range(adr, adr + n_oku))
                    if not (hedef_bayt & (TOHUM_AD | YAZILAN)):
                        tam_ad = farkli[0]
                        iz_deger = beklenen[1 + REG_SIRA.index(tam_ad)]
                        bits2 = vm.boyut_bul(par2[0])
                        bek_deger = iz_deger & ((1 << bits2) - 1)
                        # ============ AD-DEĞİŞTİRME ============
                        if adr in BOSLUK_AD and insn.mnemonic == 'mov':
                            orijinal = BOSLUK_AD[adr][1]
                            yeni = senaryo_deger(scn, n, orijinal)
                            for k in range(n_oku):
                                cpu.mem[adr + k] = (yeni >> (8 * k)) & 0xFF
                                TOHUM_AD.add(adr + k)
                            if yeni != orijinal:
                                enjeksiyonlar.append(
                                    {'insn': n, 'adres': hex(adr),
                                     'orijinal': hex(orijinal),
                                     'enjekte': hex(yeni)})
                                if ilk_kasitli is None:
                                    ilk_kasitli = n
                                    sapmada = True
                            # talimatı yeniden çalıştır (değişmiş bellekle)
                            cpu.eip = insn.address
                            cpu.R[tam_ad] = cpu.R.get(tam_ad, 0)
                            devam2 = vm.calistir(cpu, insn)
                            cpu.insn = n + 1
                            cpu.eip = (insn.address + insn.size) & M32 \
                                if devam2 else cpu.eip & M32
                            bosluk_doldu = True
                        else:
                            # normal boşluk (isim-dışı): iz değeri
                            for k in range(n_oku):
                                cpu.mem[adr + k] = (bek_deger >> (8 * k)) & 0xFF
                                TOHUM_AD.add(adr + k)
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
                eslesme += 1
                if sapmada and iyilesme_insn is None:
                    iyilesme_insn = n
            elif sapmada:
                pass            # kasıtlı sapma sürüyor — ölç, durma
            else:
                stop = {'insn': n, 'tur': 'BOSLUK-SONRASI',
                        'talimat': f'{insn.mnemonic} {insn.op_str}'}
            continue
        # --- sapma çözümlenemiyor ---
        if sapmada:
            # kasıtlı sapma sonrası kalıcı yazmaç sapması — SÜRÜYOR, durma
            if iyilesme_insn is None:
                pass             # sapma aktif (normal — enjekte ettik)
            continue
        # kontrol senaryosunda buraya düşmemeli (PF-pin #11 ile doğal çözülür)
        stop = {'insn': n, 'tur': 'YAZMAÇ', 'yazmaclar': farkli,
                'talimat': f'{insn.mnemonic} {insn.op_str}'}
        break

    # EDX yörünge taban çizgisiyle karşılaştırma (bölge fazı)
    return {'senaryo': scn, 'eslesme': eslesme, 'toplam': len(iz) - 1,
            'ilk_kasitli_enjeksiyon': ilk_kasitli,
            'enjeksiyon_sayisi': len(enjeksiyonlar),
            'enjeksiyonlar': enjeksiyonlar[:16],
            'eip_sapti_insn': eip_sapti_insn,
            'iyilesme_insn': iyilesme_insn,
            'stop': stop, 'anahtar_uretildi': anahtar_uretildi,
            'edx_yorunge': EDX_YORUNGE,
            'son_insn': max(EDX_YORUNGE)[0] if EDX_YORUNGE else None}


# ==================== koşular ====================
SONUCLAR = {}
taban_edx = None
SENARYOLAR = ['kontrol', 'A_tek', 'B_nul', 'C_tum', 'D_ikinci', 'E_geri', 'F_ffff', 'N5_nul'] + [f'P{k}' for k in range(len(BOSLUKLAR))]
for scn in SENARYOLAR:
    r = kosu(scn)
    edx = r.pop('edx_yorunge')
    if scn == 'kontrol':
        taban_edx = dict(edx)
        r['anahtar_kontrol'] = r['anahtar_uretildi']
    else:
        fark_insn = None
        fark_son = None
        for n_, v_ in edx:
            if n_ in taban_edx and taban_edx[n_] != v_:
                fark_insn = n_
                break
        if fark_insn is None and edx:
            fark_son = 'pencere-sonu EDX aynı'
        r['edx_ilk_fark_insn'] = fark_insn
        if edx:
            son_n, son_v = edx[-1]
            r['edx_son'] = hex(son_v)
            r['edx_son_taban'] = hex(taban_edx.get(son_n, 0)) \
                if son_n in taban_edx else None
    SONUCLAR[scn] = r
    if scn.startswith('P') and scn != 'kontrol':
        print(f"P{scn[1:]:>2} [{BOSLUKLAR[int(scn[1:])][2]:#04x}→{(BOSLUKLAR[int(scn[1:])][2]+1)&0xFFFF:#04x}] "
              f"eip_sapti={r['eip_sapti_insn']} · anahtar={r['anahtar_uretildi']} "
              f"· eslesme={r['eslesme']}")
        continue
    print(f"\n=== {scn} ===")
    for k in ('eslesme', 'ilk_kasitli_enjeksiyon', 'enjeksiyon_sayisi',
              'eip_sapti_insn', 'iyilesme_insn', 'stop',
              'anahtar_uretildi', 'edx_ilk_fark_insn', 'edx_son',
              'edx_son_taban'):
        if k in r:
            print(f'  {k}: {r[k]}')

json.dump(SONUCLAR, open(f'{W}/v420_3a_ad_degistirme.json', 'w'),
          indent=1, default=str)
print(f'\n→ v420_3a_ad_degistirme.json · {time.time()-t0:.0f} sn')
