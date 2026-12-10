#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V476-0: H4-adım-2 keşif — çalışma-zamanı IAT (16-bayt kümeler) yapısı.

Sorular:
  K1) paketli-decode .idata'da 16-bayt küme düzeni var mı? (sayı/yerleşim)
  K2) özgün .idata'nın IAT yuvaları ile örtüşür mü? (RVA bazında)
  K3) emülatör terminalleri (vip/vip_slot) nereyi gösteriyor?
  K4) terminal yuvasındaki 16 bayt, kimlik sabitiyle çözülüyor mu?
      (Y17 ailesi: (rotl32(key,i)+i)&0xFF — Mod B kanıtı)
Yöntem referanssız; özgün dosya yalnız K2 doğrulaması için okunur.
"""
import json
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, '/home/z/my-project')
from vmp394.pe32 import PE32
from vmp394.asama_lzma import lzma_asamasi
from vmp394 import kb as kb_modul
from vmp394.asama_devirt import referanssız_envanter, vm_bolumu_bul
from vmp394.emulatu import bellek_gorseli, Emulator

KOK = '/home/z/my-project'
pak_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.vmp.exe', 'rb').read()
orj_veri = open(f'{KOK}/work/vmpliproje/ImguimDemo.exe', 'rb').read()
pak_pe = PE32(pak_veri)
orj_pe = PE32(orj_veri)
kb = kb_modul.kb_yukle()
akislar, _d, _k = lzma_asamasi(pak_pe, kb)

IB = struct.unpack_from('<I', pak_veri, struct.unpack_from('<I', pak_veri, 0x3c)[0] + 0x18 + 0x1c)[0]
print(f"ImageBase = {hex(IB)}")


def bolum(pe, ad):
    for b in pe.bolumler:
        if b.ad == ad:
            return b
    return None


def akis_ya_da_ham(pe, akislar, b):
    ic = akislar.get(b.va)
    if ic is None:
        ic = pe.veri[b.ham:b.ham + b.rsz] if b.rsz else b''
    return bytes(ic[:b.vsz]) if len(ic) >= b.vsz else bytes(ic) + b'\x00' * (b.vsz - len(ic))


# ── K1: paketli-decode .idata incelenmesi ─────────────────────────────
idata_p = bolum(pak_pe, '.idata')
idata_o = bolum(orj_pe, '.idata')
idak_p = akis_ya_da_ham(pak_pe, akislar, idata_p)   # decode edilmiş içerik
idak_o = orj_veri[idata_o.ham:idata_o.ham + idata_o.rsz]
print(f"\n.idata paketli: va={hex(idata_p.va)} vsz={hex(idata_p.vsz)} "
      f"rsz={hex(idata_p.rsz)} · özgün: va={hex(idata_o.va)} vsz={hex(idata_o.vsz)}")
print(f"decode .idata ilk 128 bayt:\n{idak_p[:128].hex(' ')}")
print(f"özgün   .idata ilk 128 bayt:\n{idak_o[:128].hex(' ')}")

# 16-bayt adayları: her 16-bayt hizalı blok için 'şifreli görünümlü' testi
# (4+ farklı dword, ilk dword 0 değil, ASCII değil)


def blok_istat(blok):
    dwords = struct.unpack('<4I', blok)
    farkli = len(set(dwords))
    sifir = sum(1 for d in dwords if d == 0)
    ascii_oran = sum(1 for c in blok if 0x20 <= c < 0x7f or c == 0) / 16
    return farkli, sifir, ascii_oran


adaylar = []
for off in range(0, len(idak_p) - 16, 4):   # 4-bayt hizalı tara (16'lık kayma zorunlu değil)
    blok = idak_p[off:off + 16]
    f, s, a = blok_istat(blok)
    if f >= 3 and s == 0 and a < 0.5:
        adaylar.append(off)
print(f"\nK1: 'şifreli görünümlü' 16-bayt blok adayı (4-hizalı): {len(adaylar)}")
if adaylar:
    # ardışık bölge kümeleme
    bolge = [adaylar[0]]
    bolgeler = []
    for o in adaylar[1:]:
        if o - bolge[-1] <= 16:
            bolge.append(o)
        else:
            bolgeler.append((bolge[0], bolge[-1] - bolge[0] + 16))
            bolge = [o]
    bolgeler.append((bolge[0], bolge[-1] - bolge[0] + 16))
    print(f"küme bölge sayısı: {len(bolgeler)} · ilk 8: "
          f"{[(hex(idata_p.va + b), u) for b, u in bolgeler[:8]]}")

# ── K2: özgün IAT yuvaları (referans — yalnız doğrulama) ──────────────
dd = orj_pe.veri
pe_off = struct.unpack_from('<I', dd, 0x3c)[0]
opt = pe_off + 0x18
imp_rva = struct.unpack_from('<I', dd, opt + 0x60 + 8)[0]      # DataDirectory[1]
imp_ham = orj_pe.rva_ham(imp_rva)
print(f"\nK2: özgün import dizini rva={hex(imp_rva)} ham={hex(imp_ham)}")
descs = []
p = imp_ham
while True:
    oft, ts, fc, nrva, iat_rva, boy = struct.unpack_from('<6I', dd, p)
    if nrva == 0 and iat_rva == 0:          # sonlandırıcı (ts/fc dolu olabilir)
        break
    nh = orj_pe.rva_ham(nrva)
    dll = dd[nh:dd.index(b'\x00', nh)]
    descs.append({'dll': dll.decode('ascii', 'replace'), 'iat_rva': hex(iat_rva),
                  'oft_rva': hex(oft), 'name_rva': hex(nrva)})
    p += 20
print(f"özgün DLL sayısı: {len(descs)}")
for d in descs:
    print(f"  {d['dll']:<24} IAT rva={d['iat_rva']} OFT rva={d['oft_rva']}")
# IAT yuva listesi (özgün): her DLL'in IAT dizisindeki yuva RVAları + isimler
orj_iat_yuvalari = []   # (yuva_rva, dll, api_adı)
for d in descs:
    iat_rva = int(d['iat_rva'], 16)
    oft_rva = int(d['oft_rva'], 16)
    iat_ham = orj_pe.rva_ham(iat_rva)
    oft_ham = orj_pe.rva_ham(oft_rva) if oft_rva else iat_ham
    i = 0
    while True:
        t = struct.unpack_from('<I', dd, iat_ham + i * 4)[0]
        if t == 0:
            break
        if t & 0x80000000:
            ad = f"ordinal_{t & 0xFFFF}"
        else:
            nh = orj_pe.rva_ham(t)
            nm = dd[nh + 2:dd.index(b'\x00', nh + 2)].decode('ascii', 'replace')
            ad = nm
        orj_iat_yuvalari.append((iat_rva + i * 4, d['dll'], ad))
        i += 1
print(f"özgün IAT yuvası: {len(orj_iat_yuvalari)} · ilk 6: "
      f"{[(hex(y), a) for y, _, a in orj_iat_yuvalari[:6]]}")
# paketli-decode .idata'da bu yuvaların içindekiler
print("\nK2b: özgün IAT yuvasının paketli-decode .idata karşılığı (ilk 10):")
for yuva, dll, ad in orj_iat_yuvalari[:10]:
    off = yuva - idata_p.va
    if 0 <= off <= len(idak_p) - 16:
        print(f"  {hex(yuva)} {dll}!{ad:<32} → {idak_p[off:off+16].hex(' ')}")

# ── K3: emülatör terminalleri ──────────────────────────────────────────
girisler, ozet = referanssız_envanter(pak_pe, akislar)
vm = vm_bolumu_bul(pak_pe, akislar)
b, IB2 = bellek_gorseli(pak_pe, akislar, IB)
kod_alani = (IB + vm.va, IB + vm.va + vm.vsz)
kt = [g for g in girisler if g['kocan_tarzi']]
print(f"\nK3: koçan-tarzı giriş: {len(kt)} · VM bölümü {vm.ad} {hex(vm.va)}-{hex(vm.va+vm.vsz)}")

sonuc = []
for g in kt:
    e = Emulator(b, IB + g['vm_rva'], IB + g['e8_rva'] + 5, butce=25000)
    e.kod_alani = kod_alani
    try:
        r = e.calis()
    except Exception as ex:
        r = {'durum': 'py', 'hata': repr(ex)}
    sonuc.append({'e8': g['e8_rva'], 'vm': g['vm_rva'],
                  'durum': r.get('durum'), 'vip': r.get('vip_aday'),
                  'vip_slot': r.get('vip_slot'),
                  'adim': r.get('adim'),
                  'kimlik': [(ad, v, lk) for ad, v, lk in r.get('kimlik_yazmaclar', [])]})

Counter_dağılım = Counter(s['durum'] for s in sonuc)
print(f"durum dağılımı: {dict(Counter_dağılım)}")
terminaller = [s for s in sonuc if s['vip'] is not None]
print(f"terminali olan: {len(terminaller)}")
vip_sayim = Counter(s['vip'] for s in terminaller)
print(f"vip (değer) dağılımı — en çok 12: {vip_sayim.most_common(12)}")
slot_sayim = Counter(s['vip_slot'] for s in terminaller if s['vip_slot'])
print(f"vip_slot (yuva) dağılımı — en çok 12: {[(hex(k) if isinstance(k,int) else k, v) for k,v in slot_sayim.most_common(12)]}")

# terminaller hangi bölümde?
def bolum_adi(va):
    rva = va - IB
    for blg in pak_pe.bolumler:
        if blg.va <= rva < blg.va + max(blg.vsz, blg.rsz):
            return blg.ad, rva - blg.va
    return None, None


print("\nK3b: terminal vip'lerin bölüm dağılımı:")
bolum_sayim = Counter()
vip_ornek = {}
for s in terminaller:
    ad, off = bolum_adi(s['vip']) if isinstance(s['vip'], int) else (None, None)
    bolum_sayim[ad] += 1
    vip_ornek.setdefault(ad, s)
print(f"  {dict(bolum_sayim)}")
for ad, s in vip_ornek.items():
    if ad is None:
        continue
    va = s['vip']
    rva = va - IB
    print(f"  örnek {ad}: vip={hex(va)} rva={hex(rva)} · bellekte 16 bayt: "
          f"{b.oku_blob(va, 16).hex(' ') if isinstance(va,int) else '?'}")

# ── K4: kimlik sabitleriyle yuva çözümü (Y17 ailesi) ──────────────────
print("\nK4: terminal yuvasındaki 16 baytın kimlik sabitiyle çözümü:")
def _rotl32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & 0xFFFFFFFF


def dene_aile(blok, key):
    """Y17 ailesi: düzmetin[i] = şifreli[i] ^ ((rotl32(key,i)+i)&0xFF)."""
    out = bytes((blok[i] ^ ((_rotl32(key, i) + i) & 0xFF)) for i in range(len(blok)))
    return out


cozulen = 0
denemeler = 0
for s in terminaller[:20]:
    va = s['vip']
    if not isinstance(va, int):
        continue
    blok = b.oku_blob(va, 16)
    for ad, v, lk in s['kimlik'][:4]:
        if lk == 0:
            continue
        denemeler += 1
        for mod in ('xor-rotl',):
            out = dene_aile(blok, v)
            oktu = all(0x20 <= c < 0x7f or c == 0 for c in out)
            if oktu:
                cozulen += 1
                print(f"  ✓ e8={hex(s['e8'])} vip={hex(va)} kimlik={hex(v)} → {out!r}")
if cozulen == 0:
    print(f"  çözülen yok (deneme {denemeler}) — aile listesi genişletilecek (v476-1)")

os.makedirs(f'{KOK}/out/v476', exist_ok=True)
json.dump({'bolum_sayim': {str(k): v for k, v in bolum_sayim.items()},
           'vip_dagilim': {hex(k): v for k, v in vip_sayim.most_common(30)},
           'slot_dagilim': {hex(k) if isinstance(k, int) else str(k): v
                            for k, v in slot_sayim.most_common(30)},
           'terminal_sayi': len(terminaller)},
          open(f'{KOK}/out/v476/kesif.json', 'w'), indent=1)
print("\nJSON → out/v476/kesif.json")
