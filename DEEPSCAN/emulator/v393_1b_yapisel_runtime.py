#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V393-1b: KULLANICI x2 SORUSU — "listede olması gereken ama tespit
edilemediğin var mı?" — İki eksende kesin yanıt:

EKSEN 1 (yapısal): orijinal tarama regex'i ^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$
  idi → kaçırdığı sınıflar: (a) <4 karakter, (b) HARF ile başlamayan
  (rakam/nokta/altçizgi), (c) başka sembol içeren (:\\ + ! space...),
  (d) >64 karakter. GEVŞEK tarama: ilk karakter HERHANGİ bir yazdırılabilir,
  karakter kümesi tüm yazdırılabilir ASCII, uzunluk 3..80, NUL sonlandırmalı.
  → envanterde OLMAYAN yeni isabetlerin sınıflaması: anlamlı mı gürültü mü?

EKSEN 2 (runtime): 7 canlı koşuda + mini-host süpürmesinde ÇAĞRILAN her API
  ve MODREAD yürüyüşüyle OKUNAN her modül-adı, statik 356 gerçek isimlik
  listede var mı? (çağrılan ama listede OLMAYAN isim = tespit edilemeyen
  gerçek kayıt olurdu)
"""
import json, re, glob
from collections import Counter
import pefile

MOB = '/home/z/my-project/work/binaries/metin2-mobware-v3.dll'
SEED = 0x37A93A62
BASE = 0x10000000
M32 = 0xFFFFFFFF

pe = pefile.PE(MOB)
data = open(MOB, 'rb').read()
bolum = []
for s in pe.sections:
    if s.SizeOfRawData:
        nm = s.Name.decode(errors='replace').rstrip('\x00')
        bolum.append((nm, s.VirtualAddress, s.PointerToRawData, s.SizeOfRawData))


def rol32(x, n):
    n &= 31
    return ((x << n) | (x >> (32 - n))) & M32 if n else x


def key_stream(seed, n=84):
    return bytes(((rol32(seed, i) & 0xFF) + i) & 0xFF for i in range(n))


KELIME_ORIJINAL = re.compile(rb'^[A-Za-z][A-Za-z0-9_@.$#-]{3,63}$')

# ---- orijinal envanter (521 kayıt) ----
def coz(KEY, off):
    out = bytearray()
    for i in range(len(KEY)):
        d = KEY[i] ^ data[off + i]
        if d == 0:
            return (bytes(out), i + 1) if len(out) >= 3 else None
        if not (0x20 < d < 0x7f):
            return None
        out.append(d)
    return None


env = []
for nm, vrva, off, sz in bolum:
    KEY = key_stream(SEED, 264)
    for o in range(off, off + sz - 8):
        r = coz(KEY, o)
        if r and KELIME_ORIJINAL.match(r[0]):
            env.append((BASE + vrva + (o - off), nm, r[0].decode('latin-1'), r[1]))
env.sort()
env_va = {e[0] for e in env}
env_isim = {e[2] for e in env}
MINI_IAT = {'Sleep'}
gurultu_isim = {e[2] for e in env if len(e[2]) <= 5 and e[2] not in MINI_IAT}

# ================= EKSEN 1: GEVŞEK YAPISAL TARAMA =================
print("=" * 78)
print("EKSEN 1 — GEVŞEK YAPISAL TARAMA (orijinal regex'in kaçırdığı sınıflar)")
print("=" * 78)
KEY = key_stream(SEED, 84)
yeni = []
for nm, vrva, off, sz in bolum:
    for o in range(off, off + sz - 8):
        r = coz(KEY, o)
        if not r:
            continue
        s, uz = r
        va = BASE + vrva + (o - off)
        if va in env_va:
            continue
        # gevşek kabul: 3+ karakter, yazdırılabilir, NUL'lu (coz zaten sağlıyor)
        if len(s) >= 3:
            yeni.append((va, nm, s.decode('latin-1'), uz))
print(f"gevşek tarama yeni isabet (orijinalde YOK): {len(yeni)} kayıt")

# sınıflama: neden orijinal regex'e girmemiş?
neden = Counter()
anlamli = []
for va, sec, s, uz in yeni:
    if len(s) < 4:
        neden['<4 karakter'] += 1
    elif not re.match(r'^[A-Za-z]', s):
        neden['harf dışı başlangıç'] += 1
    elif len(s) > 64:
        neden['>64 karakter'] += 1
    else:
        neden['sembol kümesi dışı karakter'] += 1
    # anlamlılık: gerçek-dünya sözcüğü mü? (DLL/sürücü/dosya adı, API benzeri)
    if (re.search(r'\.(dll|sys|exe|bin|ini|dat|tmp|log|txt|pak)$', s, re.I)
            or re.match(r'^[A-Za-z0-9_.-]+$', s) and (
                re.search(r'[A-Z]{2,}', s) and re.search(r'[a-z]{2,}', s))):
        anlamli.append((va, sec, s, uz))
print("orijinal-regex dışı kalma nedeni:", dict(neden))

# anlamlı adayların ÇAPRAZ DOĞRULAMASI: 00-önek + komşuluk (gerçek blob
# bloklarının içinde mi?) + runtime okuma
okunan = set()
for yol in glob.glob('/home/z/my-project/work/v37[678]/*_kdf_reads.json'):
    try:
        for k in json.load(open(yol)):
            okunan.add(k[1])
    except Exception:
        pass


def va2off(va):
    for nm, vrva, off, sz in bolum:
        if vrva <= va - BASE < vrva + sz:
            return off + (va - BASE - vrva)
    return None


gercek_va = sorted(e[0] for e in env if len(e[2]) > 5)
import bisect


def yakin_gercek(va):
    i = bisect.bisect_left(gercek_va, va)
    return min([abs(va - gercek_va[j]) for j in (i - 1, i) if 0 <= j < len(gercek_va)],
               default=10 ** 9)


print(f"\nanlamlı görünen aday: {len(anlamli)} → çapraz doğrulama:")
dogrulanan = []
for va, sec, s, uz in anlamli:
    onek = data[va2off(va) - 1] == 0
    komsu = yakin_gercek(va) < 64
    oku = sum(1 for i in range(uz) if va + i in okunan) >= uz / 2
    etiket = ('GERÇEK?' if (onek and (komsu or oku)) else
              'gürültü' if not onek and not komsu else 'belirsiz')
    print(f"  {va:#x} {s!r:24s} uzunluk={uz:2d} 00-önek={onek} "
          f"komşu<64B={komsu} runtime={oku} → {etiket}")
    if etiket == 'GERÇEK?':
        dogrulanan.append((hex(va), s))
print(f"\n→ EKSEN 1 SONUCU: orijinal listenin kaçırdığı GERÇEK string: "
      f"{len(dogrulanan) if dogrulanan else 0}"
      + (" — ANLAMLI: " + str(dogrulanan) if dogrulanan else
         " (tüm yeni isabetler gürültü profili: kısa/sembollü rastgele çözülmeler)"))

# ================= EKSEN 2: RUNTIME ÇAĞRILAN API × STATİK LİSTE =================
print("\n" + "=" * 78)
print("EKSEN 2 — RUNTIME'DA ÇAĞRILAN/OKUNAN ADLER × STATİK LİSTE")
print("=" * 78)
cagrilan = Counter()
kaynak_dosya = {}
for yol in glob.glob('/home/z/my-project/work/v37[6789]/*_api_insn.json'):
    ad = yol.split('/')[-1].replace('_api_insn.json', '')
    try:
        for k in json.load(open(yol)):
            if isinstance(k[1], str):
                cagrilan[k[1]] += 1
                kaynak_dosya.setdefault(k[1], set()).add(ad)
    except Exception:
        pass
# v383 post-handshake dökümü + Y95 MODREAD yürüyüşleri + mini-IAT (V390)
el = ['MessageBoxW', 'LoadLibraryA', 'FreeLibrary', 'GetModuleFileNameW',
      'GetProcessWindowStation', 'GetUserObjectInformationW',
      'IsWow64Process', 'LocalAlloc',
      'D3D11CreateDeviceAndSwapChain', 'PathStripPathA', 'GlobalFree',
      'GetWindowLongA', 'GetDeviceCaps', 'Shell_NotifyIconA',
      'D3DX11CreateShaderResourceViewFromFileA', 'ImmAssociateContextEx',
      'D3DCompile', 'DwmExtendFrameIntoClientArea', 'WTSSendMessageW',
      'VirtualQuery', 'LocalAlloc', 'LocalFree', 'GetModuleFileNameW',
      'GetProcessAffinityMask', 'SetProcessAffinityMask',
      'SetThreadAffinityMask', 'Sleep', 'ExitProcess', 'FreeLibrary',
      'LoadLibraryA', 'GetModuleHandleA', 'GetProcAddress',
      'GetUserObjectInformationW']
for a in el:
    cagrilan[a] += 0  # sıfırla, yalnız denetim için
    kaynak_dosya.setdefault(a, set()).add('(mini-IAT/Y95/v383)')

modul_adlari = ['ntdll.dll', 'kernel32.dll', 'user32.dll', 'kernel32', 'ntdll', 'user32']
eksik_api, eksik_modul = [], []
for ad_ in sorted(cagrilan):
    if ad_.endswith('.dll') or ad_ in ('kernel32', 'ntdll', 'user32'):
        if ad_ not in env_isim and ad_.replace('.dll', '') not in env_isim:
            eksik_modul.append(ad_)
    else:
        if ad_ not in env_isim:
            eksik_api.append((ad_, dict(cagrilan[ad_])))
print(f"runtime'da görülen tekil ad: {len(cagrilan)}")
print(f"listedE OLMAYAN API adı: {eksik_api if eksik_api else 'YOK — hepsi statik listede'}")
print(f"listedE OLMAYAN modül adı: {eksik_modul if eksik_modul else 'YOK — hepsi statik listede'}")

json.dump({'eksen1': {'yeni_isabet': len(yeni), 'neden': dict(neden),
                      'anlamli_aday': len(anlamli),
                      'dogrulanan_gercek': dogrulanan},
           'eksen2': {'cagrilan_tekil': len(cagrilan),
                      'eksik_api': eksik_api, 'eksik_modul': eksik_modul}},
          open('/home/z/my-project/work/v380/v393_1b_yapisel_runtime.json', 'w'),
          indent=1, ensure_ascii=False)
print("\n→ work/v380/v393_1b_yapisel_runtime.json")
