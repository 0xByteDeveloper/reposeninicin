#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V419-3e (rev3): SING çapraz emülasyon — ORACLE-GÜDÜMLÜ TOHUM-BOŞLUĞU DOLDURMA.
rev3 (rev2 üzerine):
  5) Tohum-boşluğu: olay günlükleri yalnız izlenen EIP'lerdeki okuma/yazmaları
     yakalar — izlenmeyen yazarlardan gelen yığın içerikleri tohumsuz kalır
     (ilk vaka: #141.105.055 `mov ax, word ptr [ecx]` @0x10b55cb1 — 0x2f76ca
     hiç olay yok, motor 0x0000 okudu, iz 0x0072). ÇÖZÜM: bellek-kaynaklı
     okuma sapmasında, hedef baytlar tohum+emülasyon-yazımı DIŞINDAYSÁ
     beklenen değere göre doldur ve DEVAM ET (her boşluk kaydedilir).
Önceki rev2 (V419-3b):

REV2 DÜZELTMELERİ (ilk koşunun dersleri):
  1) olay_yazma/olay_okuma insn numaralandırması tamiz ile +1 kaymış:
     log-insn X olayı, tamiz-göre X-1 numaralı talimat tarafından icra
     edilir (yazıcı EIP == iz[X-1].EIP doğrulamasıyla teyit edilir).
  2) TOHUM: okuma günlüğü yalnız dword-okumaları yakalıyor — alt-dword
     okumalar (mov cx, word ptr [edi] @#19 gibi) tohumsuz kalıyordu.
     ÇÖZÜM: pencere-öncesi SON-YAZIM tohumu (her adres için log-insn ≤ N0
     olan en son yazımın değeri) + ilk-kapsayan okuma tohumu (boşluklar).
  3) yazım doğrulaması tamiz-numarasıyla hizalanır (X-1).
  4) EDX yörüngesi bölge fazı boyunca tam kaydedilir (CRC akümülatör).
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
TASARIM_K = 0x0702C7C1
TASARIM_INSN = 141_307_685
CRC_TABLO = (0x10b51098, 0x10b51098 + 0x400)
SUPURME = (0x10bee415, 0x10bee415 + 0x1014)
FAZ_BASLANGIC = 141_220_000      # bölge fazı (V416 süpürme boşluğu başı)

t0 = time.time()

# ==================== 1) SING İMAJ YAMASI ====================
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
assert img_base == BASE, f'Beklenmeyen ImageBase: {hex(img_base)}'
vm.img = sing
vm.SEC = SEC_SING
assert vm.img_read(0x1070e1ff, 4) is not None
print(f'motor SING imajına yamalandı · {nsec} bölüm ({time.time()-t0:.0f} sn)',
      flush=True)

# ==================== 2) İZ PENCERESİ ====================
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
print(f'iz penceresi: {len(iz)} satır · {time.time()-t0:.0f} sn', flush=True)
assert N0 in iz and SON in iz

# ==================== 3) TOHUM: SON-YAZIM + İLK-KAPSAYAN OKUMA ====================
okuma = json.load(open(f'{W}/v414s3_olay_okuma.json'))
yazma = json.load(open(f'{W}/v414s3_olay_yazma.json'))

# numaralandırma kayması doğrulaması: log-insn X yazıcısı == iz[X-1].EIP
kayma_dogrulama = 0
kayma_ihlal = 0
for r in yazma:
    X = int(r[0])
    if N0 + 1 <= X <= SON and (X - 1) in iz:
        if int(r[4], 16) == iz[X - 1][0]:
            kayma_dogrulama += 1
        else:
            kayma_ihlal += 1
        if kayma_dogrulama + kayma_ihlal >= 2000:
            break
print(f'numaralandırma kayması: {kayma_dogrulama} doğrulama / '
      f'{kayma_ihlal} ihlal (+1 kayma hipotezi)', flush=True)
assert kayma_ihlal == 0 and kayma_dogrulama > 100, 'kayma hipotezi yanlış!'

# (a) pencere-öncesi son-yazım tohumu (bayt-bayt)
tohum = {}
for r in yazma:
    X = int(r[0])
    if X > N0:
        continue                     # yalnız pencere-öncesi (log-numarası)
    adres, boyut, deger = int(r[1], 16), int(r[2]), int(r[3], 16)
    for k in range(boyut):
        tohum[adres + k] = (deger >> (8 * k)) & 0xFF
n_yazim_tohum = len(tohum)

# (b) ilk-kapsayan okuma tohumu (pencere içi, log-insn N0+1..SON+1;
#     henüz tohumda olmayan adreslere)
pencere_okuma = sorted(((int(i), int(a, 16), int(v, 16)) for i, a, v, _
                        in okuma if N0 + 1 <= int(i) <= SON + 1),
                       key=lambda x: x[0])
n_okum_olay = len(pencere_okuma)
for i, a, v in pencere_okuma:
    for k in range(4):
        if (a + k) not in tohum:
            tohum[a + k] = (v >> (8 * k)) & 0xFF
print(f'tohum: son-yazım {n_yazim_tohum} bayt + okuma → toplam {len(tohum)} '
      f'bayt · okuma olayı {n_okum_olay} · {time.time()-t0:.0f} sn', flush=True)

# beklenen yazımlar (tamiz-numarasına çevrilmiş: X-1)
beklenen_yazim = {}
for r in yazma:
    X = int(r[0])
    tamiz_n = X - 1
    if N0 <= tamiz_n <= SON:
        beklenen_yazim.setdefault(tamiz_n, []).append(
            (int(r[1], 16), int(r[2]), int(r[3], 16), int(r[4], 16)))
toplam_yazim = sum(len(v) for v in beklenen_yazim.values())
print(f'pencere içi beklenen yazım: {len(beklenen_yazim)} insn · '
      f'{toplam_yazim} olay', flush=True)

# ==================== 4) CPU KURULU + OYNATIM ====================
cpu = vm.CPU()
(eip0, eax, ebx, ecx, edx, esi, edi, esp, ebp) = iz[N0]
cpu.R.update(eax=eax, ebx=ebx, ecx=ecx, edx=edx, esi=esi, edi=edi,
             esp=esp, ebp=ebp)
for a, b_ in tohum.items():
    cpu.mem[a] = b_
cpu.eip = eip0
cpu.insn = N0

# emülasyon-yazımı izleme (tohum-boşluğu ayrımı için)
YAZILAN = set()
_mw_orig = cpu.mem_write
def mw_izli(adr, n, v):
    for k in range(n):
        YAZILAN.add(adr + k)
    return _mw_orig(adr, n, v)
cpu.mem_write = mw_izli
TOHUM_AD = set(tohum.keys())
BOSLUK = []       # {'insn', 'adres', 'boyut', 'deger', 'talimat'}
SON_IZ = []       # (n, talimat, pf, cf, sf, zf, of) ring buffer
PIN = []          # bsf/bsr-PF iz pinleri
RDTSC_INJ = []    # rdtsc enjeksiyonları (dış giriş)

REG_SIRA = ['eax', 'ebx', 'ecx', 'edx', 'esi', 'edi', 'esp', 'ebp']
ISA_ARALIK = {}
CRC_ISTAT = {'tablo_okuma': 0, 'supurme_okuma': 0, 'eip_kumesi': set()}
EDX_YORUNGE = []          # (insn, edx) — bölge fazı ve sonrası
YAZIM_SONUC = {'dogru': 0, 'yanlis': 0, 'ornekler': []}
sapma = None
eslesme = 0
TASARIM_TEYIT = None

for n in sorted(iz):
    if sapma:
        break
    eip_b = iz[n][0]
    if cpu.eip != eip_b:
        sapma = {'insn': n, 'tur': 'EIP', 'motor': hex(cpu.eip),
                 'iz': hex(eip_b)}
        break
    ham = vm.img_read(cpu.eip, 16)
    if ham is None:
        sapma = {'insn': n, 'tur': 'KOD-OKUMA', 'adres': hex(cpu.eip)}
        break
    try:
        insn = next(vm.md.disasm(ham, cpu.eip))
    except StopIteration:
        sapma = {'insn': n, 'tur': 'DISASM', 'adres': hex(cpu.eip)}
        break
    aralik = ISA_ARALIK.setdefault((n // 20_000) * 20_000, Counter())
    aralik[insn.mnemonic] += 1
    try:
        devam = vm.calistir(cpu, insn)
    except Exception as exc:
        sapma = {'insn': n, 'tur': 'CALISTIR-ISTISNA', 'mesaj': str(exc),
                 'talimat': f'{insn.mnemonic} {insn.op_str} @'
                            f'{hex(cpu.eip)}'}
        break
    cpu.insn = n + 1
    cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
    # CRC döngüsü izleri (okuma günlüğünden)
    for (n_i, addr, v, eip_r) in cpu.okuma_log:
        if CRC_TABLO[0] <= addr < CRC_TABLO[1]:
            CRC_ISTAT['tablo_okuma'] += 1
            CRC_ISTAT['eip_kumesi'].add(eip_r)
        elif SUPURME[0] <= addr < SUPURME[1]:
            CRC_ISTAT['supurme_okuma'] += 1
    cpu.okuma_log.clear()
    if n >= FAZ_BASLANGIC:
        EDX_YORUNGE.append((n, cpu.R['edx']))
    # ORACLE
    SON_IZ.append((n, f'{insn.mnemonic} {insn.op_str}', cpu.pf, cpu.cf,
                   cpu.sf, cpu.zf, cpu.of))
    if len(SON_IZ) > 12:
        SON_IZ.pop(0)
    sonraki_n = n + 1
    if sonraki_n in iz:
        (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s, esp_s,
         ebp_s) = iz[sonraki_n]
        beklenen = (eip_s, eax_s, ebx_s, ecx_s, edx_s, esi_s, edi_s,
                    esp_s, ebp_s)
        gercek = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                  cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                  cpu.R['ebp'])
        if beklenen != gercek:
            farkli = [REG_SIRA[i - 1] for i in range(9)
                      if beklenen[i] != gercek[i]]
            # --- RDTSC enjeksiyonu (dış giriş: iz değerini kabul et) ---
            if insn.mnemonic == 'rdtsc' and set(farkli) <= {'eax', 'edx'}:
                RDTSC_INJ.append({'insn': n,
                                  'eax': hex(beklenen[1]),
                                  'edx': hex(beklenen[4])})
                cpu.R['eax'] = beklenen[1]
                cpu.R['edx'] = beklenen[4]
                gercek = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                          cpu.R['edx'], cpu.R['esi'], cpu.R['edi'],
                          cpu.R['esp'], cpu.R['ebp'])
                eslesme += 1
                continue
            # --- tohum-boşluğu doldurma (yalnız MOV alt-reg, [mem]) ---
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
                            for k in range(n_oku):
                                cpu.mem[adr + k] = (bek_deger >> (8 * k)) & 0xFF
                                TOHUM_AD.add(adr + k)
                            BOSLUK.append({'insn': n, 'adres': hex(adr),
                                           'boyut': n_oku,
                                           'deger': hex(bek_deger),
                                           'talimat': insn.mnemonic + ' ' +
                                                      insn.op_str})
                            bosluk_doldu = True
            except Exception:
                bosluk_doldu = False
            # --- PF-pin toplama: bsf/bsr sonrası PF-okuyucu sapması ---
            if not bosluk_doldu and insn.mnemonic in ('setp', 'setnp',
                    'jp', 'jnp', 'cmovp', 'cmovnp'):
                # son bayrak-yazıcıyı bul (SON_IZ geriye)
                BAYRAKSIZ = {'mov', 'lea', 'xchg', 'movzx', 'movsx', 'nop',
                             'push', 'pop', 'jmp', 'bsf', 'bsr'}
                son_yazici = None
                for geri in reversed(SON_IZ[:-1]):
                    mn_g = geri[1].split()[0]
                    if mn_g not in BAYRAKSIZ:
                        son_yazici = geri
                        break
                    if mn_g in ('bsf', 'bsr'):
                        son_yazici = geri
                        break
                if son_yazici and son_yazici[1].split()[0] in ('bsf', 'bsr'):
                    # beklenen PF'yi türet
                    bek_pf = None
                    if insn.mnemonic in ('setp', 'setnp'):
                        # yazılan alt-kaynağın iz değerinden
                        tam_ad2 = farkli[0]
                        iz_deger2 = beklenen[1 + REG_SIRA.index(tam_ad2)]
                        bits3 = vm.boyut_bul(insn.op_str.split(',')[0].strip())
                        v2 = iz_deger2 & ((1 << bits3) - 1) if bits3 else 1
                        bek_pf = (1 if v2 else 0) if insn.mnemonic == 'setp' \
                            else (0 if v2 else 1)
                    if bek_pf is not None:
                        PIN.append({'insn': n, 'bsf_insn': son_yazici[0],
                                    'bsf_talimat': son_yazici[1],
                                    'okuyucu': insn.mnemonic,
                                    'motor_pf': cpu.pf, 'gercek_pf': bek_pf})
                        cpu.pf = bek_pf
                        # yeniden çalıştır
                        cpu.eip = insn.address
                        devam = vm.calistir(cpu, insn)
                        cpu.insn = n + 1
                        cpu.eip = (insn.address + insn.size) & M32 \
                            if devam else cpu.eip & M32
                        gercek3 = (cpu.eip, cpu.R['eax'], cpu.R['ebx'],
                                   cpu.R['ecx'], cpu.R['edx'], cpu.R['esi'],
                                   cpu.R['edi'], cpu.R['esp'], cpu.R['ebp'])
                        if gercek3 != beklenen:
                            sapma = {'insn': n, 'tur': 'PF-PİNİ-SONRASI',
                                     'talimat': insn.mnemonic + ' ' + insn.op_str,
                                     'motor': [hex(x) for x in gercek3],
                                     'iz': [hex(x) for x in beklenen]}
                            break
                        eslesme += 1
                        continue
            if not bosluk_doldu:
                sapma = {'insn': n, 'tur': 'YAZMAÇ', 'yazmaclar': farkli,
                         'talimat': f'{insn.mnemonic} {insn.op_str} @'
                                    f'{hex(insn.address)}',
                         'motor': [hex(x) for x in gercek],
                         'iz': [hex(x) for x in beklenen]}
                break
            # doldur → talimatı yeniden çalıştır (durum geri sarmadan)
            cpu.eip = insn.address
            cpu.R[tam_ad] = cpu.R.get(tam_ad, 0)  # alt-kayıt korunur
            devam = vm.calistir(cpu, insn)
            cpu.insn = n + 1
            cpu.eip = (insn.address + insn.size) & M32 if devam else cpu.eip & M32
            gercek2 = (cpu.eip, cpu.R['eax'], cpu.R['ebx'], cpu.R['ecx'],
                       cpu.R['edx'], cpu.R['esi'], cpu.R['edi'], cpu.R['esp'],
                       cpu.R['ebp'])
            if gercek2 != beklenen:
                sapma = {'insn': n, 'tur': 'BOSLUK-SONRASI-SAPMA',
                         'yazmaclar': farkli,
                         'talimat': f'{insn.mnemonic} {insn.op_str}',
                         'motor': [hex(x) for x in gercek2],
                         'iz': [hex(x) for x in beklenen]}
                break
        else:
            eslesme += 1
    if n == TASARIM_INSN:
        TASARIM_TEYIT = {'insn': n, 'ebx': hex(cpu.R['ebx']),
                         'esit': cpu.R['ebx'] == TASARIM_K}
    # YAZIM DOĞRULAMA
    if n in beklenen_yazim:
        for (adres, boyut, deger, eip_y) in beklenen_yazim[n]:
            if boyut == 4:
                bulunan = (cpu.mem.get(adres, 0) |
                           (cpu.mem.get(adres + 1, 0) << 8) |
                           (cpu.mem.get(adres + 2, 0) << 16) |
                           (cpu.mem.get(adres + 3, 0) << 24))
            elif boyut == 1:
                bulunan = cpu.mem.get(adres, 0)
            else:
                bulunan = (cpu.mem.get(adres, 0) |
                           (cpu.mem.get(adres + 1, 0) << 8))
            if bulunan == deger:
                YAZIM_SONUC['dogru'] += 1
            else:
                YAZIM_SONUC['yanlis'] += 1
                if len(YAZIM_SONUC['ornekler']) < 10:
                    YAZIM_SONUC['ornekler'].append(
                        {'insn': n, 'adres': hex(adres), 'boyut': boyut,
                         'beklenen': hex(deger), 'bulunan': hex(bulunan),
                         'yazici_eip': hex(eip_y)})
    if (n - N0) % 20000 == 0:
        print(f'  #{n:,} · eşleşme {eslesme:,} · '
              f'crc_tablo={CRC_ISTAT["tablo_okuma"]} · '
              f'yazım {YAZIM_SONUC["dogru"]}/{toplam_yazim} · '
              f'{time.time()-t0:.0f} sn', flush=True)

# ==================== 5) SONUÇ ====================
edx_son = EDX_YORUNGE[-1][1] if EDX_YORUNGE else None
print('\n===== SONUÇ =====')
print(f'sapma: {sapma if sapma else "YOK — TAM BİREBİR"}')
print(f'eşleşme: {eslesme:,}/{len(iz)-1:,}')
print(f'yazım: {YAZIM_SONUC["dogru"]}/{toplam_yazim} doğru · '
      f'yanlış {YAZIM_SONUC["yanlis"]} · örnek {YAZIM_SONUC["ornekler"][:3]}')
print(f'CRC döngüsü: tablo okuma {CRC_ISTAT["tablo_okuma"]} · '
      f'süpürme okuma {CRC_ISTAT["supurme_okuma"]} · '
      f'EIP kümesi {len(CRC_ISTAT["eip_kumesi"])}')
print(f'EDX yörünge uzunluğu: {len(EDX_YORUNGE)} · son EDX: '
      f'{hex(edx_son) if edx_son is not None else "-"}')
print(f'tasarım anahtarı: {TASARIM_TEYIT}')

json.dump({
    'mod': 'V419-3b rev2 SING çapraz emülasyon',
    'pencere': [N0, SON], 'talimat': len(iz),
    'sapma': sapma, 'eslesme': eslesme,
    'tohum_boslugu': BOSLUK,
    'rdtsc_injeksiyon': RDTSC_INJ,
    'pf_pin': [{'insn': p['insn'], 'bsf_insn': p['bsf_insn'],
                'bsf_talimat': p['bsf_talimat'], 'okuyucu': p['okuyucu'],
                'motor_pf': p['motor_pf'], 'gercek_pf': p['gercek_pf']}
               for p in PIN],
    'son_12_talimat': [
        {'n': s[0], 'talimat': s[1], 'pf': s[2], 'cf': s[3], 'sf': s[4],
         'zf': s[5], 'of': s[6]} for s in SON_IZ],
    'tohum': {'son_yazim_bayt': n_yazim_tohum, 'toplam_bayt': len(tohum),
              'okuma_olay': n_okum_olay},
    'numaralandirma_kayması': {'dogrulama': kayma_dogrulama,
                               'ihlal': kayma_ihlal},
    'yazim': {'beklenen': toplam_yazim, 'dogru': YAZIM_SONUC['dogru'],
              'yanlis': YAZIM_SONUC['yanlis'],
              'ornekler': YAZIM_SONUC['ornekler']},
    'crc_dongusu': {'tablo_okuma': CRC_ISTAT['tablo_okuma'],
                    'supurme_okuma': CRC_ISTAT['supurme_okuma'],
                    'eip_kumesi': [hex(x) for x in
                                   sorted(CRC_ISTAT['eip_kumesi'])]},
    'edx_yorunge_son_50': [hex(x[1]) for x in EDX_YORUNGE[-50:]],
    'tasarim_anahtari': TASARIM_TEYIT,
    'isa_aralik': {str(k): dict(v.most_common(8))
                   for k, v in sorted(ISA_ARALIK.items())},
    'sure_sn': round(time.time() - t0, 1),
}, open(f'{W}/v419_3e_sing_emulasyon.json', 'w'), indent=1)
print(f'\n→ v419_3b_sing_emulasyon.json ({time.time()-t0:.0f} sn)')
