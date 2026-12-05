#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V406 analiz: (1) GMHA/GPA canlı süpürme sonuçları (Görev 1)
                (2) SING fn1-eş süpürmesi (Görev 2)
                (3) fn2 görev-kaydı okuyucu avı (Görev 3 — OKP penceresi)

Girdiler: work/v383 (v406a — MOB) · work/v384 (v406s — SING)
NAMELOG kayıt biçimi (V406): (insn, api, args, s0, s1, esp, hex0, hex260, sen_ad, hex260b)
"""
import json
import os
from collections import Counter

V383 = '/home/z/my-project/work/v383'
V384 = '/home/z/my-project/work/v384'
W380 = '/home/z/my-project/work/v380'


def namelog_yukle(dizin, etiket):
    yol = os.path.join(dizin, f'{etiket}_namelog.json')
    if not os.path.exists(yol):
        print(f"  YOK: {yol}")
        return []
    return [tuple(x) for x in json.load(open(yol))]


def karsilastir(kayitlar, on_ek, api_ad, ham_indeks):
    """sen=on_ek-* çağrılarını statik isimle karşılaştır."""
    SEN = json.load(open(
        '/home/z/my-project/scripts/v406_senaryolar.json' if on_ek != 'singfn1'
        else '/home/z/my-project/scripts/v406_sing_senaryolar.json'))
    by_ad = {s['ad']: s for s in SEN['handler_girisleri']}
    cagrilar = [k for k in kayitlar if len(k) >= 10 and k[8].startswith(on_ek)]
    sonuc = dict(tam=0, farkli=0, bos=0, yok=0, ornekler=[])
    for k in cagrilar:
        sen_ad = k[8]
        statik = (by_ad.get(sen_ad, {}).get('statik_isim') or '')
        buf = bytes.fromhex(k[ham_indeks] or '')
        canli = buf.split(b'\x00')[0]
        st = statik.encode('latin-1', 'replace')
        if not statik:
            sonuc['yok'] += 1
        elif canli == st:
            sonuc['tam'] += 1
        elif canli == b'':
            sonuc['bos'] += 1
        else:
            sonuc['farkli'] += 1
            if len(sonuc['ornekler']) < 8:
                sonuc['ornekler'].append((sen_ad, canli[:24], statik[:24]))
    return cagrilar, sonuc


print("=" * 78)
print("### GÖREV 1 — MOB GMHA/GPA CANLI SÜPÜRME (v406a)")
K = namelog_yukle(V383, 'v406a')
print(f"NAMELOG toplam: {len(K)} kayıt")
api_dag = Counter(k[1] for k in K)
print(f"API dağılımı: {dict(api_dag)}")

# ---- GMHA: arg0 = isim tamponu (hex260, indeks 7) ----
cag, s = karsilastir(K, 'gmha', 'GetModuleHandleA', 7)
print(f"\nGMHA süpürme: {len(cag)} çağrı → TAM {s['tam']} · FARKLI {s['farkli']} · "
      f"BOŞ {s['bos']} · statik-yok {s['yok']}")
for o in s['ornekler']:
    print(f"   FARKLI: {o[0]} canlı={o[1]!r} statik={o[2]!r}")

# ---- GPA: arg1 = isim tamponu (hex260b, indeks 9) ----
cag, s = karsilastir(K, 'gpa', 'GetProcAddress', 9)
print(f"\nGPA süpürme: {len(cag)} çağrı → TAM {s['tam']} · FARKLI {s['farkli']} · "
      f"BOŞ {s['bos']} · statik-yok {s['yok']}")
for o in s['ornekler']:
    print(f"   FARKLI: {o[0]} canlı={o[1]!r} statik={o[2]!r}")
# GPA çağrılarının arg0 (handle) değeri
handlelar = Counter(hex(k[2][0]) for k in cag if k[2])
print(f"   GPA arg0 (handle) dağılımı: {dict(list(handlelar.items())[:4])}")

# ---- kontroller ----
for on_ek, api_beklenen in (('fn1-ctrl', 'LoadLibraryA'), ('gmha-ctrl', 'GetModuleHandleA'),
                            ('gpa-ctrl', 'GetProcAddress')):
    k = [x for x in K if len(x) >= 10 and str(x[8]).startswith(on_ek)]
    if k:
        ham = bytes.fromhex(k[0][7] or '')
        ham_b = bytes.fromhex(k[0][9] or '') if len(k[0]) > 9 else b''
        print(f"kontrol {on_ek}: {k[0][1]} · ilk-16 arg0={ham[:16].hex()} "
              f"arg1={ham_b[:16].hex()}")
    else:
        print(f"kontrol {on_ek}: ÇAĞRI YOK!")

# ---- semantik bölünme: yuva sınıfları ----
ENV = json.load(open('/home/z/my-project/download/mob_isim_envanteri.json'))
dll = [e for e in ENV if e[2].lower().endswith('.dll')]
print(f"\nyuva sınıfları: {len(ENV)} toplam · {len(dll)} modül-adı (.dll) · "
      f"{len(ENV) - len(dll)} işlev/ad-diğer")

print("\n" + "=" * 78)
print("### GÖREV 2 — SING FN1-EŞ SÜPÜRMESİ (v406s)")
KS = namelog_yukle(V384, 'v406s')
print(f"NAMELOG toplam: {len(KS)} kayıt")
api_dag_s = Counter(k[1] for k in KS)
print(f"API dağılımı: {dict(api_dag_s)}")
cag, s = karsilastir(KS, 'singfn1', 'LoadLibraryA', 7)
print(f"SING fn1-eş süpürme: {len(cag)} çağrı → TAM {s['tam']} · FARKLI {s['farkli']} · "
      f"BOŞ {s['bos']} · statik-yok {s['yok']}")
for o in s['ornekler'][:10]:
    print(f"   FARKLI: {o[0]} canlı={o[1]!r} statik={o[2]!r}")
k = [x for x in KS if len(x) >= 10 and x[8] == 'sing-ctrl-eax0']
if k:
    print(f"kontrol sing-ctrl: {k[0][1]} · ilk-16={bytes.fromhex(k[0][7] or '')[:16].hex()}")

# ---- SING envanterinden .dll'ler canlı çözüldü mü? ----
SINGENV = json.load(open('/home/z/my-project/download/sing_isim_envanteri.json'))
dll_s = {e[2] for e in SINGENV if e[2].lower().endswith('.dll')}
canli_dll = set()
for kk in cag:
    buf = bytes.fromhex(kk[7] or '')
    ad = buf.split(b'\x00')[0].decode('latin-1', 'replace')
    if ad.lower().endswith('.dll'):
        canli_dll.add(ad)
print(f"SING modül-adları: envanter {len(dll_s)} · canlı çözülen {len(canli_dll)} · "
      f"örnek: {sorted(canli_dll)[:8]}")

print("\n" + "=" * 78)
print("### GÖREV 3 — fn2 GÖREV-KAYDI OKUYUCU AVI (OKP penceresi)")
yol = os.path.join(V383, 'v406a_oku_pencere.json')
if os.path.exists(yol):
    # biçim: [insn, hex_addr(str), sz, hex_val(str), hex_eip(str)] — normalize
    OKP = [(int(n), int(a, 16), s, int(v, 16), int(e, 16))
           for (n, a, s, v, e) in json.load(open(yol))]
    print(f"OKP kaydı: {len(OKP)} okuma (pencere [0x106e4c60,0x106e4ca0))")
    EL_SIKISMA = 128_096_464
    dogal = [(n, a, s, v, e) for (n, a, s, v, e) in OKP if n < EL_SIKISMA]
    senaryo = [(n, a, s, v, e) for (n, a, s, v, e) in OKP if n >= EL_SIKISMA]
    print(f"  doğal faz: {len(dogal)} okuma · senaryo fazı: {len(senaryo)} okuma")
    # doğal faz okuyucu EIP'leri
    if dogal:
        eip_dogal = Counter(hex(e) for (_, _, _, _, e) in dogal)
        print(f"  doğal-faz okuyucu EIP'leri: {eip_dogal.most_common(10)}")
        for (n, a, s, v, e) in dogal[:10]:
            print(f"    #{n:,} [0x{a:x}] sz={s} = 0x{v:x} (EIP 0x{e:08x})")
    # senaryo fazı: senaryo atfı (host rapor insn aralıkları)
    hr = json.load(open(os.path.join(V383, 'v406a_host_rapor.json')))
    sn = hr['senaryolar']
    print(f"  senaryolar: {len(sn)} kayıt")
    if senaryo:
        okuyucu_senaryo = Counter()
        for (n, a, s, v, e) in senaryo:
            for kay in sn:
                if kay.get('bas_insn') and kay['bas_insn'] <= n <= (kay.get('son_insn') or 0):
                    okuyucu_senaryo[kay['ad']] += 1
                    break
        print(f"  senaryo-fazı okuyucular: {okuyucu_senaryo.most_common(12)}")
        # örnek okumalar
        for (n, a, s, v, e) in senaryo[:12]:
            print(f"    #{n:,} [0x{a:x}] sz={s} = 0x{v:x} (EIP 0x{e:08x})")
else:
    print("  OKU-PENCERE çıktısı yok!")

# ---- kayıt yazıcıları (senaryo yazmaları — fn2 referansları) ----
print("\n### kayıt-yazıcı kontrol (ok-fn2 senaryoları host raporda)")
for kay in sn if os.path.exists(os.path.join(V383, 'v406a_host_rapor.json')) else []:
    if kay.get('ad', '').startswith('ok-fn2'):
        print(f"  {kay['ad']}: {kay['insn']:,} insn · {kay['neden']} · EIP çeşit {kay['eip_cesit']}")
